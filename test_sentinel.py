import unittest
from sentinel import *
class Test(unittest.TestCase):
    def test_cohort(self):
        a=evaluate()
        self.assertEqual(stats(a)['events'],1200)
        self.assertEqual(stats(a)['attacks'],24)
        self.assertTrue(all(d['step']>p for c in a for d in c['trace'] for p in d['prior']))
    def test_policy(self):
        self.assertEqual(Agent(2).assess([(1,1)],[])[0],'Allow')
        self.assertEqual(Agent(2).assess([(1,1)],['P01'])[0],'Step up')
        self.assertEqual(Agent(2).assess([(1,0),(2,1)],[])[0],'Block')
    def test_scope(self):
        m=Meko.__new__(Meko)
        m.signals='test'
        m.search=lambda *args:[m.note('A200',1,1),m.note('A101',4,2)]
        self.assertEqual(m.recall('A101',[(1,1)]),[])
    def test_baseline(self):
        a,b=evaluate(),evaluate(False)
        self.assertEqual(stats(b)['caught'],3)
        self.assertEqual(stats(a)['false_positives'],3)
        self.assertEqual([c['account'] for c in a],[c['account'] for c in b])
