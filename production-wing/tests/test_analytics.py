import unittest
from analytics import compare
def row(i,topic='math',views=100,avg=15,days=7):
    return {'video_id':str(i),'topic':topic,'days_since_publish':str(days),'engaged_views':str(views),'average_view_seconds':str(avg),'duration_seconds':'30'}
class Analytics(unittest.TestCase):
    def test_minimum(self): self.assertTrue(compare([row(i) for i in range(5)])[0]['eligible_for_comparison'])
    def test_sparse(self): self.assertFalse(compare([row(i) for i in range(4)])[0]['eligible_for_comparison'])
    def test_duplicate(self): self.assertRaises(ValueError,compare,[row(1),row(1)])
    def test_age(self): self.assertRaises(ValueError,compare,[row(1,days=1)])
    def test_zero(self): self.assertEqual(compare([row(1,views=0)]),[])
    def test_replay(self): self.assertEqual(compare([row(1,avg=40)])[0]['mean_per_video_view_fraction'],1.3333)
