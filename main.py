"""
Pokémon Chess — Complete Rewrite
Fixes: proper isometric centering, exact click detection,
       modern dark panel UI, clear ability workflow with visual guide.
"""

import pygame, sys, os, math, threading, urllib.request, time, random
from io import BytesIO
from typing import Optional, Tuple, Dict, List
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.engine.board import Board, Action, ActionType, GameStatus
from src.engine.pokemon import ChessRole, SPRITE_URLS, PokemonPiece
from src.rl.environment import PokemonChessEnv, RandomAgent

# ══════════════════════════════════════════════════════════════════════
#  LAYOUT — all sizes tuned so the board fits perfectly
# ══════════════════════════════════════════════════════════════════════

SW, SH   = 1440, 900           # screen
PNL_W    = 300                 # left panel width
PNL_RPAD = 14                  # inner padding for panel

# Tile geometry
TW = 80      # full width of the iso diamond  (left-point to right-point)
TH = 40      # full height of the iso diamond (top-point to bottom-point)
TD = 18      # 3-D depth extrusion
SP = 60      # sprite size

FPS = 60

# ── Isometric anchor ───────────────────────────────────────────────────
#
# Standard isometric layout:
#   tile (r,c) top-point is at:
#     screen_x = AX + (c - r) * TW/2
#     screen_y = AY + (c + r) * TH/2
#
# The board diamond spans:
#   x: from AX - 7*TW/2  (tile 7,0 left-point)
#      to   AX + 7*TW/2  (tile 0,7 right-point)
#   y: from AY            (tile 0,0 top)
#      to   AY + 7*TH     (tile 7,7 bottom-point)
#      + TD for cube face + SP for sprite clearance above row-0
#
# We want the full diamond centred horizontally in the area right of panel.
#   board_area_left  = PNL_W
#   board_area_right = SW
#   => AX = PNL_W + (SW - PNL_W) / 2   [horizontal centre of board area]
#
# Vertically we want some top margin for row-0 sprites (they render above AY)
#   sprite hang-above = SP - TH/2 ≈ 40 px
#   board total height = 7*TH + TD = 280 + 18 = 298
#   => AY = 30 + SP     [top margin + sprite clearance]

AX = PNL_W + (SW - PNL_W) // 2     # 870
AY = 30 + SP                         # 90

def iso(r: int, c: int) -> Tuple[int, int]:
    """Returns the TOP POINT of the tile diamond — where the apex is."""
    sx = AX + (c - r) * (TW // 2)
    sy = AY + (c + r) * (TH // 2)
    return sx, sy

def tile_diamond(r: int, c: int):
    """Four corners of the tile top-face diamond."""
    tx, ty = iso(r, c)
    return [
        (tx,        ty),            # top
        (tx + TW//2, ty + TH//2),  # right
        (tx,        ty + TH),      # bottom
        (tx - TW//2, ty + TH//2),  # left
    ]

def screen_to_grid(mx: int, my: int) -> Optional[Tuple[int,int]]:
    """
    Exact inverse of iso().
    iso(r,c) gives the TOP APEX of the diamond:
        tx = AX + (c-r)*HW
        ty = AY + (c+r)*HH
    Diamond CENTRE is at (tx, ty+HH).
    So:  u  = (mx-AX)/HW  = c-r
         v  = (my-AY)/HH - 1  = c+r   (because centre_y = ty+HH)
    """
    HW = TW // 2
    HH = TH // 2
    u  = (mx - AX) / HW          # c - r
    v  = (my - AY) / HH - 1.0   # c + r
    cf = (u + v) / 2.0
    rf = (v - u) / 2.0
    r  = int(math.floor(rf + 0.5))
    c  = int(math.floor(cf + 0.5))
    if not (0 <= r < 8 and 0 <= c < 8):
        return None
    # Accept if click is within the diamond top-face (generous tolerance for 3-D faces)
    tx, ty = iso(r, c)
    cx_tile, cy_tile = tx, ty + HH
    # Normalised diamond distance: |dx/HW| + |dy/HH| <= 1
    nd = abs(mx - cx_tile) / (HW + 2) + abs(my - cy_tile) / (HH + TD + 4)
    if nd <= 1.15:
        return (r, c)
    return None

def point_in_diamond(px, py, pts) -> bool:
    """Check if (px,py) is inside the iso diamond defined by 4 corner pts."""
    top, right, bot, left = pts
    cx = top[0]
    cy_top = top[1];  cy_bot = bot[1]
    cy_mid = (cy_top + cy_bot) / 2
    half_w = (right[0] - left[0]) / 2
    half_h = (cy_bot - cy_top) / 2
    if half_w == 0 or half_h == 0:
        return False
    dx = abs(px - cx) / half_w
    dy = abs(py - cy_mid) / half_h
    return dx + dy <= 1.05   # slight tolerance

# ══════════════════════════════════════════════════════════════════════
#  COLOURS
# ══════════════════════════════════════════════════════════════════════

BG         = (9,   7,  22)
PNL_BG     = (13,  10, 30)
PNL_SEP    = (38,  33, 78)
WHITE      = (255, 255, 255)
OFF_WHITE  = (210, 205, 232)
MUTED      = (110, 105, 145)
FIRE_HI    = (255, 168,  38)
FIRE_MID   = (220,  90,  20)
WATER_HI   = ( 55, 198, 255)
WATER_MID  = ( 20,  90, 210)
TILE_LIGHT = (232, 212, 170)
TILE_DARK  = (148, 128,  90)
HP_GRN     = ( 52, 215,  78)
HP_YLW     = (240, 195,  42)
HP_RED     = (222,  52,  52)
BURN_C     = (255,  88,  22)
FREEZE_C   = ( 88, 200, 255)
ABILITY_C  = (188,  80, 255)
MUD_C      = ( 88,  62,  28, 105)

# ══════════════════════════════════════════════════════════════════════
#  ANIMATION TYPES
# ══════════════════════════════════════════════════════════════════════

@dataclass
class FloatLabel:
    x: float; y: float; text: str; color: Tuple
    size: int = 28; life: float = 1.3; age: float = 0.0; vy: float = -52.0

@dataclass
class Particle:
    x: float; y: float; vx: float; vy: float; color: Tuple
    r: float = 4.0; life: float = 0.75; age: float = 0.0

@dataclass
class Toast:
    text: str; color: Tuple; life: float = 2.2; age: float = 0.0

@dataclass
class BattleCard:
    atk: object; dfn: object; dmg: int; eff: float
    ability_name: Optional[str]; dfn_prev_hp: int
    life: float = 3.5; age: float = 0.0; hp_t: float = 0.0   # hp animation 0→1

@dataclass
class Flash:
    color: Tuple; life: float = 0.3; age: float = 0.0

# ══════════════════════════════════════════════════════════════════════
#  SPRITE LOADER
# ══════════════════════════════════════════════════════════════════════

class Sprites:
    def __init__(self):
        self.imgs: Dict[str, pygame.Surface] = {}
        self.done = False
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self):
        for key, url in SPRITE_URLS.items():
            try:
                with urllib.request.urlopen(url, timeout=7) as resp:
                    data = resp.read()
                raw = pygame.image.load(BytesIO(data)).convert_alpha()
                self.imgs[key] = pygame.transform.smoothscale(raw, (SP, SP))
            except Exception:
                pass
        self.done = True

    def get(self, key: str, team: str) -> pygame.Surface:
        if key in self.imgs:
            return self.imgs[key]
        # Coloured placeholder
        surf = pygame.Surface((SP, SP), pygame.SRCALPHA)
        c = FIRE_HI if team == "fire" else WATER_HI
        pygame.draw.circle(surf, (*c, 210), (SP//2, SP//2), SP//2 - 2)
        f = pygame.font.SysFont("Arial", 11, bold=True)
        t = f.render(key[:3].upper(), True, (255,255,255))
        surf.blit(t, t.get_rect(center=(SP//2, SP//2)))
        return surf

# ══════════════════════════════════════════════════════════════════════
#  DRAWING UTILS
# ══════════════════════════════════════════════════════════════════════

def rrect(surf, col, rect, rad=8, bw=0, bc=None):
    pygame.draw.rect(surf, col, rect, border_radius=rad)
    if bw and bc:
        pygame.draw.rect(surf, bc, rect, bw, border_radius=rad)

def hpbar(surf, x, y, w, h, ratio):
    pygame.draw.rect(surf, (18,16,34), (x-1,y-1,w+2,h+2), border_radius=h)
    fw = max(0, int(w * max(0.0, min(1.0, ratio))))
    if fw:
        c = HP_GRN if ratio > 0.5 else (HP_YLW if ratio > 0.25 else HP_RED)
        pygame.draw.rect(surf, c, (x, y, fw, h), border_radius=h)

def glow(surf, cx, cy, rad, col, layers=3):
    for i in range(layers, 0, -1):
        r2 = rad + i * 4
        a  = max(0, 38 - i * 10)
        s  = pygame.Surface((r2*2, r2*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*col[:3], a), (r2, r2), r2)
        surf.blit(s, (cx - r2, cy - r2))

def pulse(t, spd=2.5, lo=0.55, hi=1.0):
    return lo + (hi - lo) * (0.5 + 0.5 * math.sin(t * spd * math.pi))

def wrap(font, text, maxw) -> List[str]:
    words = text.split(); lines = []; line = ""
    for w in words:
        test = line + w + " "
        if font.size(test)[0] > maxw and line:
            lines.append(line.rstrip()); line = w + " "
        else:
            line = test
    if line: lines.append(line.rstrip())
    return lines

# ══════════════════════════════════════════════════════════════════════
#  GAME
# ══════════════════════════════════════════════════════════════════════

class Game:

    def __init__(self, mode="human_vs_human", ai_team="water"):
        pygame.init()
        pygame.display.set_caption("Pokémon Chess  ·  Fire vs Water")
        self.screen = pygame.display.set_mode((SW, SH))
        self.clock  = pygame.time.Clock()

        self.mode    = mode
        self.ai_team = ai_team
        self.board   = Board()
        self.spr     = Sprites()
        self.agent   = RandomAgent()

        # Interaction
        self.sel:  Optional[Tuple] = None     # selected grid pos
        self.legal: List[Action]   = []       # legal actions for selected piece
        self.amode: str            = "move"   # "move" | "ability"
        self.hover: Optional[Tuple]= None

        # Animations
        self.labels:   List[FloatLabel] = []
        self.parts:    List[Particle]   = []
        self.toasts:   List[Toast]      = []
        self.card:     Optional[BattleCard] = None
        self.flash:    Optional[Flash]      = None
        self.ability_hint_alpha: float = 0.0  # for ability tutorial fade

        self.game_over = False
        self.winner    = ""
        self.t         = 0.0

        self._btn_ability: Optional[pygame.Rect] = None
        self._btn_move:    Optional[pygame.Rect] = None

        self._load_fonts()

    # ── Fonts ─────────────────────────────────────────────────────────
    def _load_fonts(self):
        def sf(name, sz, bold=False):
            try:    return pygame.font.SysFont(name, sz, bold=bold)
            except: return pygame.font.SysFont(None, sz)
        self.f_title  = sf("Georgia", 26, bold=True)
        self.f_header = sf("Georgia", 18, bold=True)
        self.f_body   = sf("Verdana", 13)
        self.f_small  = sf("Verdana", 11)
        self.f_micro  = sf("Verdana", 10)
        self.f_dmg    = sf("Impact",  36)
        self.f_big    = sf("Impact",  72)
        self.f_toast  = sf("Verdana", 14, bold=True)

    # ══════════════════════════════════════════════════════════════════
    #  MAIN LOOP
    # ══════════════════════════════════════════════════════════════════

    def run(self):
        prev = time.time()
        while True:
            now  = time.time()
            dt   = min(now - prev, 0.05)
            prev = now
            self.t += dt
            self.clock.tick(FPS)

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if ev.type == pygame.KEYDOWN:
                    self._key(ev)
                if ev.type == pygame.MOUSEMOTION:
                    self.hover = screen_to_grid(*ev.pos)
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if self.card:
                        self.card = None   # dismiss card on any click
                    elif not self.game_over:
                        self._click(ev.pos)

            self._update(dt)
            self._draw()
            pygame.display.flip()

    # ══════════════════════════════════════════════════════════════════
    #  UPDATE
    # ══════════════════════════════════════════════════════════════════

    def _update(self, dt):
        # Advance all animation objects
        for lst in (self.labels, self.parts, self.toasts):
            for obj in lst: obj.age += dt
        self.labels = [l for l in self.labels if l.age < l.life]
        self.parts  = [p for p in self.parts  if p.age < p.life]
        self.toasts = [t for t in self.toasts if t.age < t.life]
        for l in self.labels: l.y += l.vy * dt
        for p in self.parts:
            p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 90 * dt

        if self.card:
            self.card.age += dt
            self.card.hp_t = min(1.0, self.card.age / 0.55)
            if self.card.age > self.card.life: self.card = None

        if self.flash:
            self.flash.age += dt
            if self.flash.age > self.flash.life: self.flash = None

        # Ability hint fades in when ability mode is active
        target_alpha = 1.0 if self.amode == "ability" else 0.0
        self.ability_hint_alpha += (target_alpha - self.ability_hint_alpha) * min(1.0, dt*6)

        # AI move
        if not self.game_over and not self.card:
            if (self.mode == "human_vs_ai" and self.board.turn == self.ai_team) \
                    or self.mode == "ai_vs_ai":
                pygame.time.delay(250)
                self._ai_turn()

        if not self.game_over:
            s = self.board.game_status()
            if s != GameStatus.ONGOING:
                self.game_over = True
                self.winner = s.value.replace("_", " ").upper()
                self._burst(AX, AY + 200, 90,
                            FIRE_HI if "FIRE" in self.winner else WATER_HI)

    # ══════════════════════════════════════════════════════════════════
    #  INPUT
    # ══════════════════════════════════════════════════════════════════

    def _key(self, ev):
        if ev.key == pygame.K_r:
            self.__init__(self.mode, self.ai_team); return
        if ev.key == pygame.K_ESCAPE:
            self.sel = None; self.legal = []; self.amode = "move"
        if ev.key == pygame.K_a:
            self._toggle_ability()
        if ev.key == pygame.K_m:
            self.amode = "move"
            if self.sel: self._compute_legal(self.sel)

    def _toggle_ability(self):
        if not self.sel: return
        self.amode = "ability" if self.amode == "move" else "move"
        self._compute_legal(self.sel)
        if self.amode == "ability":
            piece = self.board.get(self.sel)
            if piece and not piece.can_use_ability:
                self._toast(f"{piece.name}'s ability is on cooldown ({piece.ability_cooldown} turns)!", HP_RED)
            elif piece:
                self._toast(f"Ability: {piece.ability.name} — click a purple tile!", ABILITY_C)

    def _click(self, mpos):
        mx, my = mpos

        # Panel button clicks
        if mx < PNL_W:
            if self._btn_ability and self._btn_ability.collidepoint(mpos):
                self._toggle_ability()
            elif self._btn_move and self._btn_move.collidepoint(mpos):
                self.amode = "move"
                if self.sel: self._compute_legal(self.sel)
            return

        gp = screen_to_grid(mx, my)
        if gp is None:
            self.sel = None; self.legal = []; self.amode = "move"; return

        piece = self.board.get(gp)

        if self.sel is None:
            # No selection: pick a piece
            if piece and piece.team == self.board.turn:
                self.sel = gp; self.amode = "move"
                self._compute_legal(gp)
                self._toast(f"Selected {piece.name}  —  press A for ability", MUTED, 1.5)
        else:
            # Piece already selected
            hits = [a for a in self.legal if a.to_pos == gp]
            if hits:
                self._execute(hits[0])
                self.sel = None; self.legal = []; self.amode = "move"
            elif piece and piece.team == self.board.turn:
                # Re-select another friendly piece
                self.sel = gp; self.amode = "move"
                self._compute_legal(gp)
                self._toast(f"Selected {piece.name}  —  press A for ability", MUTED, 1.5)
            else:
                self.sel = None; self.legal = []; self.amode = "move"

    # ══════════════════════════════════════════════════════════════════
    #  GAME LOGIC
    # ══════════════════════════════════════════════════════════════════

    def _compute_legal(self, pos):
        all_legal = self.board.legal_actions(self.board.turn)
        if self.amode == "ability":
            self.legal = [a for a in all_legal
                          if a.from_pos == pos and a.action_type == ActionType.ABILITY]
        else:
            self.legal = [a for a in all_legal
                          if a.from_pos == pos and a.action_type != ActionType.ABILITY]

    def _execute(self, action: Action):
        atk  = self.board.get(action.from_pos)
        dfn  = self.board.get(action.to_pos)
        prev = dfn.current_hp if dfn else 0
        dsnap = dfn.clone()   if dfn else None
        asnap = atk.clone()   if atk else None
        events = self.board.apply_action(action)
        self.board.end_turn()
        self._handle_events(events, action, asnap, dsnap, prev)

    def _ai_turn(self):
        legal = self.board.legal_actions(self.board.turn)
        if not legal: return
        idx   = random.randint(0, len(legal)-1)
        act   = legal[idx]
        atk   = self.board.get(act.from_pos)
        dfn   = self.board.get(act.to_pos)
        prev  = dfn.current_hp if dfn else 0
        dsnap = dfn.clone()    if dfn else None
        asnap = atk.clone()    if atk else None
        events = self.board.apply_action(act)
        self.board.end_turn()
        self._handle_events(events, act, asnap, dsnap, prev)

    def _handle_events(self, events, action, atk, dsnap, prev_hp):
        for ev in events:
            etype = ev.get("event", "")
            cx, cy = self._tcenter(*action.to_pos)

            if etype == "move":
                self._toast(f"{ev['piece']} moved", MUTED, 1.0)

            elif etype == "attack":
                dmg = ev.get("damage", 0)
                col = FIRE_HI if atk and atk.team == "fire" else WATER_HI
                self._label(cx, cy - 24, f"-{dmg} HP", col)
                self._burst(cx, cy, 20, col)
                if atk and dsnap:
                    from src.engine.pokemon import get_type_multiplier
                    self.card = BattleCard(atk=atk, dfn=dsnap, dmg=dmg,
                        eff=get_type_multiplier(atk.poke_type, dsnap.poke_type),
                        ability_name=None, dfn_prev_hp=prev_hp)
                self._toast(f"⚔ {ev.get('attacker','?')} hits {ev.get('defender','?')} for {dmg} HP!",
                            FIRE_HI if atk and atk.team=="fire" else WATER_HI)

            elif etype == "captured":
                self._toast(f"💀 {ev.get('piece','?')} fainted!", HP_RED, 2.5)
                self._burst(cx, cy, 40, HP_RED)

            elif etype in ("ability_hit", "aoe_hit"):
                dmg = ev.get("damage", 0)
                self._label(cx, cy - 32, f"✦ -{dmg}", ABILITY_C, size=32)
                self._burst(cx, cy, 35, ABILITY_C)
                ab_name = ev.get("ability", atk.ability.name if atk else "Ability")
                if atk and dsnap:
                    from src.engine.pokemon import get_type_multiplier
                    self.card = BattleCard(atk=atk, dfn=dsnap, dmg=dmg,
                        eff=get_type_multiplier(atk.poke_type, dsnap.poke_type),
                        ability_name=ab_name, dfn_prev_hp=prev_hp)
                self.flash = Flash(color=ABILITY_C[:3])
                self._toast(f"✦ {ab_name}! Hit for {dmg} damage!", ABILITY_C)

            elif etype == "status":
                st   = ev.get("status","")
                targ = ev.get("target","?")
                sc   = BURN_C if st == "burned" else FREEZE_C
                self._label(cx, cy - 22, st.upper() + "!", sc, size=22)
                self._toast(f"{'🔥' if st=='burned' else '❄'} {targ} is {st}!", sc)

            elif etype == "heal":
                amt = ev.get("amount", 0)
                self._label(cx, cy - 22, f"+{amt} HP", HP_GRN, size=22)
                self._toast(f"💚 {ev.get('piece','?')} healed {amt} HP!", HP_GRN)

            elif etype == "pushback":
                self._toast(f"💨 {ev.get('target','?')} was pushed back!", (220,200,100))

            elif etype == "shield":
                self._label(cx, cy - 22, "SHIELD!", WATER_HI, size=22)
                self._toast(f"🛡 {ev.get('piece','?')} raised its shield!", WATER_HI)

            elif etype == "terrain":
                self._toast("Muddy terrain created!", (140, 110, 68))

    # ══════════════════════════════════════════════════════════════════
    #  ANIMATION HELPERS
    # ══════════════════════════════════════════════════════════════════

    def _tcenter(self, r, c):
        """Screen centre of tile (r,c) — matches screen_to_grid inverse."""
        tx, ty = iso(r, c)
        return tx, ty + TH // 2

    def _label(self, x, y, text, col, size=28):
        self.labels.append(FloatLabel(x=x, y=y, text=text, color=col, size=size))

    def _burst(self, cx, cy, n, col):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            s = random.uniform(45, 180)
            self.parts.append(Particle(
                x=cx, y=cy, vx=math.cos(a)*s, vy=math.sin(a)*s - 90,
                color=col, r=random.uniform(2, 5),
                life=random.uniform(0.4, 0.9)))

    def _toast(self, text, col, life=2.0):
        self.toasts.append(Toast(text=text, color=col, life=life))
        self.toasts = self.toasts[-5:]

    # ══════════════════════════════════════════════════════════════════
    #  DRAW — top level
    # ══════════════════════════════════════════════════════════════════

    def _draw(self):
        self.screen.fill(BG)
        self._draw_bg()
        self._draw_tiles()
        self._draw_highlights()
        self._draw_pieces()
        self._draw_particles()
        self._draw_labels()
        self._draw_panel()
        self._draw_toasts()
        self._draw_ability_guide()
        if self.flash: self._draw_flash()
        if self.card:  self._draw_card()
        if self.game_over: self._draw_gameover()

    # ── Background subtle dot grid ─────────────────────────────────────
    def _draw_bg(self):
        for gx in range(0, SW, 30):
            for gy in range(0, SH, 30):
                pygame.draw.circle(self.screen, (20,16,42), (gx, gy), 1)

    # ── Isometric board tiles ──────────────────────────────────────────
    def _draw_tiles(self):
        # Draw back-to-front (painter's algorithm): high row + high col first
        for r in range(7, -1, -1):
            for c in range(8):
                tx, ty = iso(r, c)
                light   = (r + c) % 2 == 0
                top_col = TILE_LIGHT if light else TILE_DARK

                # Hover brightening
                if self.hover == (r, c):
                    top_col = tuple(min(255, v + 30) for v in top_col)

                # Diamond top face
                pts = [
                    (tx,         ty),
                    (tx + TW//2, ty + TH//2),
                    (tx,         ty + TH),
                    (tx - TW//2, ty + TH//2),
                ]
                pygame.draw.polygon(self.screen, top_col, pts)
                pygame.draw.polygon(self.screen, (0,0,0), pts, 1)

                # Left 3-D face (darker)
                lf = tuple(int(v * 0.50) for v in top_col)
                pygame.draw.polygon(self.screen, lf, [
                    (tx - TW//2, ty + TH//2),
                    (tx,         ty + TH),
                    (tx,         ty + TH + TD),
                    (tx - TW//2, ty + TH//2 + TD),
                ])

                # Right 3-D face (medium)
                rf = tuple(int(v * 0.68) for v in top_col)
                pygame.draw.polygon(self.screen, rf, [
                    (tx,         ty + TH),
                    (tx + TW//2, ty + TH//2),
                    (tx + TW//2, ty + TH//2 + TD),
                    (tx,         ty + TH + TD),
                ])

                # Mud terrain overlay
                if (r, c) in self.board.terrain:
                    mud = pygame.Surface((TW, TH), pygame.SRCALPHA)
                    pygame.draw.polygon(mud, MUD_C,
                        [(TW//2,0),(TW,TH//2),(TW//2,TH),(0,TH//2)])
                    self.screen.blit(mud, (tx - TW//2, ty))

        # Board edge labels (column letters along bottom row, row numbers along right col)
        for c in range(8):
            tx, ty = iso(7, c)
            lbl = self.f_micro.render(chr(ord('a') + c), True, (120, 108, 80))
            self.screen.blit(lbl, (tx - 4, ty + TH + TD + 3))
        for r in range(8):
            tx, ty = iso(r, 7)
            lbl = self.f_micro.render(str(8 - r), True, (120, 108, 80))
            self.screen.blit(lbl, (tx + TW//2 + 4, ty + TH//2 - 7))

    # ── Tile highlights ────────────────────────────────────────────────
    def _draw_highlights(self):
        if not self.sel: return

        p = pulse(self.t, 3.0, 0.35, 1.0)

        # Selected tile: pulsing gold ring + fill
        tx, ty = iso(*self.sel)
        pts = [(tx,TW//2),(tx+TW//2,TH//2),(tx,TH),(tx-TW//2,TH//2)]
        # Recompute properly
        pts2 = [
            (tx,         ty),
            (tx + TW//2, ty + TH//2),
            (tx,         ty + TH),
            (tx - TW//2, ty + TH//2),
        ]
        hl = pygame.Surface((TW + 2, TH + 2), pygame.SRCALPHA)
        pygame.draw.polygon(hl, (255, 228, 50, int(120 * p)),
            [(TW//2, 0),(TW, TH//2),(TW//2, TH),(0, TH//2)])
        self.screen.blit(hl, (tx - TW//2, ty))
        pygame.draw.polygon(self.screen, (255, 228, 50), pts2, 2)

        # Legal target tiles
        for act in self.legal:
            tr, tc = act.to_pos
            tx2, ty2 = iso(tr, tc)
            pts3 = [
                (tx2,          ty2),
                (tx2 + TW//2,  ty2 + TH//2),
                (tx2,          ty2 + TH),
                (tx2 - TW//2,  ty2 + TH//2),
            ]
            if act.action_type == ActionType.ABILITY:
                fc, rc = (188,80,255,105), (188,80,255)
            elif act.action_type == ActionType.ATTACK:
                fc, rc = (255,55,55,120), (255,55,55)
            else:
                fc, rc = (52,220,108,95), (52,220,108)

            hl2 = pygame.Surface((TW, TH), pygame.SRCALPHA)
            pygame.draw.polygon(hl2, fc,
                [(TW//2,0),(TW,TH//2),(TW//2,TH),(0,TH//2)])
            self.screen.blit(hl2, (tx2 - TW//2, ty2))
            pygame.draw.polygon(self.screen, rc, pts3, 2)

    # ── Pokemon sprites ────────────────────────────────────────────────
    def _draw_pieces(self):
        for r in range(7, -1, -1):
            for c in range(8):
                piece = self.board.get((r, c))
                if not piece: continue

                tx, ty = iso(r, c)
                # Diamond centre: horizontal = tx, vertical = ty + TH//2
                cx = tx
                cy = ty + TH // 2

                # Gentle bob offset
                bob = math.sin(self.t * 1.8 + (r * 8 + c) * 0.65) * 2.8

                # Team glow under sprite
                gc = (255, 115, 18) if piece.team == "fire" else (28, 138, 255)
                glow(self.screen, cx, cy + 6, 18, gc, layers=2)

                # Sprite — positioned so its feet sit on tile centre
                spr = self.spr.get(piece.sprite_key, piece.team)

                # Status tint overlay
                if piece.status == "burned":
                    spr = spr.copy()
                    ov = pygame.Surface((SP, SP), pygame.SRCALPHA)
                    ov.fill((255, 55, 0, int(70 * pulse(self.t, 4))))
                    spr.blit(ov, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
                elif piece.status == "frozen":
                    spr = spr.copy()
                    ov = pygame.Surface((SP, SP), pygame.SRCALPHA)
                    ov.fill((78, 185, 255, int(80 * pulse(self.t, 2))))
                    spr.blit(ov, (0,0), special_flags=pygame.BLEND_RGBA_ADD)

                bx = cx - SP // 2
                by = cy - SP + int(bob)      # feet at cy
                self.screen.blit(spr, (bx, by))

                # HP bar just below sprite feet
                bw = SP + 4
                hpbar(self.screen, cx - bw//2, by + SP + 2, bw, 5, piece.hp_ratio())

                # HP number (micro, right of bar)
                hp_s = self.f_micro.render(str(piece.current_hp), True,
                                           FIRE_HI if piece.team=="fire" else WATER_HI)
                self.screen.blit(hp_s, (cx + bw//2 + 2, by + SP))

                # Cooldown dots (above sprite)
                cd = piece.ability_cooldown
                if cd > 0:
                    for i in range(cd):
                        dx = cx - (cd - 1) * 5 + i * 10
                        pygame.draw.circle(self.screen, (255, 195, 45), (dx, by - 8), 3)

                # Status badge dot
                if piece.status:
                    sc = BURN_C if piece.status=="burned" else FREEZE_C
                    pygame.draw.circle(self.screen, sc, (bx + SP - 3, by + 3), 5)
                    pygame.draw.circle(self.screen, WHITE, (bx + SP - 3, by + 3), 5, 1)

    # ── Particles ──────────────────────────────────────────────────────
    def _draw_particles(self):
        for p in self.parts:
            a  = int(255 * (1 - p.age / p.life))
            r2 = max(1, int(p.r * (1 - p.age / p.life)))
            s  = pygame.Surface((r2*2, r2*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p.color[:3], a), (r2, r2), r2)
            self.screen.blit(s, (int(p.x) - r2, int(p.y) - r2))

    # ── Floating damage/status labels ──────────────────────────────────
    def _draw_labels(self):
        for lb in self.labels:
            a = int(255 * (1 - lb.age / lb.life))
            try:    f = pygame.font.SysFont("Impact", lb.size)
            except: f = self.f_dmg
            surf = f.render(lb.text, True, lb.color)
            surf.set_alpha(a)
            self.screen.blit(surf, (int(lb.x) - surf.get_width()//2, int(lb.y)))

    # ── Screen flash ───────────────────────────────────────────────────
    def _draw_flash(self):
        a  = int(75 * (1 - self.flash.age / self.flash.life))
        ov = pygame.Surface((SW, SH), pygame.SRCALPHA)
        ov.fill((*self.flash.color, a))
        self.screen.blit(ov, (0, 0))

    # ══════════════════════════════════════════════════════════════════
    #  LEFT PANEL
    # ══════════════════════════════════════════════════════════════════

    def _draw_panel(self):
        # Panel background + right border
        pygame.draw.rect(self.screen, PNL_BG, (0, 0, PNL_W, SH))
        pygame.draw.rect(self.screen, PNL_SEP, (PNL_W - 2, 0, 2, SH))
        # Subtle horizontal lines for depth
        for y in range(0, SH, 50):
            pygame.draw.line(self.screen, (22, 18, 48), (0, y), (PNL_W - 2, y))

        px = PNL_RPAD
        py = 14
        pw = PNL_W - px * 2   # usable width

        # ── Title ───────────────────────────────────────────────────
        t = self.f_title.render("POKÉMON CHESS", True, WHITE)
        self.screen.blit(t, (px, py)); py += 30
        sub = self.f_micro.render("F I R E   v s   W A T E R", True, (95, 88, 130))
        self.screen.blit(sub, (px, py)); py += 18
        pygame.draw.line(self.screen, PNL_SEP, (px, py), (PNL_W - px, py)); py += 10

        # ── Turn badge ──────────────────────────────────────────────
        is_fire  = self.board.turn == "fire"
        tcol     = FIRE_HI  if is_fire else WATER_HI
        tbg      = (50,22, 8) if is_fire else (8, 22, 52)
        pv       = pulse(self.t, 1.5, 0.6, 1.0)
        badge    = pygame.Rect(px, py, pw, 42)
        rrect(self.screen, tbg, badge, rad=9, bw=2, bc=tuple(int(v*pv) for v in tcol))
        tl = self.f_header.render(
            ("🔥 FIRE" if is_fire else "💧 WATER") + "  TO MOVE", True,
            tuple(int(v*pv) for v in tcol))
        self.screen.blit(tl, tl.get_rect(center=badge.center))
        py += 48
        tn = self.f_micro.render(f"Turn {self.board.turn_number}", True, MUTED)
        self.screen.blit(tn, (px, py)); py += 18
        pygame.draw.line(self.screen, PNL_SEP, (px, py), (PNL_W-px, py)); py += 10

        # ── Selected piece card ─────────────────────────────────────
        if self.sel:
            piece = self.board.get(self.sel)
            if piece:
                py = self._piece_card(piece, px, py, pw)
        else:
            idle = self.f_small.render("Click a piece to select it", True, MUTED)
            self.screen.blit(idle, (px, py)); py += 18
        pygame.draw.line(self.screen, PNL_SEP, (px,py),(PNL_W-px,py)); py += 10

        # ── Action mode buttons ─────────────────────────────────────
        py = self._action_buttons(px, py, pw)
        pygame.draw.line(self.screen, PNL_SEP, (px,py),(PNL_W-px,py)); py += 10

        # ── Team overview ───────────────────────────────────────────
        py = self._team_overview(px, py, pw)
        pygame.draw.line(self.screen, PNL_SEP, (px,py),(PNL_W-px,py)); py += 10

        # ── Controls + legend ───────────────────────────────────────
        self._controls(px, py, pw)

    # ── Piece info card ────────────────────────────────────────────────
    def _piece_card(self, piece, px, py, pw):
        card_h = 210
        bg = (44, 18, 8) if piece.team=="fire" else (8, 18, 46)
        brd = FIRE_HI if piece.team=="fire" else WATER_HI
        rrect(self.screen, bg, pygame.Rect(px, py, pw, card_h), rad=10, bw=2, bc=brd)

        ix, iy = px + 8, py + 8
        # Mini sprite
        mini = pygame.transform.smoothscale(self.spr.get(piece.sprite_key, piece.team), (54,54))
        self.screen.blit(mini, (ix, iy))

        # Name + role
        ns = self.f_header.render(piece.name, True, brd)
        self.screen.blit(ns, (ix + 60, iy))
        rs = self.f_micro.render(
            f"{piece.role.value.upper()}  ·  {piece.poke_type.value.upper()}", True, MUTED)
        self.screen.blit(rs, (ix + 60, iy + 22))

        iy2 = iy + 62
        # HP bar
        hp_lbl = self.f_small.render(f"HP  {piece.current_hp} / {piece.max_hp}", True, OFF_WHITE)
        self.screen.blit(hp_lbl, (ix, iy2)); iy2 += 14
        hpbar(self.screen, ix, iy2, pw - 20, 7, piece.hp_ratio()); iy2 += 12

        # Stats row
        atk_s = self.f_small.render(f"ATK  {piece.attack}", True, (255,155,72))
        def_s = self.f_small.render(f"DEF  {piece.defense}", True, (72,200,255))
        self.screen.blit(atk_s, (ix, iy2))
        self.screen.blit(def_s, (ix + 85, iy2)); iy2 += 16

        # Ability row
        rdy = piece.ability_cooldown == 0
        ac  = (52, 218, 78) if rdy else (200, 115, 38)
        cd_str = "READY ✓" if rdy else f"cooldown: {piece.ability_cooldown} turns"
        ab_s = self.f_small.render(f"⚡ {piece.ability.name}", True, ac)
        self.screen.blit(ab_s, (ix, iy2)); iy2 += 14
        cd_s = self.f_micro.render(cd_str, True, ac)
        self.screen.blit(cd_s, (ix, iy2)); iy2 += 13

        # Ability description
        for line in wrap(self.f_micro, piece.ability.description, pw - 20):
            ls = self.f_micro.render(line, True, (148, 142, 182))
            self.screen.blit(ls, (ix, iy2)); iy2 += 13

        # Status
        if piece.status:
            sc   = BURN_C if piece.status == "burned" else FREEZE_C
            icon = "🔥" if piece.status == "burned" else "❄"
            st_s = self.f_small.render(
                f"{icon}  {piece.status.upper()}  ({piece.status_turns} turns)", True, sc)
            self.screen.blit(st_s, (ix, iy2))

        return py + card_h + 8

    # ── Move / Ability buttons ─────────────────────────────────────────
    def _action_buttons(self, px, py, pw):
        # Two side-by-side buttons: MOVE and ABILITY
        btn_w = (pw - 6) // 2

        # MOVE button
        m_active = self.amode == "move"
        m_col    = (52, 205, 100)
        m_bg     = (8, 40, 16) if m_active else (15, 25, 18)
        m_brd    = m_col if m_active else (35, 60, 40)
        move_btn = pygame.Rect(px, py, btn_w, 38)
        rrect(self.screen, m_bg, move_btn, rad=8, bw=2, bc=m_brd)
        ms = self.f_body.render("⚔  MOVE", True, m_col if m_active else (55, 110, 68))
        self.screen.blit(ms, ms.get_rect(center=move_btn.center))
        self._btn_move = move_btn

        # ABILITY button
        ab_active = self.amode == "ability"
        a_col     = ABILITY_C
        a_bg      = (28, 10, 50) if ab_active else (20, 15, 30)
        a_brd     = a_col if ab_active else (55, 30, 80)
        ab_btn    = pygame.Rect(px + btn_w + 6, py, btn_w, 38)
        rrect(self.screen, a_bg, ab_btn, rad=8, bw=2, bc=a_brd)
        asp = self.f_body.render("✦  ABILITY", True, a_col if ab_active else (100, 55, 140))
        self.screen.blit(asp, asp.get_rect(center=ab_btn.center))
        self._btn_ability = ab_btn
        py += 44

        # Context hint below buttons
        if self.sel:
            piece = self.board.get(self.sel)
            if piece:
                if m_active:
                    hint = "Green = move  ·  Red = attack"
                    hcol = (85, 165, 100)
                else:
                    if piece.ability_cooldown > 0:
                        hint = f"Ability on cooldown ({piece.ability_cooldown}t)"
                        hcol = HP_RED
                    elif not self.legal:
                        hint = "No valid ability targets"
                        hcol = HP_RED
                    else:
                        hint = f"Purple tiles = {piece.ability.name} targets"
                        hcol = ABILITY_C
                hs = self.f_micro.render(hint, True, hcol)
                self.screen.blit(hs, (px, py)); py += 14
                key_hint = self.f_micro.render("  [M] Move mode   [A] Ability mode", True, (75,70,105))
                self.screen.blit(key_hint, (px, py)); py += 14
        else:
            tip = self.f_micro.render("Select a piece first", True, MUTED)
            self.screen.blit(tip, (px, py)); py += 14
            key_hint = self.f_micro.render("  [M] Move   [A] Ability   [ESC] Deselect", True, (65,60,95))
            self.screen.blit(key_hint, (px, py)); py += 14

        return py

    # ── Team overview bars ─────────────────────────────────────────────
    def _team_overview(self, px, py, pw):
        lbl = self.f_micro.render("T E A M   O V E R V I E W", True, (78, 72, 112))
        self.screen.blit(lbl, (px, py)); py += 14

        for team, col in [("fire", FIRE_HI), ("water", WATER_HI)]:
            ps     = self.board.pieces(team)
            cnt    = len(ps)
            total  = sum(p.current_hp for _, p in ps)
            maxhp  = sum(p.max_hp     for _, p in ps) if ps else 1

            icon = "🔥" if team == "fire" else "💧"
            ns = self.f_small.render(f"{icon}  {team.title()}  ·  {cnt} pieces  ·  {total} HP",
                                     True, col)
            self.screen.blit(ns, (px, py)); py += 13
            hpbar(self.screen, px, py, pw, 6, cnt / 16); py += 8
            hpbar(self.screen, px, py, pw, 6, total / max(1, maxhp)); py += 10

        return py

    # ── Controls + legend ──────────────────────────────────────────────
    def _controls(self, px, py, pw):
        # Legend
        for col, lbl in [(( 52,220,108),"Move"),((255,55,55),"Attack"),((188,80,255),"Ability")]:
            pygame.draw.rect(self.screen, col, (px, py+3, 13, 10), border_radius=3)
            ls = self.f_micro.render(lbl, True, (168, 162, 200))
            self.screen.blit(ls, (px + 18, py)); py += 15

        py += 4
        ctrls = [("Click piece","select"),("Click tile","move/attack/ability"),
                 ("[A]","ability mode"),("[M]","move mode"),("[ESC]","deselect"),("[R]","restart")]
        for k, d in ctrls:
            ks = self.f_micro.render(k, True, (185, 178, 92))
            ds = self.f_micro.render(d, True, (125, 120, 158))
            self.screen.blit(ks, (px, py)); self.screen.blit(ds, (px + 80, py)); py += 13

    # ══════════════════════════════════════════════════════════════════
    #  ABILITY USAGE GUIDE OVERLAY (fades in when ability mode active)
    # ══════════════════════════════════════════════════════════════════

    def _draw_ability_guide(self):
        alpha = self.ability_hint_alpha
        if alpha < 0.02 or not self.sel: return
        piece = self.board.get(self.sel)
        if not piece: return

        # Draw a small banner just above the board
        banner_y = AY - 48
        banner_x = AX - 220
        banner_w = 440; banner_h = 36

        bg = pygame.Surface((banner_w, banner_h), pygame.SRCALPHA)
        bg.fill((28, 10, 50, int(210 * alpha)))
        pygame.draw.rect(bg, (*ABILITY_C, int(200 * alpha)), (0,0,banner_w,banner_h), 2, border_radius=10)

        if piece.ability_cooldown > 0:
            txt = f"{piece.name}'s {piece.ability.name} is on cooldown  ({piece.ability_cooldown} turns left)"
            col = (*HP_RED, int(255 * alpha))
        elif not self.legal:
            txt = f"No valid targets for {piece.ability.name} right now"
            col = (*HP_YLW, int(255 * alpha))
        else:
            txt = f"✦ {piece.ability.name}  —  click a purple tile to activate!"
            col = (*ABILITY_C, int(255 * alpha))

        self.screen.blit(bg, (banner_x, banner_y))
        ts = self.f_body.render(txt, True, col[:3])
        ts.set_alpha(int(255 * alpha))
        self.screen.blit(ts, ts.get_rect(center=(banner_x + banner_w//2, banner_y + banner_h//2)))

    # ══════════════════════════════════════════════════════════════════
    #  TOAST NOTIFICATIONS
    # ══════════════════════════════════════════════════════════════════

    def _draw_toasts(self):
        board_cx = AX   # horizontally centred on board anchor
        by = SH - 16
        for i, toast in enumerate(reversed(self.toasts)):
            ratio = min(1.0, (toast.life - toast.age) / 0.35)
            a = int(218 * ratio)
            ts = self.f_toast.render(toast.text, True, toast.color)
            tw, th = ts.get_size()
            bg = pygame.Surface((tw + 24, th + 10), pygame.SRCALPHA)
            bg.fill((10, 8, 28, min(195, a)))
            pygame.draw.rect(bg, (*toast.color[:3], min(165, a)),
                             (0,0,tw+24,th+10), 2, border_radius=8)
            ts.set_alpha(a)
            bx = board_cx - (tw + 24) // 2
            self.screen.blit(bg, (bx, by - i*30 - th - 10))
            self.screen.blit(ts, (bx + 12, by - i*30 - th - 5))

    # ══════════════════════════════════════════════════════════════════
    #  BATTLE CARD POPUP
    # ══════════════════════════════════════════════════════════════════

    def _draw_card(self):
        cp = self.card
        PW, PH = 600, 320
        bx = (SW - PW) // 2
        by = (SH - PH) // 2

        # Slide-down entrance
        slide = min(1.0, cp.age / 0.2)
        by_a  = int(by + 44 * (1 - slide))

        # Dim overlay
        dim = pygame.Surface((SW, SH), pygame.SRCALPHA)
        dim.fill((0, 0, 0, int(158 * slide)))
        self.screen.blit(dim, (0, 0))

        # Card body
        pygame.draw.rect(self.screen, (15, 11, 36), (bx, by_a, PW, PH), border_radius=18)
        pygame.draw.rect(self.screen, (52, 42, 95), (bx, by_a, PW, PH), 2, border_radius=18)

        atk = cp.atk; dfn = cp.dfn
        ac  = FIRE_HI if atk.team=="fire" else WATER_HI
        dc  = FIRE_HI if dfn.team=="fire" else WATER_HI

        # Header
        hdr = f"✦  {cp.ability_name}!" if cp.ability_name else "⚔   B A T T L E !"
        hcol = ABILITY_C if cp.ability_name else WHITE
        hs = self.f_header.render(hdr, True, hcol)
        self.screen.blit(hs, hs.get_rect(centerx=bx+PW//2, y=by_a+14))

        # Attacker (left)
        ax, ay = bx + 30, by_a + 52
        asp = pygame.transform.smoothscale(self.spr.get(atk.sprite_key, atk.team),(92,92))
        self.screen.blit(asp, (ax, ay))
        ns = self.f_header.render(atk.name, True, ac)
        self.screen.blit(ns, (ax, ay+96))
        rs = self.f_micro.render(atk.role.value.upper(), True, MUTED)
        self.screen.blit(rs, (ax, ay+115))
        hpbar(self.screen, ax, ay+132, 108, 7, atk.hp_ratio())
        hps = self.f_micro.render(f"HP  {atk.current_hp} / {atk.max_hp}", True, OFF_WHITE)
        self.screen.blit(hps, (ax, ay+143))

        # VS
        vs = self.f_big.render("VS", True, (58, 48, 98))
        self.screen.blit(vs, vs.get_rect(centerx=bx+PW//2, centery=by_a+130))

        # Defender (right)
        dx, dy = bx + PW - 122, by_a + 52
        dsp = pygame.transform.flip(
            pygame.transform.smoothscale(self.spr.get(dfn.sprite_key, dfn.team),(92,92)),True,False)
        self.screen.blit(dsp, (dx, dy))
        dn = self.f_header.render(dfn.name, True, dc)
        self.screen.blit(dn, (dx + 92 - dn.get_width(), dy+96))
        dr = self.f_micro.render(dfn.role.value.upper(), True, MUTED)
        self.screen.blit(dr, (dx + 92 - dr.get_width(), dy+115))

        # Animated HP depletion
        prev_r = cp.dfn_prev_hp / max(1, dfn.max_hp)
        curr_r = dfn.current_hp  / max(1, dfn.max_hp)
        shown  = prev_r + (curr_r - prev_r) * cp.hp_t
        hpbar(self.screen, dx, dy+132, 108, 7, shown)
        dhs = self.f_micro.render(f"HP  {dfn.current_hp} / {dfn.max_hp}", True, OFF_WHITE)
        self.screen.blit(dhs, (dx + 108 - dhs.get_width(), dy+143))

        # Big damage number
        dmg_s = self.f_dmg.render(f"-{cp.dmg}", True, HP_RED)
        self.screen.blit(dmg_s, dmg_s.get_rect(centerx=dx+54, y=dy+162))

        # Type effectiveness badge
        eff = cp.eff
        if eff >= 2.0:   et, ec, eb = "SUPER EFFECTIVE!",    (255,215,42), (55,34,0)
        elif eff <= 0.5: et, ec, eb = "NOT VERY EFFECTIVE",  (148,142,185),(20,18,36)
        else:            et, ec, eb = "NORMAL HIT",          OFF_WHITE,    (20,18,36)
        es = self.f_small.render(et, True, ec)
        ew = es.get_width() + 24
        er = pygame.Rect(bx + PW//2 - ew//2, by_a + 262, ew, 24)
        rrect(self.screen, eb, er, rad=8, bw=1, bc=ec)
        self.screen.blit(es, es.get_rect(center=er.center))

        # Dismiss hint
        dm = self.f_micro.render("Click anywhere to dismiss", True, (65, 60, 100))
        self.screen.blit(dm, dm.get_rect(centerx=bx+PW//2, y=by_a+296))

    # ══════════════════════════════════════════════════════════════════
    #  GAME OVER
    # ══════════════════════════════════════════════════════════════════

    def _draw_gameover(self):
        ov = pygame.Surface((SW, SH), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 172))
        self.screen.blit(ov, (0, 0))

        cx  = AX
        col = FIRE_HI if "FIRE" in self.winner else WATER_HI

        w1 = self.f_big.render(self.winner, True, col)
        self.screen.blit(w1, w1.get_rect(centerx=cx, y=SH//2 - 88))

        w2 = self.f_header.render("V I C T O R Y", True, WHITE)
        self.screen.blit(w2, w2.get_rect(centerx=cx, y=SH//2 + 10))

        w3 = self.f_body.render("Press  R  to play again", True, (165, 160, 205))
        self.screen.blit(w3, w3.get_rect(centerx=cx, y=SH//2 + 46))


# ══════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════

def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["human_vs_human","human_vs_ai","ai_vs_ai"],
                   default="human_vs_human")
    p.add_argument("--ai-team", choices=["fire","water"], default="water")
    args = p.parse_args()
    Game(mode=args.mode, ai_team=args.ai_team).run()

if __name__ == "__main__":
    main()