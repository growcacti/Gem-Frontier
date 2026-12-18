import random
import unittest
from engine import *

class EngineTests(unittest.TestCase):
    def test_all_levels(self):
        for i,lvl in enumerate(LEVELS):
            for seed in range(5):
                g=Game(lvl,random.Random(seed))
                self.assertFalse(runs(g.board))
                self.assertTrue(possible(g.board))
                for _ in range(min(18,lvl.moves)):
                    if g.outcome(): break
                    old=g.moves; score=g.score
                    a,b=possible(g.board)
                    self.assertTrue(g.play(a,b))
                    self.assertEqual(g.moves,old-1)
                    self.assertGreater(g.score,score)
                    self.assertFalse(runs(g.board))
                    self.assertTrue(all(g.get(p) is not None for p in CELLS))
                    if not g.goals_met(): self.assertTrue(possible(g.board))
    def test_intersection(self):
        b=[[Gem((r+c)%5) for c in range(N)] for r in range(N)]
        for p in [(3,2),(3,3),(3,4),(2,3),(4,3)]: b[p[0]][p[1]]=Gem(0)
        groups=runs(b)
        self.assertTrue(any(a=="row" for a,p in groups))
        self.assertTrue(any(a=="col" for a,p in groups))
        g=Game(LEVELS[0]); g.board=b
        clear,create=g.plan(groups,((3,3),))
        self.assertEqual(create[(3,3)].power,"burst")
        self.assertTrue({(3,2),(3,3),(3,4),(2,3),(4,3)}<=clear)
    def test_power_creation(self):
        for length,power in [(4,"row"),(5,"nova")]:
            g=Game(LEVELS[0]); pts={(0,c) for c in range(length)}
            for p in pts: g.put(p,Gem(0))
            clear,create=g.plan([("row",pts)],((0,0),))
            self.assertEqual(create[(0,0)].power,power)
    def test_tools_and_ice(self):
        g=Game(LEVELS[8],random.Random(12))
        p=next(iter(g.ice)); old=g.moves
        self.assertTrue(g.hammer(p))
        self.assertLess(g.ice.get(p,0),2)
        self.assertEqual(g.moves,old)
        self.assertEqual(g.hammers,1)
        g.hammer(p); self.assertFalse(g.hammer(p))
        self.assertTrue(g.hint()); self.assertEqual(g.hints,2)
        g.shuffle(); self.assertEqual(g.shuffles,1)
        self.assertFalse(runs(g.board))
    def test_rift(self):
        g=Game(LEVELS[5],random.Random(1))
        for _ in range(5): g.play(*possible(g.board))
        self.assertEqual(g.gravity,-1)
    def test_invalid_free(self):
        g=Game(LEVELS[0],random.Random(2)); original=[r[:] for r in g.board]
        for a in CELLS:
            for b in neighbors(a):
                swap(g.board,a,b); valid=bool(runs(g.board)); swap(g.board,a,b)
                if not valid:
                    self.assertFalse(g.play(a,b))
                    self.assertEqual(g.moves,g.level.moves)
                    self.assertEqual(g.board,original)
                    return
        self.fail("No invalid swap found")
    def test_outcomes(self):
        g=Game(LEVELS[1]); g.score=10000; g.moves=0
        self.assertEqual(g.outcome(),"lose")
        g.collected[1]=18
        self.assertEqual(g.outcome(),"win")
        g=Game(LEVELS[7]); self.assertEqual(g.outcome(0),"lose")
    def test_nova_swap(self):
        g=Game(LEVELS[0],random.Random(12)); g.put((0,0),Gem(0,"nova")); c=g.get((0,1)).color
        expected={p for p in CELLS if g.get(p).color==c}|{(0,0),(0,1)}
        self.assertTrue(g.play((0,0),(0,1)))
        flash=next(f for f in g.frames if f["kind"]=="flash")
        self.assertEqual(flash["clear"],expected)

if __name__=="__main__": unittest.main()
