import unittest
from engine import *
class EngineTest(unittest.TestCase):
    def test_deep_value(self):
        v={'벤저민 그레이엄':{'signal':'매도','confidence':80},'워런 버핏':{'signal':'중립','confidence':55},'찰리 멍거':{'signal':'중립','confidence':45}}
        self.assertAlmostEqual(vote_score(v,'딥 밸류'),-.4)
    def test_abstain(self):
        self.assertIsNone(vote_score({},'딥 밸류'))
    def test_weights(self):
        w,c,cut=allocate({'A':.6,'B':-.4}); self.assertEqual(w,{'A':.25,'B':0}); self.assertAlmostEqual(c,.75); self.assertAlmostEqual(cut['A'],.75)
    def test_neutral_cash(self):
        self.assertEqual(allocate({'A':None,'B':0})[1],1)
    def test_macro(self):
        self.assertEqual(macro_regime(-20,'drawdown'),'약세장'); self.assertEqual(macro_regime(30,'vix'),'공포')
    def test_eligibility(self):
        self.assertFalse(eligible({'quarters':[{'매출':1}]*4})); self.assertTrue(eligible({'quarters':[{'매출':1,'영업이익':2,'EPS':3}]*4}))
if __name__=='__main__': unittest.main()
