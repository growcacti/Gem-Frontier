#!/usr/bin/env python3
"""Gem Frontier — expanded match-three game using the supplied gem artwork.
Inspired by the supplied Gemgem by Al Sweigart (Simplified BSD).
"""
import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
import math
import json
from pathlib import Path
from array import array
import pygame as pg
from engine import Game, LEVELS, ENDLESS, COLORS, ART, N, CELLS

ROOT=Path(__file__).resolve().parent
SAVE=Path.home()/".gem_frontier"/"progress.json"
W,H=1060,760
BX,BY,T=40,138,69
BOARD=pg.Rect(BX,BY,N*T,N*T)
NAVY=(13,19,34); PANEL=(22,32,51); EDGE=(47,65,89); WHITE=(235,242,252)
MUTED=(156,175,200); TEAL=(103,230,208); GOLD=(255,207,109); RED=(255,118,127)
REGULAR=(36,49,72)

def load_progress():
    default={"unlocked":1,"highs":{},"endless":0,"sound":True}
    try:
        raw=json.loads(SAVE.read_text())
        default["unlocked"]=max(1,min(len(LEVELS),int(raw.get("unlocked",1))))
        default["highs"]={str(k):max(0,int(v)) for k,v in raw.get("highs",{}).items()}
        default["endless"]=max(0,int(raw.get("endless",0)))
        default["sound"]=bool(raw.get("sound",True))
    except (OSError,ValueError,TypeError,AttributeError): pass
    return default

class App:
    def __init__(self):
        pg.init()
        self.window=pg.display.set_mode((W,H),pg.RESIZABLE)
        pg.display.set_caption("Gem Frontier")
        self.canvas=pg.Surface((W,H))
        self.clock=pg.time.Clock()
        self.fonts={s:pg.font.SysFont("dejavusans",s) for s in (14,16,18,20,23,28,34,44,56)}
        self.bold={s:pg.font.SysFont("dejavusans",s,bold=True) for s in (14,16,18,20,23,28,34,44,56)}
        self.images=[self.load_image(name) for name in ART]
        self.nova=self.load_image("black holed.png")
        self.progress=load_progress(); self.save_warning=""
        self.sound={}
        try:
            if not pg.mixer.get_init(): pg.mixer.init(frequency=44100,size=-16,channels=2)
            rate,fmt,channels=pg.mixer.get_init()
            if fmt==-16:
                for key,freq in (("match",720),("bad",190),("win",1100),("click",420)):
                    samples=array("h")
                    for i in range(int(rate*.12)):
                        v=int(3800*math.sin(2*math.pi*freq*i/rate)*(1-i/(rate*.12)))
                        samples.extend([v]*channels)
                    self.sound[key]=pg.mixer.Sound(buffer=samples)
        except (pg.error,ValueError): pass
        self.screen="menu"; self.buttons=[]; self.running=True; self.game=None
        self.selected=None; self.down=None; self.hinted=None; self.hammer_mode=False
        self.anim=[]; self.frame=None; self.elapsed=0; self.paused=False; self.result=""
        self.remaining=0.; self.level_index=0
    def load_image(self,name):
        try:
            im=pg.image.load(str(ROOT/"assets"/name)).convert_alpha()
            # Trim transparent margins, preserve artwork aspect ratio.
            bounds=im.get_bounding_rect()
            if bounds.width and bounds.height: im=im.subsurface(bounds).copy()
            scale=min(55/im.get_width(),55/im.get_height())
            return pg.transform.smoothscale(im,(max(1,round(im.get_width()*scale)),max(1,round(im.get_height()*scale))))
        except (pg.error,OSError):
            surf=pg.Surface((50,50),pg.SRCALPHA)
            pg.draw.polygon(surf,TEAL,[(25,0),(49,19),(25,49),(0,19)])
            return surf
    def save(self):
        try:
            SAVE.parent.mkdir(parents=True,exist_ok=True)
            tmp=SAVE.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.progress,indent=2))
            tmp.replace(SAVE); self.save_warning=""
        except OSError: self.save_warning="Progress could not be saved."
    def beep(self,key):
        if self.progress["sound"] and key in self.sound: self.sound[key].play()
    def sound_toggle(self):
        self.progress["sound"]=not self.progress["sound"]; self.save()
    def text(self,value,x,y,size=20,color=WHITE,bold=False,center=False):
        surf=(self.bold if bold else self.fonts)[size].render(str(value),True,color)
        rect=surf.get_rect(center=(x,y)) if center else surf.get_rect(topleft=(x,y))
        self.canvas.blit(surf,rect)
    def box(self,rect,color=PANEL,border=None,radius=12):
        pg.draw.rect(self.canvas,color,rect,border_radius=radius)
        if border: pg.draw.rect(self.canvas,border,rect,1,border_radius=radius)
    def button(self,label,rect,action,enabled=True,primary=False):
        rect=pg.Rect(rect); hover=rect.collidepoint(self.mouse)
        bg=(38,79,83) if primary else REGULAR
        if enabled and hover: bg=(52,111,109) if primary else (55,72,102)
        if not enabled: bg=(23,30,44)
        self.box(rect,bg,TEAL if primary and enabled else EDGE,9)
        self.text(label,rect.centerx,rect.centery,18,WHITE if enabled else MUTED,True,True)
        if enabled: self.buttons.append((rect,action))
    def bar(self,x,y,w,value,target,color=TEAL):
        self.box((x,y,w,8),(41,53,74),radius=4)
        if target and value>0: self.box((x,y,max(2,int(w*min(1,value/target))),8),color,radius=4)
    def start(self,index):
        self.level_index=index
        self.game=Game(ENDLESS if index==-1 else LEVELS[index])
        self.screen="game"; self.selected=None; self.hinted=None; self.down=None; self.hammer_mode=False
        self.anim=[]; self.frame=None; self.paused=False; self.result=""
        self.remaining=float(self.game.level.seconds)
    def menu(self):
        self.screen="menu"; self.frame=None; self.anim=[]; self.paused=False; self.result=""; self.down=None
    def show_levels(self): self.screen="levels"
    def show_help(self): self.screen="help"
    def draw_header(self,subtitle):
        self.text("GEM FRONTIER",40,29,34,WHITE,True)
        self.text(subtitle,42,76,18,MUTED)
    def draw_menu(self):
        self.draw_header("A match-three crystal adventure")
        for i,im in enumerate(self.images):
            center=(320+i*70,178+int(15*math.sin(i)))
            glow=pg.Surface((90,90),pg.SRCALPHA); pg.draw.circle(glow,(85,170,215,30),(45,45),43)
            self.canvas.blit(glow,glow.get_rect(center=center))
            self.canvas.blit(im,im.get_rect(center=center))
        self.text("Explore the crystal frontier",W//2,283,44,WHITE,True,True)
        self.text("Match gems, unlock powers and conquer 18 unique missions.",W//2,341,20,MUTED,center=True)
        unlocked=self.progress["unlocked"]
        self.button(f"Play level {unlocked}",(330,393,400,53),lambda:self.start(unlocked-1),primary=True)
        self.button("Choose a level",(330,458,400,48),self.show_levels)
        self.button("Free play  •  no limits",(330,517,400,48),lambda:self.start(-1))
        self.button("How to play",(330,576,192,48),self.show_help)
        self.button("Sound: "+("ON" if self.progress["sound"] else "OFF"),(538,576,192,48),self.sound_toggle)
        self.text(f"Free play best: {self.progress['endless']:,}    |    Levels unlocked: {unlocked}/{len(LEVELS)}",W//2,670,16,MUTED,center=True)
    def draw_levels(self):
        self.draw_header("Campaign  /  select an unlocked mission")
        self.button("Main menu",(825,37,195,44),self.menu)
        for i,lvl in enumerate(LEVELS):
            row,col=divmod(i,3); x=40+col*333; y=122+row*99
            unlocked=i<self.progress["unlocked"]; rect=pg.Rect(x,y,312,86)
            self.box(rect,PANEL if unlocked else (19,26,40),TEAL if unlocked and rect.collidepoint(self.mouse) else EDGE)
            self.text(f"{i+1:02}",x+15,y+11,28,TEAL if unlocked else MUTED,True)
            self.text(lvl.name,x+65,y+12,18,WHITE if unlocked else MUTED,True)
            tags=[]
            if lvl.ice: tags.append("Ice")
            if lvl.collect: tags.append("Collect")
            if lvl.seconds: tags.append("Timed")
            if lvl.event: tags.append(lvl.event.title())
            self.text(" • ".join(tags) or "Score target",x+65,y+40,14,MUTED)
            high=self.progress["highs"].get(str(i),0)
            self.text(f"Best {high:,}" if unlocked else "Locked",x+65,y+61,14,GOLD if high else MUTED)
            if unlocked: self.buttons.append((rect,lambda i=i:self.start(i)))
    def draw_help(self):
        self.draw_header("How to play")
        self.button("Main menu",(825,37,195,44),self.menu)
        cards=[
            ("Make a match","Click two neighboring gems, or drag one onto its neighbor.","Three of a kind in a straight line clears them. Invalid swaps are free."),
            ("Make special gems","Four in a line creates a line-clearing gem (horizontal or vertical).","A T/L shape creates a 3 × 3 burst; five in a line creates a Nova."),
            ("Trigger powers","Match a special gem to activate it, or swap two specials together.","Swap a Nova with any ordinary gem to clear gems of that color."),
            ("Complete the mission","Earn the score and finish all collection and ice goals before limits expire.","Match or blast a gem on ice to remove one layer. Thick ice takes two hits."),
            ("Watch the events","Surge doubles points every fifth valid swap; Rift reverses gravity every fifth swap.","Timed missions count down only while the board is waiting for your move."),
            ("Use your tools","Hint (H) highlights a swap; Hammer (B) clears a tile; Shuffle (S) resets gems.","Tools are limited per mission and don't spend a move. Pause with P or Esc."),
        ]
        for i,(title,l1,l2) in enumerate(cards):
            y=124+i*99; self.box((40,y,980,88),PANEL,EDGE)
            self.text(title,56,y+10,20,TEAL,True)
            self.text(l1,56,y+38,16,WHITE)
            self.text(l2,56,y+59,16,MUTED)
    def tile_rect(self,p):
        r,c=p; return pg.Rect(BX+c*T,BY+r*T,T,T)
    def draw_gem(self,g,x,y):
        if not g: return
        im=self.nova if g.power=="nova" else self.images[g.color]
        self.canvas.blit(im,im.get_rect(center=(round(x),round(y))))
        if g.power:
            # Small high-contrast glyph keyed to the power.
            xx,yy=round(x+17),round(y+18)
            pg.draw.circle(self.canvas,(12,19,32),(xx,yy),12)
            pg.draw.circle(self.canvas,GOLD,(xx,yy),12,2)
            if g.power=="row": pg.draw.line(self.canvas,GOLD,(xx-7,yy),(xx+7,yy),3)
            elif g.power=="col": pg.draw.line(self.canvas,GOLD,(xx,yy-7),(xx,yy+7),3)
            elif g.power=="burst":
                for dx,dy in ((1,0),(0,1),(1,1),(1,-1)): pg.draw.line(self.canvas,GOLD,(xx-dx*6,yy-dy*6),(xx+dx*6,yy+dy*6),2)
            else: pg.draw.circle(self.canvas,GOLD,(xx,yy),5,2)
    def draw_board(self):
        g=self.game; f=self.frame; board=f["board"] if f else g.board; ice=f["ice"] if f else g.ice
        self.box(BOARD.inflate(14,14),PANEL,EDGE)
        for p in CELLS:
            rect=self.tile_rect(p).inflate(-3,-3)
            self.box(rect,(27,39,60) if sum(p)%2 else (32,45,68),radius=7)
            if p in ice:
                self.box(rect,(43,88,112),(114,209,244),7)
                if ice[p]==2: pg.draw.rect(self.canvas,(177,238,255),rect.inflate(-7,-7),2,border_radius=5)
                pg.draw.line(self.canvas,(122,206,235),(rect.left+5,rect.bottom-5),(rect.left+18,rect.bottom-5),2)
        oldclip=self.canvas.get_clip(); self.canvas.set_clip(BOARD)
        frac=min(1,self.elapsed/self.duration()) if f else 0
        if f and f["kind"]=="drop":
            ease=1-(1-frac)**2
            for src,r,c,gem in f["motions"]:
                self.draw_gem(gem,BX+(c+.5)*T,BY+(src+(r-src)*ease+.5)*T)
        else:
            for p in CELLS:
                r,c=p; x,y=self.tile_rect(p).center
                if f and f["kind"]=="swap" and p in (f["a"],f["b"]):
                    other=f["b"] if p==f["a"] else f["a"]
                    ox,oy=self.tile_rect(other).center
                    x+=(ox-x)*frac; y+=(oy-y)*frac
                self.draw_gem(board[r][c],x,y)
                if f and f["kind"]=="flash" and p in f["clear"]:
                    alpha=int(180*(1-frac)+40)
                    glow=pg.Surface((T-4,T-4),pg.SRCALPHA); glow.fill((255,223,126,alpha))
                    self.canvas.blit(glow,self.tile_rect(p).inflate(-4,-4))
        self.canvas.set_clip(oldclip)
        if not f:
            for p,color in [(self.selected,GOLD),*((p,TEAL) for p in (self.hinted or ())) ]:
                if p is not None: pg.draw.rect(self.canvas,color,self.tile_rect(p).inflate(-3,-3),3,border_radius=8)
            p=self.cell(self.mouse)
            if p is not None and not self.result and not self.paused:
                pg.draw.rect(self.canvas,RED if self.hammer_mode else (114,134,168),self.tile_rect(p).inflate(-5,-5),2,border_radius=7)
    def draw_game(self):
        g=self.game; lvl=g.level
        self.draw_header(("FREE PLAY" if self.level_index==-1 else f"LEVEL {self.level_index+1:02} / {len(LEVELS)}")+"  •  "+lvl.name)
        self.button("Menu",(803,39,102,43),self.menu)
        self.button("Pause",(917,39,103,43),self.toggle_pause)
        self.draw_board()
        self.box((619,124,401,422),PANEL,EDGE)
        self.text("SCORE",642,140,14,MUTED,True)
        self.text(f"{g.score:,}",642,163,44,WHITE,True)
        if lvl.target:
            self.text(f"Target {lvl.target:,}",642,219,16,MUTED)
            self.bar(642,243,354,g.score,lvl.target)
        self.text("MOVES",642,267,14,MUTED,True)
        self.text(g.moves if lvl.moves else "Unlimited",642,289,28,GOLD if lvl.moves and g.moves<6 else WHITE,True)
        self.text("TIME" if lvl.seconds else "BEST CASCADE",821,267,14,MUTED,True)
        seconds=max(0,math.ceil(self.remaining))
        self.text(f"{seconds//60}:{seconds%60:02}" if lvl.seconds else f"{g.best_combo}x",821,289,28,RED if lvl.seconds and seconds<20 else WHITE,True)
        y=340
        if lvl.collect:
            c,target=lvl.collect
            im=pg.transform.smoothscale(self.images[c],(28,28)); self.canvas.blit(im,(642,y))
            self.text(f"{COLORS[c]}  {min(g.collected[c],target)}/{target}",683,y+3,18,TEAL if g.collected[c]>=target else WHITE,True)
            self.bar(642,y+36,354,g.collected[c],target); y+=57
        if lvl.ice:
            self.text(f"Ice tiles remaining: {len(g.ice)}",642,y,18,TEAL if not g.ice else WHITE,True)
            self.bar(642,y+29,354,lvl.ice-len(g.ice),lvl.ice); y+=49
        if lvl.event:
            next_at=5-g.turn%5
            msg=f"Surge: {next_at} swap(s) to double points" if lvl.event=="surge" else f"Rift: gravity {'down' if g.gravity==1 else 'up'} • flip in {next_at}"
            self.text(msg,642,489,16,GOLD)
        elif not lvl.collect and not lvl.ice: self.text("Build cascades and special gems.",642,388,18,MUTED)
        self.box((619,560,401,130),PANEL,EDGE)
        avail=not self.frame and not self.paused and not self.result
        self.button(f"Hint (H)  {g.hints}",(635,575,174,42),self.hint,avail and g.hints>0)
        self.button(f"Shuffle (S)  {g.shuffles}",(823,575,181,42),self.shuffle,avail and g.shuffles>0)
        self.button(f"Hammer (B)  {g.hammers}",(635,631,174,42),self.arm_hammer,avail and g.hammers>0,primary=self.hammer_mode)
        self.button("Sound "+("ON" if self.progress["sound"] else "OFF"),(823,631,181,42),self.sound_toggle,avail)
        msg="Select a gem to smash • B to cancel" if self.hammer_mode else g.message
        if self.frame and self.frame["kind"]=="flash":
            msg=f"+{self.frame['points']:,} points  •  Cascade {self.frame['combo']}"
        self.text(msg[:104],41,711,16,GOLD if self.hammer_mode else MUTED)
        if self.result or self.paused: self.draw_overlay()
    def draw_overlay(self):
        dim=pg.Surface((W,H),pg.SRCALPHA); dim.fill((6,10,20,200)); self.canvas.blit(dim,(0,0))
        self.buttons.clear(); self.box((265,180,530,400),PANEL,TEAL)
        if self.paused:
            title="Paused"; sub="Take your time — the clock is stopped."
            self.button("Resume",(335,350,390,51),self.toggle_pause,primary=True)
        elif self.result=="win":
            title="Mission complete!"; sub=f"Score {self.game.score:,}  •  Best cascade {self.game.best_combo}x"
            if self.level_index+1<len(LEVELS):
                self.button("Next level",(335,350,390,51),lambda:self.start(self.level_index+1),primary=True)
            else: self.button("Campaign complete!  Free play",(335,350,390,51),lambda:self.start(-1),primary=True)
        else:
            title="Mission ended"; sub="The move or time limit expired. Try a new strategy."
            self.button("Try again",(335,350,390,51),lambda:self.start(self.level_index),primary=True)
        self.text(title,530,250,34,GOLD if self.result=="win" else WHITE,True,True)
        self.text(sub,530,310,16,MUTED,center=True)
        self.button("Restart level",(335,418,390,46),lambda:self.start(self.level_index))
        self.button("Main menu",(335,477,390,46),self.menu)
    def cell(self,pos):
        if BOARD.collidepoint(pos): return ((pos[1]-BY)//T,(pos[0]-BX)//T)
    def toggle_pause(self):
        if not self.result: self.paused=not self.paused; self.down=None
    def hint(self):
        if not self.frame and not self.result and not self.paused:
            self.hinted=self.game.hint(); self.selected=None; self.hammer_mode=False
    def shuffle(self):
        if not self.frame and not self.result and not self.paused:
            self.game.frames=[]
            if self.game.shuffle(): self.queue()
    def arm_hammer(self):
        if not self.frame and not self.result and not self.paused and self.game.hammers:
            self.hammer_mode=not self.hammer_mode; self.selected=None; self.hinted=None
    def queue(self):
        self.selected=None; self.hinted=None; self.hammer_mode=False
        self.anim=self.game.frames[:]; self.frame=None; self.advance()
    def advance(self):
        self.elapsed=0
        if self.anim:
            self.frame=self.anim.pop(0)
            if self.frame["kind"]=="flash": self.beep("match")
        else: self.frame=None; self.check_result()
    def duration(self):
        return {"swap":.15,"flash":.19,"drop":.25,"shuffle":.30}.get(self.frame["kind"],.15) if self.frame else .15
    def check_result(self):
        if self.screen!="game" or self.frame or self.result: return
        g=self.game
        if self.level_index==-1:
            if g.score>self.progress["endless"]:
                self.progress["endless"]=g.score; self.save()
        else:
            self.result=g.outcome(self.remaining)
            if self.result:
                key=str(self.level_index)
                self.progress["highs"][key]=max(g.score,self.progress["highs"].get(key,0))
                if self.result=="win":
                    self.progress["unlocked"]=max(self.progress["unlocked"],min(len(LEVELS),self.level_index+2))
                    self.beep("win")
                self.save()
    def play(self,a,b):
        valid=self.game.play(a,b)
        if not valid: self.beep("bad")
        self.queue()
    def release(self,p):
        if self.hammer_mode:
            if p is not None and self.game.hammer(p): self.queue()
            return
        if p is None: self.selected=None; return
        if self.down is not None and self.down!=p:
            a=self.down
            if abs(a[0]-p[0])+abs(a[1]-p[1])==1: self.play(a,p); return
        if self.selected is not None and self.selected!=p and sum(abs(a-b) for a,b in zip(self.selected,p))==1:
            self.play(self.selected,p)
        else: self.selected=None if p==self.selected else p; self.hinted=None
    def logical(self,pos):
        ww,wh=self.window.get_size(); s=min(ww/W,wh/H); sw,sh=round(W*s),round(H*s)
        return (int((pos[0]-(ww-sw)//2)*W/max(1,sw)),int((pos[1]-(wh-sh)//2)*H/max(1,sh)))
    def run(self, max_frames=None):
        count=0
        while self.running:
            dt=min(.1,self.clock.tick(60)/1000)
            self.mouse=self.logical(pg.mouse.get_pos())
            # Paint and build hit targets before processing input.
            self.canvas.fill(NAVY); self.buttons=[]
            {"menu":self.draw_menu,"levels":self.draw_levels,"help":self.draw_help,"game":self.draw_game}[self.screen]()
            if self.save_warning: self.text(self.save_warning,700,730,14,RED)
            ww,wh=self.window.get_size(); scale=min(ww/W,wh/H); sz=(max(1,round(W*scale)),max(1,round(H*scale)))
            self.window.fill((5,8,15))
            self.window.blit(pg.transform.smoothscale(self.canvas,sz),((ww-sz[0])//2,(wh-sz[1])//2))
            pg.display.flip()
            for e in pg.event.get():
                if e.type==pg.QUIT: self.running=False
                elif e.type==pg.KEYDOWN:
                    if e.key==pg.K_ESCAPE:
                        if self.screen=="game" and not self.result: self.toggle_pause()
                        elif self.screen=="menu": self.running=False
                        else: self.menu()
                    elif self.screen=="game" and not self.result:
                        if e.key==pg.K_p: self.toggle_pause()
                        elif e.key==pg.K_h: self.hint()
                        elif e.key==pg.K_b: self.arm_hammer()
                        elif e.key==pg.K_s: self.shuffle()
                elif e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                    self.down=self.cell(self.logical(e.pos)) if self.screen=="game" and not self.frame and not self.paused and not self.result else None
                elif e.type==pg.MOUSEBUTTONUP and e.button==1:
                    pos=self.logical(e.pos); handled=False
                    for rect,action in self.buttons:
                        if rect.collidepoint(pos) and self.down is None:
                            action(); handled=True; self.buttons=[]; break
                    if not handled and self.screen=="game" and not self.frame and not self.paused and not self.result:
                        self.release(self.cell(pos))
                    self.down=None
            if self.screen=="game" and not self.paused and not self.result:
                if self.frame:
                    self.elapsed+=dt
                    if self.elapsed>=self.duration(): self.advance()
                elif self.game.level.seconds:
                    self.remaining=max(0,self.remaining-dt); self.check_result()
            count+=1
            if max_frames is not None and count>=max_frames: break
        pg.quit()

if __name__=="__main__":
    App().run()
