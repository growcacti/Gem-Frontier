"""Pure Python rules for Gem Frontier. Coordinates are (row, column)."""
from dataclasses import dataclass
import random

N = 8
COLORS = ("Aquamarine", "Ruby", "Emerald", "Amethyst", "Amber", "Diamond", "Sapphire")
# Distinct shapes/colors from the supplied artwork.
ART = ("gem1.png", "gem3.png", "gem4.png", "gem13.png", "gem9.png", "gem6.png", "gem2.png")
CELLS = [(r,c) for r in range(N) for c in range(N)]

@dataclass(frozen=True)
class Gem:
    color: int
    power: str = ""   # row, col, burst, nova

@dataclass(frozen=True)
class Level:
    name: str
    moves: int
    target: int
    colors: int = 5
    collect: tuple = ()  # (gem color, quantity)
    ice: int = 0
    thick: bool = False
    seconds: int = 0
    event: str = ""     # surge or rift

LEVELS = [
    Level("First Light", 22, 600),
    Level("Ruby Trail", 25, 700, collect=(1,18)),
    Level("Frozen Garden", 28, 850, ice=8),
    Level("Amber Rush", 26, 950, collect=(4,22), event="surge"),
    Level("Crystal Vault", 30, 1000, 6, ice=12),
    Level("Against Gravity", 30, 1100, 6, event="rift"),
    Level("Emerald Echoes", 30, 1150, 6, collect=(2,24), ice=8),
    Level("Time Portal", 36, 1100, 5, seconds=150, event="surge"),
    Level("Deep Freeze", 34, 1250, 6, ice=12, thick=True),
    Level("Diamond Drift", 34, 1350, 6, collect=(5,26), event="rift"),
    Level("Sapphire Storm", 35, 1300, 7, collect=(6,20), event="surge"),
    Level("Glacier Gate", 36, 1450, 6, ice=16, thick=True),
    Level("Double Pulse", 36, 1500, 6, collect=(0,30), ice=10, event="surge"),
    Level("Warp Station", 36, 1450, 6, ice=12, event="rift"),
    Level("Clockwork Cavern", 40, 1500, 6, seconds=180, collect=(3,20)),
    Level("Prism Depths", 40, 1600, 7, collect=(4,25), ice=12, thick=True),
    Level("Event Horizon", 40, 1800, 6, ice=18, thick=True, event="rift"),
    Level("Frontier Crown", 42, 2000, 7, collect=(1,28), ice=16, thick=True, event="surge"),
]
ENDLESS = Level("Free Play", 0, 0, 6)

def neighbors(p):
    r,c = p
    return [(a,b) for a,b in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)) if 0<=a<N and 0<=b<N]

def runs(board):
    """Find ALL maximal horizontal and vertical runs, including intersections."""
    found=[]
    for axis in (0,1):
        for line in range(N):
            start=0
            while start<N:
                def pos(i): return (line,i) if axis==0 else (i,line)
                r,c=pos(start); first=board[r][c]
                end=start+1
                while first is not None and first.power!="nova" and end<N:
                    rr,cc=pos(end); other=board[rr][cc]
                    if other is None or other.power=="nova" or other.color!=first.color: break
                    end+=1
                if end-start>=3: found.append(("row" if axis==0 else "col", {pos(i) for i in range(start,end)}))
                start=end
    return found

def swap(board,a,b):
    ar,ac=a; br,bc=b
    board[ar][ac],board[br][bc]=board[br][bc],board[ar][ac]

def possible(board):
    for a in CELLS:
        for b in neighbors(a):
            if b<a: continue
            ga,gb=board[a[0]][a[1]], board[b[0]][b[1]]
            if ga is None or gb is None: continue
            if "nova" in (ga.power,gb.power) or (ga.power and gb.power): return a,b
            if ga==gb: continue
            swap(board,a,b)
            yes=bool(runs(board))
            swap(board,a,b)
            if yes: return a,b
    return None

def fresh_board(colors,rng):
    while True:
        b=[[None]*N for _ in range(N)]
        for r,c in CELLS:
            avoid=set()
            if c>=2 and b[r][c-1].color==b[r][c-2].color: avoid.add(b[r][c-1].color)
            if r>=2 and b[r-1][c].color==b[r-2][c].color: avoid.add(b[r-1][c].color)
            b[r][c]=Gem(rng.choice([i for i in range(colors) if i not in avoid]))
        if possible(b): return b

class Game:
    def __init__(self, level, rng=None):
        self.level=level
        self.rng=rng or random.Random()
        self.board=fresh_board(level.colors,self.rng)
        self.ice={}
        # Include central and edge squares, but avoid corners for most ice goals.
        slots=[p for p in CELLS if p not in [(0,0),(0,7),(7,0),(7,7)]]
        for p in self.rng.sample(slots,level.ice):
            self.ice[p]=2 if level.thick else 1
        self.score=0; self.moves=level.moves; self.turn=0; self.collected=[0]*len(COLORS)
        self.hammers=2; self.shuffles=2; self.hints=3
        self.gravity=1; self.best_combo=0; self.max_power=0
        self.frames=[]; self.message="Match three or more gems."
    def snap(self,kind="still",**extra):
        self.frames.append(dict(kind=kind,board=[row[:] for row in self.board],ice=self.ice.copy(),**extra))
    def get(self,p): return self.board[p[0]][p[1]]
    def put(self,p,g): self.board[p[0]][p[1]]=g
    def goals_met(self):
        return self.level.target>0 and self.score>=self.level.target and not self.ice and all(self.collected[c]>=n for c,n in ([self.level.collect] if self.level.collect else []))
    def outcome(self, remaining=None):
        if self.goals_met(): return "win"
        if self.level.moves and self.moves<=0: return "lose"
        if self.level.seconds and remaining is not None and remaining<=0: return "lose"
        return ""
    def hint(self):
        if not self.hints: return None
        pair=possible(self.board)
        if pair: self.hints-=1
        return pair
    def shuffle(self,free=False):
        if not free and self.shuffles<=0: return False
        if not free: self.shuffles-=1
        self.board=fresh_board(self.level.colors,self.rng)
        self.snap("shuffle")
        self.message="No matches available — automatic reshuffle." if free else "Board shuffled. Special gems reset."
        return True
    def hammer(self,p):
        if self.hammers<=0 or p not in CELLS: return False
        self.frames=[]; self.hammers-=1
        self.resolve({p}, {}, is_tool=True)
        self.ensure_playable()
        return True
    def play(self,a,b):
        self.frames=[]
        if a not in CELLS or b not in neighbors(a): return False
        ga,gb=self.get(a),self.get(b)
        self.snap("swap",a=a,b=b)
        swap(self.board,a,b)
        if ga.power=="nova" or gb.power=="nova":
            if ga.power==gb.power=="nova": clear=set(CELLS)
            else:
                color=gb.color if ga.power=="nova" else ga.color
                clear={p for p in CELLS if self.get(p).color==color}|{a,b}
            self.begin_turn()
            self.resolve(clear,{},preferred=(b,a),skip_nova={p for p in (a,b) if self.get(p).power=="nova"})
        elif ga.power and gb.power:
            self.begin_turn()
            self.resolve({a,b},{},preferred=(b,a))
        else:
            groups=runs(self.board)
            if not groups:
                self.snap("swap",a=a,b=b)
                swap(self.board,a,b)
                self.message="That swap needs a match. No move spent."
                return False
            self.begin_turn()
            self.resolve(preferred=(b,a))
        self.ensure_playable()
        return True
    def begin_turn(self):
        self.turn+=1
        if self.level.moves: self.moves-=1
        if self.level.event=="rift" and self.turn%5==0:
            self.gravity*=-1
    def plan(self,groups,preferred):
        # Merge intersecting lines so a T/L creates exactly one burst.
        comps=[]
        for axis,pts in groups:
            touched=[i for i,(_,p) in enumerate(comps) if p & pts]
            axes=[(axis,pts)]; union=set(pts)
            for i in reversed(touched):
                aa,pp=comps.pop(i); axes+=aa; union|=pp
            comps.append((axes,union))
        clear=set(); create={}
        for axes,pts in comps:
            clear|=pts
            longest=max(axes,key=lambda x:len(x[1]))
            power="nova" if len(longest[1])>=5 else "burst" if len(axes)>1 else longest[0] if len(pts)==4 else ""
            if power:
                options=[p for p in (*preferred,*sorted(pts)) if p in pts and not self.get(p).power]
                if options:
                    p=options[0]; create[p]=Gem(self.get(p).color,power)
        return clear,create
    def expand(self,clear,create,skip_nova=()):
        clear=set(clear); done=set()
        while clear-done:
            p=min(clear-done); done.add(p)
            g=self.get(p)
            if not g or p in create: continue
            r,c=p
            if g.power=="row": clear.update((r,i) for i in range(N))
            elif g.power=="col": clear.update((i,c) for i in range(N))
            elif g.power=="burst": clear.update((rr,cc) for rr,cc in CELLS if abs(rr-r)<=1 and abs(cc-c)<=1)
            elif g.power=="nova" and p not in skip_nova: clear.update(q for q in CELLS if self.get(q) and self.get(q).color==g.color)
        return clear
    def drop(self):
        motions=[]
        for c in range(N):
            order=range(N-1,-1,-1) if self.gravity==1 else range(N)
            keep=[(r,self.board[r][c]) for r in order if self.board[r][c] is not None]
            for i,r in enumerate(order):
                if i<len(keep): src,g=keep[i]
                else:
                    src=-(i-len(keep)+1) if self.gravity==1 else N+i-len(keep)
                    g=Gem(self.rng.randrange(self.level.colors))
                self.board[r][c]=g
                motions.append((src,r,c,g))
        self.snap("drop",motions=motions)
    def resolve(self,forced=None,create=None,preferred=(),skip_nova=(),is_tool=False):
        combo=0; total=0; specials=0
        for step in range(60):
            if step==0 and forced is not None: clear=set(forced); make=create or {}
            else:
                groups=runs(self.board)
                if not groups: break
                clear,make=self.plan(groups,preferred if step==0 else ())
            combo+=1
            clear=self.expand(clear,make,skip_nova if step==0 else ())
            surge=not is_tool and self.level.event=="surge" and self.turn>0 and self.turn%5==0
            points=len(clear)*10*min(combo,5)*(2 if surge else 1)+len(make)*30
            self.score+=points; total+=points; specials+=len(make)
            self.snap("flash",clear=clear,points=points,combo=combo)
            for p in clear:
                g=self.get(p)
                if g: self.collected[g.color]+=1
                if p in self.ice:
                    self.ice[p]-=1
                    if not self.ice[p]: del self.ice[p]
                self.put(p,make.get(p))
            self.drop()
        else:
            # Extremely unlikely long cascade; recover to a stable playable board.
            self.shuffle(free=True)
        self.best_combo=max(self.best_combo,combo)
        self.max_power+=specials
        self.message=f"+{total:,} points" + (f"  |  {combo}x cascade!" if combo>1 else "") + (f"  |  {specials} special gem(s)" if specials else "")
        if not is_tool and self.level.event=="rift" and self.turn and self.turn%5==0: self.message+="  |  Gravity shifted!"
    def ensure_playable(self):
        if not self.goals_met() and not possible(self.board): self.shuffle(free=True)
