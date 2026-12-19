import unittest
from players import simulate,cohort,PROFILES

def level(challenge=1):
    return dict(rooms=[dict(id='a'),dict(id='b',challenge=challenge),dict(id='c')],connections=[['a','b']],start='a',goal='b')

class PlayersTests(unittest.TestCase):
    def test_repeat(self): self.assertEqual(simulate('fps',level(),'beginner',3),simulate('fps',level(),'beginner',3))
    def test_profiles(self): self.assertEqual(set(cohort('fps',level(),range(20))),set(PROFILES))
    def test_skill(self):
        r=cohort('fps',level(),range(100)); self.assertGreater(r['expert']['completion'],r['beginner']['completion'])
    def test_exploration(self): self.assertEqual(simulate('fps',level(),'tester',1)['exploration_targets'],['c'])
    def test_speedrunner(self): self.assertEqual(simulate('fps',level(),'speedrunner',1)['exploration_targets'],[])
    def test_unreachable(self):
        l=level(); l['goal']='c'; self.assertEqual(simulate('fps',l,'expert',1)['status'],'unreachable')
    def test_bad_seeds(self):
        with self.assertRaises(ValueError): cohort('fps',level(),[1,1])
    def test_bad_challenge(self):
        with self.assertRaises(ValueError): simulate('fps',level(2),'expert',1)
    def test_platform(self):
        l=dict(platforms=[dict(id='a',left=0,right=2,y=0),dict(id='b',left=3,right=5,y=0)],gravity=10,jump_speed=10,horizontal_speed=5,start='a',goal='b'); self.assertTrue(simulate('platform',l,'expert',1)['completed'])
