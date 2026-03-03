"""
Pokémon Chess — v7  Team Selection + 18 Types + Dynamic Camera + AI Thinking
=============================================================================
NEW in v7:
  • Team selection screen before every match
    - Human vs Human:  both players pick their type
    - Human vs AI:     human picks, AI draws randomly
    - AI vs AI:        both random (shown briefly then auto-starts)
  • All 18 Pokémon types available (from pokemon.py v2)
  • Board uses ALL_TEAM_FACTORIES — any type vs any type
  • Dynamic camera, AI thinking indicator, polished panel all preserved

HOW TO PLAY:
  1. Pick your team on the selection screen
  2. Click YOUR piece  →  bubble appears above it
  3. Click [⚔ MOVE] or [⚡ ABILITY] in the bubble
  4. Click a highlighted tile  →  action fires
"""

import pygame, sys, os, math, threading, urllib.request, time, random
from io import BytesIO
from typing import Optional, Tuple, Dict, List
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.engine.board import Board, Action, ActionType, GameStatus
from src.engine.pokemon import (
    ChessRole, SPRITE_URLS, PokemonPiece, Type,
    ALL_TEAM_FACTORIES
)
from src.rl.environment import PokemonChessEnv, RandomAgent

FPS = 60

# ── Type display metadata ────────────────────────────────────────────────────

TYPE_META: Dict[Type, Dict] = {
    Type.FIRE:     {"icon": "🔥", "color": (255, 100, 30),  "bg": (60, 18, 5)},
    Type.WATER:    {"icon": "💧", "color": (52,  198, 255), "bg": (5,  20, 60)},
    Type.GRASS:    {"icon": "🌿", "color": (60,  200, 80),  "bg": (8,  40, 10)},
    Type.ELECTRIC: {"icon": "⚡", "color": (255, 220, 40),  "bg": (45, 40, 5)},
    Type.ROCK:     {"icon": "🪨", "color": (180, 155, 100), "bg": (35, 28, 10)},
    Type.NORMAL:   {"icon": "⭐", "color": (200, 190, 170), "bg": (35, 30, 20)},
    Type.ICE:      {"icon": "❄",  "color": (140, 220, 255), "bg": (10, 30, 50)},
    Type.FIGHTING: {"icon": "🥊", "color": (220, 80,  60),  "bg": (45, 12, 8)},
    Type.POISON:   {"icon": "☠",  "color": (180, 80,  220), "bg": (30, 8,  45)},
    Type.GROUND:   {"icon": "🌍", "color": (200, 150, 60),  "bg": (40, 28, 5)},
    Type.FLYING:   {"icon": "🌬", "color": (130, 180, 255), "bg": (10, 20, 50)},
    Type.PSYCHIC:  {"icon": "🔮", "color": (255, 100, 180), "bg": (50, 8,  30)},
    Type.BUG:      {"icon": "🐛", "color": (130, 200, 60),  "bg": (15, 35, 5)},
    Type.GHOST:    {"icon": "👻", "color": (130, 90,  200), "bg": (20, 10, 40)},
    Type.DRAGON:   {"icon": "🐉", "color": (80,  100, 255), "bg": (10, 12, 55)},
    Type.DARK:     {"icon": "🌑", "color": (100, 80,  140), "bg": (18, 12, 28)},
    Type.STEEL:    {"icon": "⚙",  "color": (180, 190, 210), "bg": (25, 28, 38)},
    Type.FAIRY:    {"icon": "✨", "color": (255, 150, 200), "bg": (50, 10, 30)},
}

ALL_TYPES: List[Type] = list(TYPE_META.keys())


# ═══════════════════════════════════════════════════════════════════
#  LAYOUT
# ═══════════════════════════════════════════════════════════════════

class Layout:
    REF_W, REF_H = 1440, 900

    def __init__(self, sw: int, sh: int):
        self.SW = sw
        self.SH = sh
        self.BOARD_SCALE = 1.75
        self.S = min(sw / self.REF_W, sh / self.REF_H)
        self.S = max(0.45, min(self.S, 2.0))

        def s(v): return max(1, int(v * self.S))

        self.PANEL   = s(290)
        self.PNL_PAD = s(12)
        self.TW = int(s(76) * self.BOARD_SCALE)
        self.TH = self.TW // 2
        self.TD = s(16)
        self.SP = int(s(54) * (self.BOARD_SCALE * 0.9))
        self.HW = self.TW // 2
        self.HH = self.TH // 2
        self.BOARD_W = 8 * self.TW
        self.BOARD_H = 8 * self.TH + self.TD + self.SP + int(s(20))

        board_area_x = self.PANEL
        board_area_w = sw - self.PANEL
        self.AX_BASE = board_area_x + board_area_w // 2
        self.AY_BASE = (sh - self.BOARD_H) // 2 + self.SP + s(10)

        self.cam_x: float = 0.0
        self.cam_y: float = 0.0

        self.FS_TITLE  = s(22)
        self.FS_HEADER = s(16)
        self.FS_BODY   = s(12)
        self.FS_SMALL  = s(10)
        self.FS_MICRO  = s(9)
        self.FS_DMG    = s(32)
        self.FS_BIG    = s(62)
        self.FS_TOAST  = s(13)
        self.FS_BUBBLE = s(11)

    @property
    def AX(self): return int(self.AX_BASE + self.cam_x)
    @property
    def AY(self): return int(self.AY_BASE + self.cam_y)

    def iso(self, r, c):
        return int(self.AX + (c-r)*self.HW), int(self.AY + (c+r)*self.HH)

    def tcenter(self, r, c):
        tx, ty = self.iso(r, c)
        return tx, ty + self.HH

    def screen_to_grid(self, mx, my):
        u = (mx - self.AX) / self.HW
        v = (my - self.AY) / self.HH - 1.0
        r = int(round((v - u) / 2.0))
        c = int(round((v + u) / 2.0))
        if not (0 <= r < 8 and 0 <= c < 8): return None
        tx, ty = self.iso(r, c)
        cx, cy = tx, ty + self.HH
        if abs(mx-cx)/(self.HW+2) + abs(my-cy)/(self.HH+self.TD+4) <= 1.20:
            return (r, c)
        return None


# ═══════════════════════════════════════════════════════════════════
#  COLOURS
# ═══════════════════════════════════════════════════════════════════

BG      = (9, 7, 21)
PNL_BG  = (13, 10, 29)
PNL_SEP = (36, 30, 72)
WHT     = (255, 255, 255)
OFF     = (210, 205, 232)
MUTE    = (105, 98, 138)
FIRE_H  = (255, 168, 38)
WAT_H   = (52,  198, 255)
TL      = (232, 212, 170)
TD_COL  = (148, 128, 90)
HP_G    = (50,  215, 76)
HP_Y    = (238, 192, 40)
HP_R    = (222, 50,  50)
BURN_C  = (255, 86,  20)
FREZ_C  = (86,  200, 255)
AB_C    = (188, 78,  255)
MV_C    = (52,  218, 102)
AT_C    = (255, 52,  52)
MUD_C   = (86,  60,  26, 102)
THINK_C = (255, 220, 80)


# ═══════════════════════════════════════════════════════════════════
#  DATACLASSES
# ═══════════════════════════════════════════════════════════════════

@dataclass
class FloatLabel:
    x:float; y:float; text:str; color:Tuple
    size:int=28; life:float=1.3; age:float=0.0; vy:float=-50.0

@dataclass
class Particle:
    x:float; y:float; vx:float; vy:float; color:Tuple
    r:float=4.0; life:float=0.75; age:float=0.0

@dataclass
class Toast:
    text:str; color:Tuple; life:float=2.2; age:float=0.0

@dataclass
class BattleCard:
    atk:object; dfn:object; dmg:int; eff:float
    ab_name:Optional[str]; dfn_prev_hp:int
    life:float=3.5; age:float=0.0; hp_t:float=0.0

@dataclass
class Flash:
    color:Tuple; life:float=0.3; age:float=0.0


# ═══════════════════════════════════════════════════════════════════
#  SPRITES
# ═══════════════════════════════════════════════════════════════════

class Sprites:
    def __init__(self, sp_size: int):
        self.SP   = sp_size
        self.imgs: Dict[str, pygame.Surface] = {}
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self):
        for key, url in SPRITE_URLS.items():
            try:
                with urllib.request.urlopen(url, timeout=8) as r:
                    raw = pygame.image.load(BytesIO(r.read())).convert_alpha()
                self.imgs[key] = pygame.transform.smoothscale(raw, (self.SP, self.SP))
            except Exception:
                pass

    def get(self, key: str, team_type: Type) -> pygame.Surface:
        if key in self.imgs: return self.imgs[key]
        s = pygame.Surface((self.SP, self.SP), pygame.SRCALPHA)
        c = TYPE_META.get(team_type, TYPE_META[Type.FIRE])["color"]
        pygame.draw.circle(s, (*c, 210), (self.SP//2, self.SP//2), self.SP//2-2)
        return s

    def get_by_team(self, key: str, team: str, t1_type: Type, t2_type: Type,
                    t1_name: str) -> pygame.Surface:
        tt = t1_type if team == t1_name else t2_type
        return self.get(key, tt)

    def scaled(self, key: str, team_type: Type, size: int) -> pygame.Surface:
        return pygame.transform.smoothscale(self.get(key, team_type), (size, size))


# ═══════════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════════

def rrect(surf, col, rect, rad=8, bw=0, bc=None):
    pygame.draw.rect(surf, col, rect, border_radius=rad)
    if bw and bc:
        pygame.draw.rect(surf, bc, rect, bw, border_radius=rad)

def hpbar(surf, x, y, w, h, ratio):
    pygame.draw.rect(surf, (18,15,32), (x-1,y-1,w+2,h+2), border_radius=h)
    fw = max(0, int(w * max(0.0, min(1.0, ratio))))
    if fw:
        c = HP_G if ratio>0.5 else (HP_Y if ratio>0.25 else HP_R)
        pygame.draw.rect(surf, c, (x,y,fw,h), border_radius=h)

def glowc(surf, cx, cy, rad, col, n=2):
    for i in range(n,0,-1):
        r2=rad+i*4; a=max(0,34-i*12)
        s=pygame.Surface((r2*2,r2*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*col[:3],a), (r2,r2), r2)
        surf.blit(s, (cx-r2, cy-r2))

def pulse(t, spd=2.5, lo=0.5, hi=1.0):
    return lo+(hi-lo)*(0.5+0.5*math.sin(t*spd*math.pi))

def lerp(a, b, t):
    return a + (b - a) * t

def wraptext(font, text, maxw) -> List[str]:
    words=text.split(); lines=[]; line=""
    for w in words:
        test=line+w+" "
        if font.size(test)[0]>maxw and line:
            lines.append(line.rstrip()); line=w+" "
        else: line=test
    if line: lines.append(line.rstrip())
    return lines

def ttype(piece: PokemonPiece, t1_name: str, t1_type: Type, t2_type: Type) -> Type:
    return t1_type if piece.team == t1_name else t2_type

def team_color(piece: PokemonPiece, t1_name: str, t1_type: Type, t2_type: Type) -> Tuple:
    return TYPE_META[ttype(piece, t1_name, t1_type, t2_type)]["color"]


# ═══════════════════════════════════════════════════════════════════
#  ACTION BUBBLE
# ═══════════════════════════════════════════════════════════════════

class ActionBubble:
    def __init__(self, L: Layout):
        self.L = L
        self.visible = False
        self.piece   = None
        self.mode    = "move"
        self.rect_move:    Optional[pygame.Rect] = None
        self.rect_ability: Optional[pygame.Rect] = None
        self._bx = self._by = 0
        self._bw = self._bh = 0

    def attach(self, piece, scr_cx, scr_cy):
        L = self.L
        btn_w = max(72, int(84*L.S))
        btn_h = max(26, int(28*L.S))
        gap   = max(4,  int(5*L.S))
        pad   = max(6,  int(8*L.S))
        self._bw = btn_w*2+gap+pad*2
        self._bh = btn_h+pad*2
        self.visible = True; self.piece = piece; self.mode = "move"
        bx = scr_cx-self._bw//2
        by = scr_cy-L.SP-self._bh-max(10,int(12*L.S))
        bx = max(L.PANEL+4, min(bx, L.SW-self._bw-4))
        by = max(4, min(by, L.SH-self._bh-4))
        self._bx, self._by = bx, by
        self.rect_move    = pygame.Rect(bx+pad,            by+pad, btn_w, btn_h)
        self.rect_ability = pygame.Rect(bx+pad+btn_w+gap,  by+pad, btn_w, btn_h)

    def detach(self):
        self.visible = False; self.piece = None

    def click(self, mpos) -> Optional[str]:
        if not self.visible: return None
        if self.rect_move    and self.rect_move.collidepoint(mpos):    return "move"
        if self.rect_ability and self.rect_ability.collidepoint(mpos): return "ability"
        return None

    def hit(self, mpos) -> bool:
        if not self.visible: return False
        return pygame.Rect(self._bx,self._by,self._bw,self._bh).collidepoint(mpos)

    def draw(self, surf, t, f_body, f_micro):
        if not self.visible or not self.piece: return
        bx,by,bw,bh = self._bx,self._by,self._bw,self._bh
        rad = max(6, int(8*self.L.S))
        pygame.draw.rect(surf, (18,14,36), (bx,by,bw,bh), border_radius=rad)
        pygame.draw.rect(surf, (55,45,95), (bx,by,bw,bh), 2, border_radius=rad)
        pts = [(bx+bw//2-6,by+bh),(bx+bw//2+6,by+bh),(bx+bw//2,by+bh+9)]
        pygame.draw.polygon(surf,(18,14,36),pts)
        pygame.draw.polygon(surf,(55,45,95),pts,1)

        m_act = self.mode=="move"
        rrect(surf,(8,40,16) if m_act else (14,24,18), self.rect_move,
              rad=rad-1, bw=2, bc=MV_C if m_act else (30,55,36))
        ms = f_body.render("⚔  MOVE", True, MV_C if m_act else (40,90,52))
        surf.blit(ms, ms.get_rect(center=self.rect_move.center))

        cd    = self.piece.ability_cooldown
        ready = cd==0
        a_act = self.mode=="ability"
        if ready:
            abg=(28,10,50) if a_act else (18,12,30)
            abrd=AB_C if a_act else (55,28,88)
            atxt=AB_C if a_act else (85,42,130)
            lbl="⚡  ABILITY"
        else:
            abg=(20,18,28); abrd=(45,42,62); atxt=(75,70,100)
            lbl=f"⚡  CD {cd}"
        rrect(surf, abg, self.rect_ability, rad=rad-1, bw=2, bc=abrd)
        ab_s = f_body.render(lbl, True, atxt)
        surf.blit(ab_s, ab_s.get_rect(center=self.rect_ability.center))

        ab_nm = self.piece.ability.name+("" if ready else f" ({cd}t)")
        ns = f_micro.render(ab_nm, True, AB_C if ready else MUTE)
        surf.blit(ns, ns.get_rect(centerx=self.rect_ability.centerx,
                                   y=self.rect_ability.bottom+2))


# ═══════════════════════════════════════════════════════════════════
#  AI THINKING INDICATOR
# ═══════════════════════════════════════════════════════════════════

class AIThinkingIndicator:
    THINK_DELAY = 1.6

    def __init__(self):
        self.active      = False
        self.elapsed     = 0.0
        self._triggered  = False

    def start(self):
        self.active = True; self.elapsed = 0.0; self._triggered = False

    def stop(self):
        self.active = False; self.elapsed = 0.0; self._triggered = False

    def update(self, dt) -> bool:
        if not self.active: return False
        self.elapsed += dt
        if not self._triggered and self.elapsed >= self.THINK_DELAY:
            self._triggered = True; return True
        return False

    def draw(self, surf, px, py, pw, t, f_header, f_small, f_micro, team_type: Type):
        if not self.active: return py
        meta = TYPE_META.get(team_type, TYPE_META[Type.FIRE])
        col  = meta["color"]
        bg   = meta["bg"]

        bh  = max(58, int(70))
        box = pygame.Rect(px, py, pw, bh)
        rrect(surf, bg, box, rad=10, bw=2, bc=col)

        # Rotating hourglass
        angle = t * 200
        hx, hy = px+max(24,int(28)), py+bh//2
        r = max(11, int(13))
        a_rad = math.radians(angle)
        cos_a, sin_a = math.cos(a_rad), math.sin(a_rad)
        def rot(dx, dy): return (int(hx+cos_a*dx-sin_a*dy), int(hy+sin_a*dx+cos_a*dy))
        hg_top = [rot(-r,-r), rot(r,-r), rot(0,0)]
        hg_bot = [rot(-r, r), rot(r, r), rot(0,0)]
        hg_col = tuple(int(v*pulse(t,3.0,0.6,1.0)) for v in col)
        pygame.draw.polygon(surf, hg_col, hg_top)
        pygame.draw.polygon(surf, hg_col, hg_bot)
        pygame.draw.polygon(surf, (255,255,255), hg_top, 1)
        pygame.draw.polygon(surf, (255,255,255), hg_bot, 1)

        # Label
        lbl = f_header.render("AI THINKING", True, col)
        surf.blit(lbl, (hx+r+8, hy-lbl.get_height()//2-5))

        # Dot progress
        n_dots  = 5
        filled  = int((self.elapsed / self.THINK_DELAY) * n_dots)
        dot_r   = max(3, int(4))
        dot_gap = dot_r*3
        dsx     = hx+r+8
        dsy     = hy+5
        for i in range(n_dots):
            dc = col if i < filled else (50,45,75)
            pygame.draw.circle(surf, dc, (dsx+i*dot_gap, dsy), dot_r)

        return py+bh+f_micro.get_height()+8


# ═══════════════════════════════════════════════════════════════════
#  DYNAMIC CAMERA
# ═══════════════════════════════════════════════════════════════════

class DynamicCamera:
    LERP_SPEED   = 2.8
    PAN_STRENGTH = 0.35

    def __init__(self):
        self.target_x = 0.0
        self.target_y = 0.0

    def set_focus_tile(self, L: Layout, r: int, c: int):
        iso_x = L.AX_BASE + (c-r)*L.HW
        iso_y = L.AY_BASE + (c+r)*L.HH
        board_cx = L.AX_BASE
        board_cy = L.AY_BASE + 4*L.HH
        self.target_x = (board_cx - iso_x) * self.PAN_STRENGTH
        self.target_y = (board_cy - iso_y) * self.PAN_STRENGTH

    def set_focus_centroid(self, L: Layout, positions: List[Tuple[int,int]]):
        if not positions: return
        avg_r = sum(p[0] for p in positions) / len(positions)
        avg_c = sum(p[1] for p in positions) / len(positions)
        iso_x = L.AX_BASE + (avg_c-avg_r)*L.HW
        iso_y = L.AY_BASE + (avg_c+avg_r)*L.HH
        self.target_x = (L.AX_BASE - iso_x) * self.PAN_STRENGTH
        self.target_y = (L.AY_BASE + 4*L.HH - iso_y) * self.PAN_STRENGTH

    def reset(self):
        self.target_x = 0.0; self.target_y = 0.0

    def update(self, L: Layout, dt: float):
        spd = self.LERP_SPEED * dt
        L.cam_x = lerp(L.cam_x, self.target_x, min(1.0, spd*4))
        L.cam_y = lerp(L.cam_y, self.target_y, min(1.0, spd*4))
        max_pan = L.TW * 1.5
        L.cam_x = max(-max_pan, min(max_pan, L.cam_x))
        L.cam_y = max(-max_pan//2, min(max_pan//2, L.cam_y))


# ═══════════════════════════════════════════════════════════════════
#  TEAM SELECTION SCREEN
# ═══════════════════════════════════════════════════════════════════

class TeamSelectScreen:
    """
    Full-screen team selection.
    Returns (team1_type, team2_type) when complete.
    For modes where a team is random, it is chosen automatically.
    """
    COLS = 6   # types per row in the grid

    def __init__(self, screen: pygame.Surface, mode: str, fonts: dict):
        self.screen = screen
        self.mode   = mode
        self.fonts  = fonts
        self.t      = 0.0
        self.done   = False

        # Which player is selecting (1 or 2)
        self._player = 1
        self._team1: Optional[Type] = None
        self._team2: Optional[Type] = None
        self._hover: Optional[Type] = None

        # For AI vs AI auto-start countdown
        self._ai_countdown = 2.0

        # Pre-choose random teams for AI players
        self._ai_choice1 = random.choice(ALL_TYPES)
        self._ai_choice2 = random.choice(ALL_TYPES)
        while self._ai_choice2 == self._ai_choice1:
            self._ai_choice2 = random.choice(ALL_TYPES)

        # Build card rects — computed once
        self._card_rects: Dict[Type, pygame.Rect] = {}

    def _card_size(self):
        sw, sh = self.screen.get_size()
        n = len(ALL_TYPES)
        cols = self.COLS
        rows = math.ceil(n / cols)
        grid_w = min(sw - 80, int(sw * 0.85))
        card_w = (grid_w - (cols-1)*10) // cols
        card_h = max(52, int(card_w * 0.55))
        gx = (sw - (cols*card_w + (cols-1)*10)) // 2
        gy_start = int(sh * 0.28)
        return card_w, card_h, gx, gy_start, cols

    def _build_rects(self):
        card_w, card_h, gx, gy, cols = self._card_size()
        self._card_rects.clear()
        for i, t in enumerate(ALL_TYPES):
            row = i // cols
            col = i % cols
            x = gx + col*(card_w+10)
            y = gy + row*(card_h+10)
            self._card_rects[t] = pygame.Rect(x, y, card_w, card_h)

    def run(self) -> Tuple[Type, Type]:
        """Blocking run — returns (team1_type, team2_type)."""
        clock = pygame.time.Clock()
        self._build_rects()

        # AI vs AI: skip selection entirely
        if self.mode == "ai_vs_ai":
            return self._ai_choice1, self._ai_choice2

        while not self.done:
            dt = clock.tick(60) / 1000.0
            self.t += dt

            sw, sh = self.screen.get_size()
            mx, my = pygame.mouse.get_pos()
            self._hover = None
            for t2, rect in self._card_rects.items():
                if rect.collidepoint(mx, my):
                    self._hover = t2; break

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if ev.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode((ev.w,ev.h), pygame.RESIZABLE)
                    self._build_rects()
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if self._hover is not None:
                        self._pick(self._hover)

            self._draw()
            pygame.display.flip()

        return self._team1, self._team2

    def _pick(self, t: Type):
        if self._player == 1:
            self._team1 = t
            if self.mode == "human_vs_human":
                self._player = 2
            else:
                # human_vs_ai: AI gets random second team
                self._team2 = random.choice([x for x in ALL_TYPES if x != t])
                self.done = True
        else:
            # Player 2 picking (human_vs_human)
            self._team2 = t
            self.done = True

    def _draw(self):
        sw, sh = self.screen.get_size()
        self.screen.fill(BG)

        # Animated background dots
        step = 36
        for gx in range(0, sw, step):
            for gy in range(0, sh, step):
                pygame.draw.circle(self.screen, (20,16,42), (gx,gy), 1)

        # Title block
        f_big   = self.fonts["title"]
        f_head  = self.fonts["header"]
        f_body  = self.fonts["body"]
        f_small = self.fonts["small"]
        f_micro = self.fonts["micro"]

        title = "POKÉMON CHESS"
        ts = f_big.render(title, True, FIRE_H)
        shd = f_big.render(title, True, (0,0,0))
        self.screen.blit(shd, (sw//2 - ts.get_width()//2 + 2, int(sh*0.04)+2))
        self.screen.blit(ts,  (sw//2 - ts.get_width()//2,     int(sh*0.04)))

        # Sub heading — which player picks
        if self._player == 1:
            if self.mode == "human_vs_human":
                sub = "PLAYER 1 — Choose your team (bottom)"
                sub_col = FIRE_H
            else:
                sub = "YOU — Choose your team (bottom)"
                sub_col = WAT_H
        else:
            sub = "PLAYER 2 — Choose your team (top)"
            sub_col = WAT_H

        ss = f_head.render(sub, True, sub_col)
        pv = pulse(self.t, 1.4, 0.65, 1.0)
        ss_col = tuple(int(v*pv) for v in sub_col)
        ss2 = f_head.render(sub, True, ss_col)
        self.screen.blit(ss2, (sw//2 - ss.get_width()//2, int(sh*0.12)))

        # Already-picked badge
        if self._player == 2 and self._team1:
            meta1 = TYPE_META[self._team1]
            badge_txt = f"{meta1['icon']} P1: {self._team1.value.upper()}"
            bs = f_small.render(badge_txt, True, meta1["color"])
            bx = sw//2 - bs.get_width()//2
            rrect(self.screen, meta1["bg"],
                  pygame.Rect(bx-10, int(sh*0.18), bs.get_width()+20, bs.get_height()+8),
                  rad=8, bw=2, bc=meta1["color"])
            self.screen.blit(bs, (bx, int(sh*0.18)+4))

        # Type grid
        card_w, card_h, gx, gy, cols = self._card_size()
        for typ, rect in self._card_rects.items():
            meta   = TYPE_META[typ]
            col    = meta["color"]
            bg_c   = meta["bg"]
            icon   = meta["icon"]
            name   = typ.value.upper()
            is_hov = (self._hover == typ)
            is_p1  = (self._team1 == typ)

            # Blocked types (player 2 can't pick what player 1 picked)
            locked = (self._player == 2 and typ == self._team1)

            # Card bg
            bg_draw = tuple(min(255,v+20) for v in bg_c) if is_hov else bg_c
            rrect(self.screen, bg_draw, rect, rad=10,
                  bw=3 if (is_hov or is_p1) else 1,
                  bc=col if (is_hov or is_p1) else (40,35,65))

            if locked:
                ov = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                ov.fill((0,0,0,140))
                self.screen.blit(ov, rect.topleft)
                ls = f_micro.render("P1", True, MUTE)
                self.screen.blit(ls, ls.get_rect(center=rect.center))
                continue

            # Glow on hover
            if is_hov:
                glowc(self.screen, rect.centerx, rect.centery,
                      rect.width//2, col, n=2)

            # Icon + name
            icon_s  = f_head.render(icon, True, col)
            name_s  = f_small.render(name, True, col if is_hov else OFF)
            pad = max(6, int(8))
            self.screen.blit(icon_s, (rect.x+pad, rect.y + rect.height//2 - icon_s.get_height()//2))
            self.screen.blit(name_s, (rect.x+pad+icon_s.get_width()+4,
                                       rect.y + rect.height//2 - name_s.get_height()//2))

            # Show 3 representative Pokémon names from the factory
            factory = ALL_TEAM_FACTORIES.get(typ, {})
            roles_preview = [ChessRole.KING, ChessRole.QUEEN, ChessRole.ROOK]
            preview_names = []
            for rr in roles_preview:
                if rr in factory:
                    preview_names.append(factory[rr]().name.split()[0])
            if preview_names:
                preview_str = " · ".join(preview_names)
                prev_s = f_micro.render(preview_str, True, MUTE)
                if prev_s.get_width() < rect.width - pad*2:
                    self.screen.blit(prev_s, (rect.x+pad, rect.bottom-prev_s.get_height()-4))

        # Bottom hint
        hint = "Click a type to select it"
        if self._player == 2:
            hint = "PLAYER 2 — Click a type to select  (your type shown in BOLD)"
        hs = f_micro.render(hint, True, MUTE)
        self.screen.blit(hs, hs.get_rect(centerx=sw//2, y=sh-hs.get_height()-12))


# ═══════════════════════════════════════════════════════════════════
#  MAIN GAME
# ═══════════════════════════════════════════════════════════════════

class Game:

    def __init__(self, mode="human_vs_human", ai_team_slot="team2",
                 team1_type: Type = Type.FIRE, team2_type: Type = Type.WATER):
        # team1 = bottom (plays first), team2 = top
        # ai_team_slot: "team2" means AI plays as team2

        pygame.init()
        info = pygame.display.Info()
        SW   = max(800, int((info.current_w if info.current_w > 0 else 1440) * 0.92))
        SH   = max(550, int((info.current_h if info.current_h > 0 else 900)  * 0.92))

        pygame.display.set_caption("Pokémon Chess")
        self.screen = pygame.display.set_mode((SW, SH), pygame.RESIZABLE)
        self.clock  = pygame.time.Clock()

        self.mode         = mode
        self.ai_team_slot = ai_team_slot   # "team1" or "team2"
        self.team1_type   = team1_type
        self.team2_type   = team2_type

        self.board = Board(team1_type=team1_type, team2_type=team2_type)

        self._init_layout(SW, SH)

        self.camera   = DynamicCamera()
        self.ai_think = AIThinkingIndicator()

        self.agent = RandomAgent()
        self.sel:   Optional[Tuple] = None
        self.legal: List[Action]    = []
        self.amode: str             = "move"
        self.hover: Optional[Tuple] = None

        self.labels: List[FloatLabel] = []
        self.parts:  List[Particle]   = []
        self.toasts: List[Toast]      = []
        self.card:   Optional[BattleCard] = None
        self.flash:  Optional[Flash]      = None

        self.game_over = False
        self.winner    = ""
        self.t         = 0.0
        self._ai_move_ready = False

    def _init_layout(self, sw, sh):
        self.L      = Layout(sw, sh)
        self.spr    = Sprites(self.L.SP)
        self.bubble = ActionBubble(self.L)
        self._load_fonts()

    def _load_fonts(self):
        L = self.L
        def sf(name, sz, bold=False):
            try:    return pygame.font.SysFont(name, max(8,sz), bold=bold)
            except: return pygame.font.SysFont(None, max(8,sz))
        self.f_title  = sf("Georgia", L.FS_TITLE,  True)
        self.f_header = sf("Georgia", L.FS_HEADER, True)
        self.f_body   = sf("Verdana", L.FS_BODY)
        self.f_small  = sf("Verdana", L.FS_SMALL)
        self.f_micro  = sf("Verdana", L.FS_MICRO)
        self.f_dmg    = sf("Impact",  L.FS_DMG)
        self.f_big    = sf("Impact",  L.FS_BIG)
        self.f_toast  = sf("Verdana", L.FS_TOAST, True)
        self.f_bubble = sf("Verdana", L.FS_BUBBLE, True)

    # ── Convenience properties ───────────────────────────────────────────

    @property
    def t1name(self): return self.board.team1_name

    @property
    def t2name(self): return self.board.team2_name

    def _piece_type(self, piece: PokemonPiece) -> Type:
        return self.team1_type if piece.team == self.t1name else self.team2_type

    def _piece_col(self, piece: PokemonPiece) -> Tuple:
        return TYPE_META[self._piece_type(piece)]["color"]

    def _is_ai_turn(self) -> bool:
        if self.mode == "ai_vs_ai":
            return True
        if self.mode == "human_vs_ai":
            t = self.board.turn
            if self.ai_team_slot == "team2":
                return t == self.t2name
            else:
                return t == self.t1name
        return False

    # ═══════════════════════════════════════════════════════════════
    #  MAIN LOOP
    # ═══════════════════════════════════════════════════════════════

    def run(self):
        prev = time.time()
        while True:
            now = time.time(); dt = min(now-prev, 0.05); prev = now
            self.t += dt
            self.clock.tick(FPS)

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if ev.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode((ev.w,ev.h), pygame.RESIZABLE)
                    self._init_layout(ev.w, ev.h)
                if ev.type == pygame.KEYDOWN:
                    self._key(ev)
                if ev.type == pygame.MOUSEMOTION:
                    self.hover = self.L.screen_to_grid(*ev.pos)
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if self.card:
                        self.card = None
                    elif not self.game_over and not self.ai_think.active:
                        self._click(ev.pos)

            self._update(dt)
            self._draw()
            pygame.display.flip()

    # ═══════════════════════════════════════════════════════════════
    #  UPDATE
    # ═══════════════════════════════════════════════════════════════

    def _update(self, dt):
        for lst in (self.labels, self.parts, self.toasts):
            for o in lst: o.age += dt
        self.labels = [l for l in self.labels if l.age < l.life]
        self.parts  = [p for p in self.parts  if p.age < p.life]
        self.toasts = [t for t in self.toasts if t.age < t.life]
        for l in self.labels: l.y += l.vy*dt
        for p in self.parts:
            p.x += p.vx*dt; p.y += p.vy*dt; p.vy += 90*dt

        if self.card:
            self.card.age += dt; self.card.hp_t = min(1.0, self.card.age/0.55)
            if self.card.age > self.card.life: self.card = None
        if self.flash:
            self.flash.age += dt
            if self.flash.age > self.flash.life: self.flash = None

        # AI thinking
        if self.ai_think.active:
            fired = self.ai_think.update(dt)
            if fired:
                self.ai_think.stop()
                self._do_ai_turn()

        if not self.game_over and not self.card and not self.ai_think.active:
            if self._is_ai_turn():
                self.ai_think.start()
                ai_positions = [pos for pos, _ in self.board.pieces(self.board.turn)]
                self.camera.set_focus_centroid(self.L, ai_positions)

        self.camera.update(self.L, dt)

        if not self.game_over:
            s = self.board.game_status()
            if s != GameStatus.ONGOING:
                self.game_over = True
                if s == GameStatus.TEAM1_WINS:
                    self.winner = f"{self.t1name.upper()} WINS"
                    win_col = TYPE_META[self.team1_type]["color"]
                elif s == GameStatus.TEAM2_WINS:
                    self.winner = f"{self.t2name.upper()} WINS"
                    win_col = TYPE_META[self.team2_type]["color"]
                else:
                    self.winner = "DRAW"; win_col = WHT
                cx, cy = self.L.tcenter(3, 3)
                self._burst(cx, cy, 90, win_col)

    # ═══════════════════════════════════════════════════════════════
    #  INPUT
    # ═══════════════════════════════════════════════════════════════

    def _key(self, ev):
        if ev.key == pygame.K_r:
            launch(self.mode); return
        if ev.key == pygame.K_ESCAPE:
            self._deselect(); self.camera.reset()

    def _click(self, mpos):
        mx, my = mpos; L = self.L

        if self.bubble.visible:
            action = self.bubble.click(mpos)
            if action == "move":
                self.amode = "move"; self.bubble.mode = "move"
                if self.sel: self._compute_legal(self.sel)
                return
            elif action == "ability":
                piece = self.board.get(self.sel) if self.sel else None
                if piece and piece.ability_cooldown > 0:
                    self._toast(f"{piece.name}'s ability on cooldown ({piece.ability_cooldown}t)", HP_R)
                    return
                self.amode = "ability"; self.bubble.mode = "ability"
                if self.sel:
                    self._compute_legal(self.sel)
                    p2 = self.board.get(self.sel)
                    if p2 and not self.legal:
                        self._toast(f"No targets for {p2.ability.name}", HP_Y)
                    elif p2:
                        self._toast(f"⚡ {p2.ability.name} — click a purple tile!", AB_C)
                return
            if self.bubble.hit(mpos): return

        if mx < L.PANEL: return

        gp = L.screen_to_grid(mx, my)
        if gp is None:
            self._deselect(); return

        piece = self.board.get(gp)
        if self.sel is None:
            if piece and piece.team == self.board.turn:
                self._select(gp, piece)
        else:
            hits = [a for a in self.legal if a.to_pos == gp]
            if hits:
                self._execute(hits[0]); self._deselect()
            elif piece and piece.team == self.board.turn and gp != self.sel:
                self._select(gp, piece)
            elif gp == self.sel:
                pass
            else:
                self._deselect()

    def _select(self, gp, piece):
        self.sel = gp; self.amode = "move"
        self._compute_legal(gp)
        cx, cy = self.L.tcenter(*gp)
        self.bubble.attach(piece, cx, cy)
        self.camera.set_focus_tile(self.L, *gp)

    def _deselect(self):
        self.sel = None; self.legal = []; self.amode = "move"
        self.bubble.detach(); self.camera.reset()

    # ═══════════════════════════════════════════════════════════════
    #  GAME LOGIC
    # ═══════════════════════════════════════════════════════════════

    def _compute_legal(self, pos):
        all_legal = self.board.legal_actions(self.board.turn)
        if self.amode == "ability":
            self.legal = [a for a in all_legal
                          if a.from_pos == pos and a.action_type == ActionType.ABILITY]
        else:
            self.legal = [a for a in all_legal
                          if a.from_pos == pos and a.action_type != ActionType.ABILITY]

    def _execute(self, action):
        atk   = self.board.get(action.from_pos)
        dfn   = self.board.get(action.to_pos)
        prev  = dfn.current_hp if dfn else 0
        dsnap = dfn.clone() if dfn else None
        asnap = atk.clone() if atk else None
        events = self.board.apply_action(action)
        self.board.end_turn()
        self._handle_events(events, action, asnap, dsnap, prev)
        opp_positions = [pos for pos, _ in self.board.pieces(self.board.turn)]
        self.camera.set_focus_centroid(self.L, opp_positions)

    def _do_ai_turn(self):
        legal = self.board.legal_actions(self.board.turn)
        if not legal: return
        act   = legal[random.randint(0, len(legal)-1)]
        atk   = self.board.get(act.from_pos)
        dfn   = self.board.get(act.to_pos)
        prev  = dfn.current_hp if dfn else 0
        dsnap = dfn.clone() if dfn else None
        asnap = atk.clone() if atk else None
        events = self.board.apply_action(act)
        self.board.end_turn()
        self._handle_events(events, act, asnap, dsnap, prev)
        human_team = self.t1name if self.ai_team_slot == "team2" else self.t2name
        self.camera.set_focus_centroid(
            self.L, [pos for pos, _ in self.board.pieces(human_team)])

    def _handle_events(self, events, action, atk, dsnap, prev_hp):
        for ev in events:
            etype = ev.get("event","")
            cx, cy = self.L.tcenter(*action.to_pos)
            if etype == "move":
                self._toast(f"{ev.get('piece','?')} moved", MUTE, 1.0)
            elif etype == "attack":
                dmg = ev.get("damage", 0)
                col = self._piece_col(atk) if atk else WHT
                self._label(cx, cy-24, f"-{dmg} HP", col)
                self._burst(cx, cy, 22, col)
                if atk and dsnap:
                    from src.engine.pokemon import get_type_multiplier
                    self.card = BattleCard(atk=atk, dfn=dsnap, dmg=dmg,
                        eff=get_type_multiplier(atk.poke_type, dsnap.poke_type),
                        ab_name=None, dfn_prev_hp=prev_hp)
                self._toast(f"⚔ {ev.get('attacker','?')} hits {ev.get('defender','?')}  -{dmg}HP", col)
            elif etype == "captured":
                self._toast(f"💀 {ev.get('piece','?')} fainted!", HP_R, 2.5)
                self._burst(cx, cy, 42, HP_R)
            elif etype in ("ability_hit", "aoe_hit"):
                dmg     = ev.get("damage", 0)
                ab_name = ev.get("ability", atk.ability.name if atk else "Ability")
                self._label(cx, cy-32, f"⚡ -{dmg}", AB_C, size=max(22,int(30*self.L.S)))
                self._burst(cx, cy, 36, AB_C)
                if atk and dsnap:
                    from src.engine.pokemon import get_type_multiplier
                    self.card = BattleCard(atk=atk, dfn=dsnap, dmg=dmg,
                        eff=get_type_multiplier(atk.poke_type, dsnap.poke_type),
                        ab_name=ab_name, dfn_prev_hp=prev_hp)
                self.flash = Flash(color=AB_C[:3])
                self._toast(f"⚡ {ab_name}!  -{dmg} damage!", AB_C)
            elif etype == "status":
                st   = ev.get("status",""); targ = ev.get("target","?")
                sc   = BURN_C if st=="burned" else FREZ_C
                self._label(cx, cy-20, st.upper()+"!", sc, size=max(16,int(20*self.L.S)))
                self._toast(f"{'🔥' if st=='burned' else '❄'} {targ} is {st}!", sc)
            elif etype == "heal":
                amt = ev.get("amount", 0)
                self._label(cx, cy-20, f"+{amt} HP", HP_G, size=max(16,int(20*self.L.S)))
                self._toast(f"💚 {ev.get('piece','?')} healed {amt} HP", HP_G)
            elif etype == "pushback":
                self._toast(f"💨 {ev.get('target','?')} pushed back!", (220,200,100))
            elif etype == "shield":
                self._label(cx, cy-20, "SHIELD!", WAT_H, size=max(16,int(20*self.L.S)))
                self._toast(f"🛡 {ev.get('piece','?')} raised shield!", WAT_H)
            elif etype == "terrain":
                self._toast("Muddy terrain created!", (138,108,66))

    def _label(self, x, y, text, col, size=28):
        self.labels.append(FloatLabel(x=x, y=y, text=text, color=col, size=size))

    def _burst(self, cx, cy, n, col):
        for _ in range(n):
            a   = random.uniform(0, 2*math.pi)
            spd = random.uniform(45, 175)
            self.parts.append(Particle(x=cx, y=cy,
                vx=math.cos(a)*spd, vy=math.sin(a)*spd-88,
                color=col, r=random.uniform(2,4.5), life=random.uniform(0.4,0.9)))

    def _toast(self, text, col, life=2.0):
        self.toasts.append(Toast(text=text, color=col, life=life))
        self.toasts = self.toasts[-5:]

    # ═══════════════════════════════════════════════════════════════
    #  DRAW
    # ═══════════════════════════════════════════════════════════════

    def _draw(self):
        self.screen.fill(BG)
        self._dbg()
        self._dtiles()
        self._dhighlights()
        self._dpieces()
        self.bubble.draw(self.screen, self.t, self.f_bubble, self.f_micro)
        self._dparticles()
        self._dlabels()
        self._dpanel()
        self._dtoasts()
        if self.flash:     self._dflash()
        if self.card:      self._dcard()
        if self.game_over: self._dgameover()

    def _dbg(self):
        step = max(22, int(28*self.L.S))
        for gx in range(0, self.L.SW, step):
            for gy in range(0, self.L.SH, step):
                pygame.draw.circle(self.screen, (20,16,42), (gx,gy), 1)

    def _dtiles(self):
        L = self.L
        for r in range(7,-1,-1):
            for c in range(8):
                tx, ty = L.iso(r, c)
                top = TL if (r+c)%2==0 else TD_COL
                if self.hover == (r,c):
                    top = tuple(min(255,v+28) for v in top)
                pts = [(tx,ty),(tx+L.HW,ty+L.HH),(tx,ty+L.TH),(tx-L.HW,ty+L.HH)]
                pygame.draw.polygon(self.screen, top, pts)
                pygame.draw.polygon(self.screen, (0,0,0), pts, 1)
                lf = tuple(int(v*0.50) for v in top)
                pygame.draw.polygon(self.screen, lf, [
                    (tx-L.HW,ty+L.HH),(tx,ty+L.TH),(tx,ty+L.TH+L.TD),(tx-L.HW,ty+L.HH+L.TD)])
                rf = tuple(int(v*0.68) for v in top)
                pygame.draw.polygon(self.screen, rf, [
                    (tx,ty+L.TH),(tx+L.HW,ty+L.HH),(tx+L.HW,ty+L.HH+L.TD),(tx,ty+L.TH+L.TD)])
                if (r,c) in self.board.terrain:
                    mud = pygame.Surface((L.TW,L.TH), pygame.SRCALPHA)
                    pygame.draw.polygon(mud, MUD_C, [(L.HW,0),(L.TW,L.HH),(L.HW,L.TH),(0,L.HH)])
                    self.screen.blit(mud, (tx-L.HW, ty))
        for c in range(8):
            tx, ty = L.iso(7, c)
            self.screen.blit(self.f_micro.render(chr(ord('a')+c), True, (115,102,76)),
                             (tx-3, ty+L.TH+L.TD+2))
        for r in range(8):
            tx, ty = L.iso(r, 7)
            self.screen.blit(self.f_micro.render(str(8-r), True, (115,102,76)),
                             (tx+L.HW+3, ty+L.HH-6))

    def _dhighlights(self):
        L = self.L
        if not self.sel: return
        p = pulse(self.t, 3.0, 0.3, 1.0)
        tx, ty = L.iso(*self.sel)
        hl = pygame.Surface((L.TW,L.TH), pygame.SRCALPHA)
        pygame.draw.polygon(hl, (255,225,48,int(115*p)),
            [(L.HW,0),(L.TW,L.HH),(L.HW,L.TH),(0,L.HH)])
        self.screen.blit(hl, (tx-L.HW, ty))
        pygame.draw.polygon(self.screen, (255,225,48),
            [(tx,ty),(tx+L.HW,ty+L.HH),(tx,ty+L.TH),(tx-L.HW,ty+L.HH)], 2)
        for act in self.legal:
            tr, tc = act.to_pos; tx2, ty2 = L.iso(tr, tc)
            pts2 = [(tx2,ty2),(tx2+L.HW,ty2+L.HH),(tx2,ty2+L.TH),(tx2-L.HW,ty2+L.HH)]
            if act.action_type == ActionType.ABILITY:
                fc, rc = (*AB_C,108), AB_C
            elif act.action_type == ActionType.ATTACK:
                fc, rc = (*AT_C,118), AT_C
            else:
                fc, rc = (*MV_C,90), MV_C
            hl2 = pygame.Surface((L.TW,L.TH), pygame.SRCALPHA)
            pygame.draw.polygon(hl2, fc, [(L.HW,0),(L.TW,L.HH),(L.HW,L.TH),(0,L.HH)])
            self.screen.blit(hl2, (tx2-L.HW, ty2))
            pygame.draw.polygon(self.screen, rc, pts2, 2)

    def _dpieces(self):
        L = self.L
        for r in range(7,-1,-1):
            for c in range(8):
                piece = self.board.get((r,c))
                if not piece: continue
                tx, ty = L.iso(r, c)
                cx = tx; cy = ty + L.HH
                bob = math.sin(self.t*1.8+(r*8+c)*0.65)*2.5
                gc  = self._piece_col(piece)
                glowc(self.screen, cx, cy+5, max(12,int(15*L.S)), gc)
                spr = self.spr.get(piece.sprite_key, self._piece_type(piece))
                if piece.status == "burned":
                    spr = spr.copy()
                    ov  = pygame.Surface((L.SP,L.SP), pygame.SRCALPHA)
                    ov.fill((255,50,0,int(66*pulse(self.t,4))))
                    spr.blit(ov, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
                elif piece.status == "frozen":
                    spr = spr.copy()
                    ov  = pygame.Surface((L.SP,L.SP), pygame.SRCALPHA)
                    ov.fill((74,180,255,int(76*pulse(self.t,2))))
                    spr.blit(ov, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
                bx = cx-L.SP//2; by = cy-L.SP+int(bob)
                self.screen.blit(spr, (bx, by))
                bw = L.SP+4
                hpbar(self.screen, cx-bw//2, by+L.SP+2, bw, max(4,int(5*L.S)), piece.hp_ratio())
                hp_s = self.f_micro.render(str(piece.current_hp), True, gc)
                self.screen.blit(hp_s, (cx+bw//2+2, by+L.SP))
                cd = piece.ability_cooldown
                if cd > 0:
                    dot_r = max(2, int(3*L.S))
                    for i in range(cd):
                        dx = cx-(cd-1)*dot_r*2+i*dot_r*4
                        pygame.draw.circle(self.screen, (255,192,42),
                            (dx, by-max(6,int(8*L.S))), dot_r)
                if piece.status:
                    sc = BURN_C if piece.status=="burned" else FREZ_C
                    pygame.draw.circle(self.screen, sc, (bx+L.SP-3, by+3), max(3,int(4*L.S)))
                    pygame.draw.circle(self.screen, WHT, (bx+L.SP-3, by+3), max(3,int(4*L.S)), 1)

    def _dparticles(self):
        for p in self.parts:
            a  = int(255*(1-p.age/p.life))
            r2 = max(1, int(p.r*(1-p.age/p.life)))
            s  = pygame.Surface((r2*2,r2*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p.color[:3],a), (r2,r2), r2)
            self.screen.blit(s, (int(p.x)-r2, int(p.y)-r2))

    def _dlabels(self):
        for lb in self.labels:
            a = int(255*(1-lb.age/lb.life))
            try:    f = pygame.font.SysFont("Impact", lb.size)
            except: f = self.f_dmg
            surf = f.render(lb.text, True, lb.color); surf.set_alpha(a)
            self.screen.blit(surf, (int(lb.x)-surf.get_width()//2, int(lb.y)))

    def _dflash(self):
        a  = int(70*(1-self.flash.age/self.flash.life))
        ov = pygame.Surface((self.L.SW, self.L.SH), pygame.SRCALPHA)
        ov.fill((*self.flash.color, a)); self.screen.blit(ov, (0,0))

    # ═══════════════════════════════════════════════════════════════
    #  PANEL
    # ═══════════════════════════════════════════════════════════════

    def _dpanel(self):
        L  = self.L; P = L.PANEL; px = L.PNL_PAD; pw = P - px*2
        t1m = TYPE_META[self.team1_type]
        t2m = TYPE_META[self.team2_type]

        # Background
        pygame.draw.rect(self.screen, PNL_BG, (0,0,P,L.SH))
        pygame.draw.rect(self.screen, (28,22,60), (0,0,3,L.SH))
        pygame.draw.rect(self.screen, PNL_SEP, (P-2,0,2,L.SH))

        step = max(40, int(50*L.S))
        for y in range(0, L.SH, step):
            pygame.draw.line(self.screen, (22,18,46), (0,y), (P-2,y))

        py = int(10*L.S)

        # ── Title bar ─────────────────────────────────────────────
        half = pw//2
        pygame.draw.rect(self.screen, t1m["color"], (px, py, half, max(3,int(3*L.S))), border_radius=2)
        pygame.draw.rect(self.screen, t2m["color"], (px+half, py, pw-half, max(3,int(3*L.S))), border_radius=2)
        py += max(3,int(3*L.S)) + max(6,int(7*L.S))

        # Title
        shd = self.f_title.render("POKÉMON CHESS", True, (0,0,0))
        ts  = self.f_title.render("POKÉMON CHESS", True, t1m["color"])
        self.screen.blit(shd, (px+2, py+2))
        self.screen.blit(ts,  (px, py))
        py += ts.get_height() + max(2,int(3*L.S))

        # Team subtitle
        sub1 = self.f_micro.render(f"{t1m['icon']} {self.t1name.upper()}", True, t1m["color"])
        sub_vs = self.f_micro.render("  ⚔  ", True, (120,112,168))
        sub2 = self.f_micro.render(f"{self.t2name.upper()} {t2m['icon']}", True, t2m["color"])
        self.screen.blit(sub1, (px, py))
        self.screen.blit(sub_vs, (px+sub1.get_width(), py))
        self.screen.blit(sub2, (px+sub1.get_width()+sub_vs.get_width(), py))
        py += sub1.get_height() + max(6,int(8*L.S))

        pygame.draw.line(self.screen, PNL_SEP, (px,py), (P-px,py)); py += max(8,int(10*L.S))

        # ── Turn badge ────────────────────────────────────────────
        is_t1   = self.board.turn == self.t1name
        cur_meta = t1m if is_t1 else t2m
        tc  = cur_meta["color"]
        tbg = cur_meta["bg"]
        pv  = pulse(self.t, 1.5, 0.55, 1.0)
        bh  = max(44, int(50*L.S))
        badge = pygame.Rect(px, py, pw, bh)
        rrect(self.screen, tbg, badge, rad=max(8,int(10*L.S)), bw=2,
              bc=tuple(int(v*pv) for v in tc))
        pygame.draw.rect(self.screen, tuple(int(v*pv*0.7) for v in tc),
                         (px+4, py+2, pw-8, max(2,int(2*L.S))), border_radius=2)
        icon = cur_meta["icon"]
        tl_s = self.f_header.render(f"{icon}  {self.board.turn.upper()}  TO MOVE", True,
                                     tuple(int(v*pv) for v in tc))
        self.screen.blit(tl_s, tl_s.get_rect(center=badge.center))
        py += bh + max(4,int(5*L.S))

        # Turn counter pill
        tn_s   = self.f_micro.render(f"Turn {self.board.turn_number}", True, MUTE)
        pill_w = tn_s.get_width()+14; pill_h = tn_s.get_height()+6
        pill_x = px+pw//2-pill_w//2
        rrect(self.screen, (22,18,48), pygame.Rect(pill_x,py,pill_w,pill_h),
              rad=pill_h//2, bw=1, bc=PNL_SEP)
        self.screen.blit(tn_s, (pill_x+7, py+3))
        py += pill_h + max(8,int(10*L.S))

        pygame.draw.line(self.screen, PNL_SEP, (px,py), (P-px,py)); py += max(8,int(10*L.S))

        # ── AI Thinking ───────────────────────────────────────────
        if self.ai_think.active:
            cur_type = self.team1_type if self.board.turn == self.t1name else self.team2_type
            py = self.ai_think.draw(self.screen, px, py, pw, self.t,
                                    self.f_header, self.f_small, self.f_micro, cur_type)
            pygame.draw.line(self.screen, PNL_SEP, (px,py), (P-px,py)); py += max(8,int(10*L.S))

        # ── How to play ───────────────────────────────────────────
        py = self._dhow(px, py, pw)
        pygame.draw.line(self.screen, PNL_SEP, (px,py), (P-px,py)); py += max(8,int(10*L.S))

        # ── Piece card ────────────────────────────────────────────
        if self.sel:
            piece = self.board.get(self.sel)
            if piece: py = self._dpiece_card(piece, px, py, pw)
        else:
            idle_s = self.f_small.render("Click a piece to select it", True, MUTE)
            self.screen.blit(idle_s, (px, py)); py += idle_s.get_height() + max(6,int(8*L.S))

        pygame.draw.line(self.screen, PNL_SEP, (px,py), (P-px,py)); py += max(8,int(10*L.S))

        # ── Teams ─────────────────────────────────────────────────
        py = self._dteams(px, py, pw, t1m, t2m)
        pygame.draw.line(self.screen, PNL_SEP, (px,py), (P-px,py)); py += max(6,int(8*L.S))

        # ── Legend ────────────────────────────────────────────────
        lbl_header = self.f_micro.render("LEGEND", True, (76,70,110))
        self.screen.blit(lbl_header, (px, py)); py += lbl_header.get_height()+max(3,int(4*L.S))
        dot = max(8,int(10*L.S)); gap = max(12,int(15*L.S))
        for col, lbl in [(MV_C,"Move"),(AT_C,"Attack"),(AB_C,"Ability")]:
            pygame.draw.rect(self.screen, col, (px, py+2, dot, dot-2), border_radius=2)
            ls = self.f_micro.render(lbl, True, (162,155,196))
            self.screen.blit(ls, (px+gap, py)); py += ls.get_height()+max(3,int(4*L.S))

        # Hotkeys bottom
        py2 = L.SH - self.f_micro.get_height() - max(6,int(8*L.S))
        pygame.draw.line(self.screen, PNL_SEP, (px,py2-4), (P-px,py2-4))
        hot = self.f_micro.render("[ESC] Deselect    [R] New Game", True, (76,70,110))
        self.screen.blit(hot, hot.get_rect(centerx=P//2, y=py2))

    def _dhow(self, px, py, pw):
        L     = self.L
        steps = [("①","Click YOUR piece"),("②","MOVE or ABILITY"),("③","Click lit tile")]
        row_h = max(14, int(16*L.S))
        box_h = row_h*(len(steps)+1)+int(14*L.S)
        box   = pygame.Rect(px, py, pw, box_h)
        rrect(self.screen, (18,14,38), box, rad=max(6,int(8*L.S)), bw=1, bc=PNL_SEP)
        hdr = self.f_micro.render("HOW TO PLAY", True, (78,72,112))
        self.screen.blit(hdr, (px+8, py+5))
        pygame.draw.circle(self.screen, FIRE_H,
            (px+8+hdr.get_width()+6, py+5+hdr.get_height()//2), 2)
        py += row_h+2
        for num, step in steps:
            ns = self.f_micro.render(num, True, FIRE_H)
            ss = self.f_small.render(step, True, OFF)
            self.screen.blit(ns, (px+6, py))
            self.screen.blit(ss, (px+18, py)); py += row_h
        py += 6
        return py

    def _dpiece_card(self, piece, px, py, pw):
        L     = self.L
        sp_sz = max(36, int(48*L.S))
        row   = max(12, int(13*L.S))
        pad   = max(6,  int(7*L.S))
        pt    = self._piece_type(piece)
        meta  = TYPE_META[pt]
        bg    = meta["bg"]
        brd   = meta["color"]

        ab_lines = len(wraptext(self.f_micro, piece.ability.description, pw-20))
        card_h   = sp_sz+row*6+ab_lines*row+pad*3
        card_rect = pygame.Rect(px, py, pw, card_h)
        rrect(self.screen, bg, card_rect, rad=max(7,int(9*L.S)), bw=2, bc=brd)
        strip = pygame.Rect(px+2, py+2, pw-4, max(3,int(3*L.S)))
        pygame.draw.rect(self.screen, brd, strip, border_radius=max(4,int(5*L.S)))

        ix = px+pad; iy = py+pad+max(3,int(3*L.S))+2
        mini = pygame.transform.smoothscale(self.spr.get(piece.sprite_key, pt), (sp_sz,sp_sz))
        self.screen.blit(mini, (ix, iy))

        tx = ix+sp_sz+pad
        ns = self.f_header.render(piece.name, True, brd)
        self.screen.blit(ns, (tx, iy))
        rs = self.f_micro.render(
            f"{piece.role.value.upper()} · {piece.poke_type.value.upper()}", True, MUTE)
        self.screen.blit(rs, (tx, iy+ns.get_height()+2))

        iy2 = iy+sp_sz+pad
        self.screen.blit(self.f_small.render(f"HP  {piece.current_hp}/{piece.max_hp}", True, OFF),(ix,iy2)); iy2+=row
        hpbar(self.screen, ix, iy2, pw-pad*2, max(5,int(6*L.S)), piece.hp_ratio()); iy2+=row-2
        ats = self.f_small.render(f"ATK  {piece.attack}", True, (255,152,70))
        dfs = self.f_small.render(f"DEF  {piece.defense}", True, (70,198,255))
        self.screen.blit(ats,(ix,iy2)); self.screen.blit(dfs,(ix+pw//2-pad,iy2)); iy2+=row
        rdy = piece.ability_cooldown==0
        ac  = (50,215,75) if rdy else (198,112,35)
        self.screen.blit(self.f_small.render(f"⚡  {piece.ability.name}", True, ac),(ix,iy2)); iy2+=row-2
        self.screen.blit(self.f_micro.render("READY ✓" if rdy else f"Cooldown: {piece.ability_cooldown}t",True,ac),(ix,iy2)); iy2+=row-2
        for line in wraptext(self.f_micro, piece.ability.description, pw-pad*2):
            self.screen.blit(self.f_micro.render(line,True,(145,138,178)),(ix,iy2)); iy2+=row-2
        if piece.status:
            sc = BURN_C if piece.status=="burned" else FREZ_C
            self.screen.blit(self.f_small.render(
                f"{'🔥' if piece.status=='burned' else '❄'} {piece.status.upper()} ({piece.status_turns}t)",
                True, sc),(ix,iy2))
        return py+card_h+8

    def _dteams(self, px, py, pw, t1m, t2m):
        hdr = self.f_micro.render("T E A M S", True, (76,70,110))
        self.screen.blit(hdr, (px, py)); py += hdr.get_height()+max(5,int(6*self.L.S))
        bar_h = max(4, int(5*self.L.S))
        for tname, tmeta in [(self.t1name, t1m),(self.t2name, t2m)]:
            ps    = self.board.pieces(tname)
            cnt   = len(ps)
            total = sum(p.current_hp for _,p in ps)
            maxhp = sum(p.max_hp for _,p in ps) if ps else 1
            col   = tmeta["color"]
            row_h2 = self.f_small.get_height()+bar_h*2+max(10,int(12*self.L.S))
            rrect(self.screen, tmeta["bg"],
                  pygame.Rect(px, py, pw, row_h2), rad=max(5,int(6*self.L.S)), bw=1, bc=(40,35,70))
            ns   = self.f_small.render(f"{tmeta['icon']} {tname.title()}", True, col)
            stat = self.f_micro.render(f"{cnt} pieces  ·  {total} HP", True, MUTE)
            self.screen.blit(ns,   (px+6, py+3))
            self.screen.blit(stat, (px+pw-stat.get_width()-6, py+3+ns.get_height()//2-stat.get_height()//2))
            bar_y = py+ns.get_height()+max(4,int(5*self.L.S))
            hpbar(self.screen, px+4, bar_y,              pw-8, bar_h, cnt/16)
            hpbar(self.screen, px+4, bar_y+bar_h+max(2,int(3*self.L.S)), pw-8, bar_h, total/max(1,maxhp))
            py += row_h2+max(5,int(6*self.L.S))
        return py

    def _dtoasts(self):
        L  = self.L; cx = int(L.AX); by = L.SH-12
        for i, toast in enumerate(reversed(self.toasts)):
            ratio = min(1.0,(toast.life-toast.age)/0.35); a = int(212*ratio)
            ts = self.f_toast.render(toast.text, True, toast.color)
            tw, th = ts.get_size()
            bg = pygame.Surface((tw+20,th+8), pygame.SRCALPHA)
            bg.fill((10,8,26,min(190,a)))
            pygame.draw.rect(bg,(*toast.color[:3],min(160,a)),(0,0,tw+20,th+8),2,border_radius=7)
            ts.set_alpha(a)
            bx = cx-(tw+20)//2; bx = max(L.PANEL+4, min(bx, L.SW-tw-24))
            self.screen.blit(bg,  (bx, by-i*28-th-8))
            self.screen.blit(ts,  (bx+10, by-i*28-th-4))

    # ═══════════════════════════════════════════════════════════════
    #  BATTLE CARD
    # ═══════════════════════════════════════════════════════════════

    def _dcard(self):
        cp = self.card; L = self.L
        PW = min(580, int(L.SW*0.75)); PH = min(310, int(L.SH*0.62))
        bx = (L.SW-PW)//2; by = (L.SH-PH)//2
        slide = min(1.0, cp.age/0.2); by_a = int(by+40*(1-slide))

        dim = pygame.Surface((L.SW,L.SH), pygame.SRCALPHA)
        dim.fill((0,0,0,int(152*slide))); self.screen.blit(dim,(0,0))

        pygame.draw.rect(self.screen,(14,10,34),(bx,by_a,PW,PH),border_radius=16)
        pygame.draw.rect(self.screen,(50,40,92),(bx,by_a,PW,PH),2,border_radius=16)

        atk = cp.atk; dfn = cp.dfn
        ac  = TYPE_META[self._piece_type(atk)]["color"]
        dc  = TYPE_META[self._piece_type(dfn)]["color"]

        hdr = f"⚡ {cp.ab_name}!" if cp.ab_name else "⚔  BATTLE"
        hs  = self.f_header.render(hdr, True, AB_C if cp.ab_name else WHT)
        self.screen.blit(hs, hs.get_rect(centerx=bx+PW//2, y=by_a+10))

        spr_sz = min(82, int(PH*0.30))
        ax = bx+max(20,int(PW*0.04)); ay = by_a+max(40,int(PH*0.15))
        asp = self.spr.scaled(atk.sprite_key, self._piece_type(atk), spr_sz)
        self.screen.blit(asp, (ax, ay))
        ns = self.f_header.render(atk.name, True, ac)
        self.screen.blit(ns, (ax, ay+spr_sz+2))
        hpbar(self.screen, ax, ay+spr_sz+ns.get_height()+4, spr_sz+20, 5, atk.hp_ratio())
        self.screen.blit(self.f_micro.render(f"HP {atk.current_hp}/{atk.max_hp}", True, OFF),
                         (ax, ay+spr_sz+ns.get_height()+12))

        vs = self.f_big.render("VS", True, (55,45,95))
        self.screen.blit(vs, vs.get_rect(centerx=bx+PW//2, centery=by_a+PH//2-10))

        dx = bx+PW-ax-spr_sz-max(20,int(PW*0.04)); dy = ay
        dsp = pygame.transform.flip(self.spr.scaled(dfn.sprite_key, self._piece_type(dfn), spr_sz), True, False)
        self.screen.blit(dsp, (dx, dy))
        dn = self.f_header.render(dfn.name, True, dc)
        self.screen.blit(dn, (dx+spr_sz-dn.get_width(), dy+spr_sz+2))

        prev_r = cp.dfn_prev_hp/max(1,dfn.max_hp); curr_r = dfn.current_hp/max(1,dfn.max_hp)
        bar_x = dx; bar_w = spr_sz+20
        hpbar(self.screen, bar_x, dy+spr_sz+dn.get_height()+4, bar_w, 5,
              prev_r+(curr_r-prev_r)*cp.hp_t)
        self.screen.blit(self.f_micro.render(f"HP {dfn.current_hp}/{dfn.max_hp}", True, OFF),
                         (bar_x+bar_w-self.f_micro.size(f"HP {dfn.current_hp}/{dfn.max_hp}")[0],
                          dy+spr_sz+dn.get_height()+12))

        dmg_s = self.f_dmg.render(f"-{cp.dmg}", True, HP_R)
        self.screen.blit(dmg_s, dmg_s.get_rect(centerx=dx+spr_sz//2, y=dy+spr_sz+40))

        eff = cp.eff
        if eff>=2.0:   et,ec,eb = "SUPER EFFECTIVE!",   (255,214,40),(54,33,0)
        elif eff<=0.5: et,ec,eb = "NOT VERY EFFECTIVE",  (145,140,182),(20,17,35)
        elif eff==0.0: et,ec,eb = "NO EFFECT",           MUTE,(16,14,28)
        else:          et,ec,eb = "NORMAL HIT",           OFF,(20,17,35)
        es = self.f_small.render(et, True, ec); ew = es.get_width()+20
        er = pygame.Rect(bx+PW//2-ew//2, by_a+PH-46, ew, 22)
        rrect(self.screen, eb, er, rad=7, bw=1, bc=ec)
        self.screen.blit(es, es.get_rect(center=er.center))

        dm = self.f_micro.render("Click anywhere to dismiss", True, (62,57,98))
        self.screen.blit(dm, dm.get_rect(centerx=bx+PW//2, y=by_a+PH-22))

    # ═══════════════════════════════════════════════════════════════
    #  GAME OVER
    # ═══════════════════════════════════════════════════════════════

    def _dgameover(self):
        L  = self.L
        ov = pygame.Surface((L.SW,L.SH), pygame.SRCALPHA); ov.fill((0,0,0,170))
        self.screen.blit(ov, (0,0))
        cx  = int(L.AX)
        # Pick winner color
        if self.t1name.upper() in self.winner:
            win_col = TYPE_META[self.team1_type]["color"]
        elif self.t2name.upper() in self.winner:
            win_col = TYPE_META[self.team2_type]["color"]
        else:
            win_col = WHT
        w1 = self.f_big.render(self.winner, True, win_col)
        self.screen.blit(w1, w1.get_rect(centerx=cx, y=L.SH//2-80))
        w2 = self.f_header.render("V I C T O R Y", True, WHT)
        self.screen.blit(w2, w2.get_rect(centerx=cx, y=L.SH//2+10))
        w3 = self.f_body.render("Press  R  to play again", True, (162,156,202))
        self.screen.blit(w3, w3.get_rect(centerx=cx, y=L.SH//2+40))


# ═══════════════════════════════════════════════════════════════════
#  LAUNCH HELPER — runs selection then game
# ═══════════════════════════════════════════════════════════════════

def launch(mode: str = "human_vs_human", ai_team_slot: str = "team2"):
    pygame.init()
    info = pygame.display.Info()
    SW   = max(800, int((info.current_w if info.current_w > 0 else 1440)*0.92))
    SH   = max(550, int((info.current_h if info.current_h > 0 else 900) *0.92))
    screen = pygame.display.set_mode((SW,SH), pygame.RESIZABLE)
    pygame.display.set_caption("Pokémon Chess  ·  Team Select")

    def sf(name, sz, bold=False):
        try:    return pygame.font.SysFont(name, max(8,sz), bold=bold)
        except: return pygame.font.SysFont(None, max(8,sz))

    S = min(SW/1440, SH/900); S = max(0.45, min(S, 2.0))
    def s(v): return max(1,int(v*S))
    fonts = {
        "title":  sf("Impact",  s(56), True),
        "header": sf("Georgia", s(18), True),
        "body":   sf("Verdana", s(13)),
        "small":  sf("Verdana", s(11)),
        "micro":  sf("Verdana", s(9)),
    }

    sel = TeamSelectScreen(screen, mode, fonts)
    t1, t2 = sel.run()

    # For human_vs_ai the human always plays team1 (bottom)
    g = Game(mode=mode, ai_team_slot=ai_team_slot, team1_type=t1, team2_type=t2)
    g.screen = screen
    g._init_layout(SW, SH)
    g.run()


# ═══════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════

def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["human_vs_human","human_vs_ai","ai_vs_ai"],
                   default="human_vs_human")
    p.add_argument("--ai-team", choices=["team1","team2"], default="team2",
                   help="Which slot the AI occupies in human_vs_ai mode")
    args = p.parse_args()
    launch(mode=args.mode, ai_team_slot=args.ai_team)

if __name__ == "__main__":
    main()