import json, unittest
from urllib.parse import urlsplit
from sj_trader.nobitex_private import NobitexReadOnlyClient, NobitexAPIError

class ReadOnlyClientTests(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        def transport(req, timeout):
            self.calls.append(req)
            path=urlsplit(req.full_url).path
            data={
                "/users/profile":{"status":"ok","profile":{"username":"test"}},
                "/users/wallets/list":{"status":"ok","wallets":[{"currency":"rls","balance":"100","blockedBalance":"0"}]},
                "/market/orders/list":{"status":"ok","orders":[{"id":1,"type":"buy","status":"Active","srcCurrency":"btc","dstCurrency":"rls","amount":"0.1","matchedAmount":"0","fee":"0","tradeType":"Spot"}]},
                "/market/trades/list":{"status":"ok","trades":[{"id":2,"srcCurrency":"btc","dstCurrency":"rls","amount":"0.01"}]},
            }[path]
            return 200, json.dumps(data).encode()
        self.client=NobitexReadOnlyClient("cHVibGlj", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", transport=transport, pagination_interval_seconds=0)
    def test_account_snapshot_reads_four_allowlisted_routes(self):
        snap=self.client.account_snapshot()
        self.assertEqual(snap.profile["username"],"test")
        self.assertEqual(len(snap.wallets),1)
        self.assertEqual(len(snap.open_orders),1)
        self.assertEqual(len(snap.recent_trades),1)
        self.assertEqual(len(self.calls),4)
        self.assertTrue(all(c.method=="GET" for c in self.calls))
        self.assertTrue(all(c.full_url.startswith("https://apiv2.nobitex.ir/") for c in self.calls))
        self.assertTrue(all({k.lower() for k in c.headers} >= {"nobitex-key", "nobitex-signature", "nobitex-timestamp"} for c in self.calls))
    def test_rejects_non_spot_and_non_btcirt_orders(self):
        self.client.transport=lambda req, timeout:(200,json.dumps({"status":"ok","orders":[
            {"id":1,"srcCurrency":"btc","dstCurrency":"rls","tradeType":"Margin"},
            {"id":2,"srcCurrency":"eth","dstCurrency":"rls","tradeType":"Spot"}]}).encode())
        self.assertEqual(self.client.open_orders(),())
    def test_never_allows_mutating_route(self):
        with self.assertRaises(NobitexAPIError):
            self.client._get("/market/orders/add",{})

    def test_rejects_oversized_transport_payload(self):
        self.client.transport=lambda req, timeout:(200,b"x"*(2*1024*1024+1))
        with self.assertRaisesRegex(NobitexAPIError,"2 MiB"):
            self.client.profile()

    def test_rejects_non_byte_transport_payload(self):
        self.client.transport=lambda req, timeout:(200,"not-bytes")
        with self.assertRaisesRegex(NobitexAPIError,"non-byte"):
            self.client.profile()


    def test_order_history_paginates_all_statuses(self):
        seen=[]
        def transport(req, timeout):
            from urllib.parse import parse_qs, urlsplit
            q=parse_qs(urlsplit(req.full_url).query)
            seen.append(q)
            page=int(q["page"][0])
            rows=[{"id":page,"srcCurrency":"btc","dstCurrency":"rls",
                   "tradeType":"Spot","type":"buy","status":"Done",
                   "amount":"0.1","matchedAmount":"0.1","fee":"0"}] if page <= 2 else []
            return 200,json.dumps({"status":"ok","orders":rows}).encode()
        self.client.transport=transport
        rows=self.client.order_history(status="all",page_size=1,max_pages=5)
        self.assertEqual([x["id"] for x in rows],[1,2])
        self.assertEqual([x["status"] for x in rows],["Done","Done"])
        self.assertTrue(all(q["status"]==["all"] for q in seen))
        self.assertEqual([q["page"] for q in seen], [["1"],["2"],["3"]])
        self.assertTrue(all("fromId" not in q for q in seen))

    def test_trade_history_uses_from_id_cursor_and_deduplicates(self):
        seen=[]
        def transport(req, timeout):
            from urllib.parse import parse_qs, urlsplit
            q=parse_qs(urlsplit(req.full_url).query)
            seen.append(q)
            if len(seen)==1:
                rows=[{"id":10,"srcCurrency":"btc","dstCurrency":"rls","amount":"0.1"}]
                return 200,json.dumps({"status":"ok","trades":rows,"hasNext":True}).encode()
            rows=[{"id":11,"srcCurrency":"btc","dstCurrency":"rls","amount":"0.2"}]
            return 200,json.dumps({"status":"ok","trades":rows,"hasNext":False}).encode()
        self.client.transport=transport
        rows=self.client.trade_history(page_size=1,max_pages=3)
        self.assertEqual([x["id"] for x in rows],[10,11])
        self.assertEqual(seen[0]["fromId"],["1"])
        self.assertEqual(seen[1]["fromId"],["11"])
        self.assertTrue(all("page" not in q for q in seen))

    def test_pagination_requires_stable_ids(self):
        self.client.transport=lambda req,timeout:(200,json.dumps(
            {"status":"ok","orders":[{"status":"Done"}]}).encode())
        with self.assertRaisesRegex(NobitexAPIError,"stable id"):
            self.client.order_history(status="all",page_size=1,max_pages=2)

    def test_order_status_uses_signed_read_only_post(self):
        captured={}
        order={"id":7,"type":"buy","status":"Done","srcCurrency":"btc",
               "dstCurrency":"rls","tradeType":"Spot"}
        def transport(req, timeout):
            captured["request"]=req
            return 200,json.dumps({"status":"ok","order":order}).encode()
        self.client.transport=transport
        result=self.client.order_status(order_id=7)
        req=captured["request"]
        self.assertEqual(result,order)
        self.assertEqual(req.method,"POST")
        self.assertEqual(urlsplit(req.full_url).path,"/market/orders/status")
        self.assertEqual(json.loads(req.data),{"id":7})
        self.assertIn("nobitex-signature",{key.lower(): value for key,value in req.headers.items()})
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from sj_trader.nobitex_auth import decode_private_seed
        seed=decode_private_seed("A"*43)
        public=Ed25519PrivateKey.from_private_bytes(seed).public_key()
        timestamp=next(value for key,value in req.headers.items() if key.lower()=="nobitex-timestamp")
        message=timestamp.encode()+b"POST/market/orders/status"+req.data
        signature=next(value for key,value in req.headers.items() if key.lower()=="nobitex-signature")
        signature_bytes=__import__("base64").urlsafe_b64decode(
            signature+"="*((4-len(signature)%4)%4))
        public.verify(signature_bytes,message)

    def test_order_status_requires_identity_and_btcirt_spot(self):
        with self.assertRaises(ValueError):
            self.client.order_status()
        with self.assertRaises(ValueError):
            self.client.order_status(order_id=True)
        self.client.transport=lambda req,timeout:(200,json.dumps({"status":"ok","order":{
            "id":8,"srcCurrency":"eth","dstCurrency":"rls","tradeType":"Spot"}}).encode())
        with self.assertRaisesRegex(NobitexAPIError,"not a BTCIRT Spot"):
            self.client.order_status(order_id=8)

    def test_read_only_post_allowlist_rejects_mutations(self):
        with self.assertRaises(NobitexAPIError):
            self.client._post_read("/market/orders/add",{"type":"buy"})

    def test_rejects_bad_response(self):
        self.client.transport=lambda req, timeout:(200,b'{"status":"failed","code":"bad"}')
        with self.assertRaises(NobitexAPIError):
            self.client.profile()

if __name__=="__main__":
    unittest.main()
