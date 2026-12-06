import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from inputs import SEEDS, branch_network, direct, scenarios, vehicles


class InputChecks(unittest.TestCase):
    def test_expansion(self):
        trips = vehicles(7,30)
        for trip in trips:
            rows = direct([trip])
            self.assertEqual(len(rows),6)
            self.assertTrue(set(trip).issubset(rows))
            self.assertEqual(len({r[4] for r in rows}),1)
            self.assertIn((trip[0][0],trip[-1][1],trip[0][2],trip[-1][3],trip[0][4],trip[0][5]),rows)

    def test_controlled_inputs(self):
        for seed in SEEDS:
            orders = [(sorted(rows),qs) for exp,_,_,rows,qs,_ in scenarios(seed) if exp == "order"]
            self.assertEqual(orders[1:],orders[:-1])
            for width in (1,2,3):
                rows = branch_network(width,seed)
                self.assertEqual((len(rows),min(r[2] for r in rows),max(r[3] for r in rows)),(40,480,544))
                for stage in range(5):
                    self.assertEqual(sum(r[:2] == (stage,stage+1) for r in rows),width)
