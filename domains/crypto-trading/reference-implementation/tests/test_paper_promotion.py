import unittest
from sj_trader.ml_walk_forward import WalkForwardReport
from sj_trader.model_drift import DriftReport
from sj_trader.paper_promotion import PaperPromotionGate,PromotionEvidence

class PaperPromotionTests(unittest.TestCase):
    def test_incomplete_evidence_fails_closed(self):
        wf=WalkForwardReport((),0,0.0,0.0,1.0,1.0,2.0,1.0,"0"*64,False,("insufficient",))
        drift=DriftReport(0,0.0,0.0,0.0,0.0,0.0,(),(),"warming_up")
        evidence=PromotionEvidence(wf,drift,False,False,False,False,False,0,"",0,0)
        result=PaperPromotionGate().evaluate(evidence)
        self.assertFalse(result.eligible_for_paper_shadow)
        self.assertGreaterEqual(len(result.blockers),10)

if __name__=="__main__": unittest.main()