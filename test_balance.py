import unittest
from balance import balance

def level(loads,rewards):
    return {'rooms':[{'id':i,'challenge':v,'reward':rewards[i]} for i,v in enumerate(loads)],'connections':[(i,i+1) for i in range(len(loads)-1)],'start':0,'goal':len(loads)-1}
class BalanceTests(unittest.TestCase):
    def test_spike(self):
        self.assertLess(balance(level([0,1],[0,1]),'fps')['pacing'],balance(level([.4,.6],[0,1]),'fps')['pacing'])
    def test_relief(self):
        self.assertEqual(balance(level([.8]*4,[0]*4),'fps')['relief'],0)
    def test_unreachable(self):
        l=level([0,1],[0,1]); l['connections']=[]; self.assertFalse(balance(l,'fps')['playable'])
    def test_invalid(self):
        with self.assertRaises(ValueError): balance(level([0,2],[0,1]),'fps')
    def test_platform(self):
        l={'platforms':[{'id':i,'left':i*2,'right':i*2+1,'y':0,'challenge':.2+i*.2,'reward':.5} for i in range(2)],'gravity':10,'jump_speed':5,'horizontal_speed':5,'start':0,'goal':1}; self.assertTrue(balance(l,'platform')['playable'])
    def test_single(self):
        self.assertTrue(balance(level([0],[0]),'fps')['playable'])
