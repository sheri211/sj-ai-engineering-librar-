---
name: news-sentiment-governance
description: Evaluate financial news and social sentiment as uncertain research inputs with provenance, timestamp and manipulation controls.
version: 1.0.0
status: draft
---
# News and Sentiment Governance

## Purpose
Treat news and social sentiment as noisy, potentially manipulated context rather than authoritative trade signals.

## Workflow
1. Maintain an allowlist of identifiable publishers and primary sources; record URL, author, publication time and retrieval time.
2. Separate original reporting, official exchange notices, copied stories, opinion and social posts.
3. Deduplicate syndicated stories and detect conflicting reports.
4. Score source reliability, freshness, relevance to BTC/IRT and corroboration; preserve uncertainty.
5. Prevent future publication or revision timestamps from entering historical decisions.
6. Do not infer price impact solely from sentiment polarity or engagement volume.
7. Use sentiment as a risk/abstention feature until it proves incremental out-of-sample value after costs.
8. On contradictory, unverified or major event information, prefer NO_TRADE and human review.

## Validation
- Tests cover stale news, duplicate syndication, conflicting claims, timestamp leakage and source spoofing.
- Historical replay uses only information available at each decision time.
- No LLM output can bypass risk controls or submit an order.
- Reports disclose source coverage and classification uncertainty.


This skill grants no order authority and cannot enable live trading.
