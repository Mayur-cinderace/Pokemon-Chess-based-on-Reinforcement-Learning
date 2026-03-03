"""
Pokemon Chess - Pokemon Definitions  (v2 — 18 Types)
=====================================================
All 18 canonical Pokémon types represented.
Each type fields a full 6-piece team (Pawn × 8, Bishop, Rook, Knight, Queen, King).
Abilities are thematic, balanced, and mechanically distinct.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple
from enum import Enum


# ═══════════════════════════════════════════════════════════════════
#  ENUMS
# ═══════════════════════════════════════════════════════════════════

class Type(Enum):
    FIRE     = "fire"
    WATER    = "water"
    GRASS    = "grass"
    ELECTRIC = "electric"
    ROCK     = "rock"
    NORMAL   = "normal"
    ICE      = "ice"
    FIGHTING = "fighting"
    POISON   = "poison"
    GROUND   = "ground"
    FLYING   = "flying"
    PSYCHIC  = "psychic"
    BUG      = "bug"
    GHOST    = "ghost"
    DRAGON   = "dragon"
    DARK     = "dark"
    STEEL    = "steel"
    FAIRY    = "fairy"


class ChessRole(Enum):
    PAWN   = "pawn"
    KNIGHT = "knight"
    BISHOP = "bishop"
    ROOK   = "rook"
    QUEEN  = "queen"
    KING   = "king"


# ═══════════════════════════════════════════════════════════════════
#  TYPE CHART  (attacker_type, defender_type) → multiplier
#  Sources: official Gen IX effectiveness table
#  0.0 = immune, 0.5 = not very effective, 1.0 = normal, 2.0 = super effective
# ═══════════════════════════════════════════════════════════════════

_T = Type   # shorthand

TYPE_CHART: dict[tuple, float] = {
    # ── FIRE ────────────────────────────────────────────────────────
    (_T.FIRE, _T.FIRE):     0.5,
    (_T.FIRE, _T.WATER):    0.5,
    (_T.FIRE, _T.GRASS):    2.0,
    (_T.FIRE, _T.ICE):      2.0,
    (_T.FIRE, _T.BUG):      2.0,
    (_T.FIRE, _T.STEEL):    2.0,
    (_T.FIRE, _T.ROCK):     0.5,
    (_T.FIRE, _T.DRAGON):   0.5,
    # ── WATER ───────────────────────────────────────────────────────
    (_T.WATER, _T.WATER):   0.5,
    (_T.WATER, _T.FIRE):    2.0,
    (_T.WATER, _T.GRASS):   0.5,
    (_T.WATER, _T.GROUND):  2.0,
    (_T.WATER, _T.ROCK):    2.0,
    (_T.WATER, _T.DRAGON):  0.5,
    # ── GRASS ───────────────────────────────────────────────────────
    (_T.GRASS, _T.GRASS):   0.5,
    (_T.GRASS, _T.FIRE):    0.5,
    (_T.GRASS, _T.WATER):   2.0,
    (_T.GRASS, _T.GROUND):  2.0,
    (_T.GRASS, _T.ROCK):    2.0,
    (_T.GRASS, _T.POISON):  0.5,
    (_T.GRASS, _T.BUG):     0.5,
    (_T.GRASS, _T.DRAGON):  0.5,
    (_T.GRASS, _T.FLYING):  0.5,
    (_T.GRASS, _T.STEEL):   0.5,
    # ── ELECTRIC ────────────────────────────────────────────────────
    (_T.ELECTRIC, _T.ELECTRIC): 0.5,
    (_T.ELECTRIC, _T.WATER):    2.0,
    (_T.ELECTRIC, _T.GRASS):    0.5,
    (_T.ELECTRIC, _T.GROUND):   0.0,
    (_T.ELECTRIC, _T.FLYING):   2.0,
    (_T.ELECTRIC, _T.DRAGON):   0.5,
    # ── ROCK ────────────────────────────────────────────────────────
    (_T.ROCK, _T.ROCK):     0.5,
    (_T.ROCK, _T.FIRE):     2.0,
    (_T.ROCK, _T.ICE):      2.0,
    (_T.ROCK, _T.FLYING):   2.0,
    (_T.ROCK, _T.BUG):      2.0,
    (_T.ROCK, _T.GROUND):   0.5,
    (_T.ROCK, _T.STEEL):    0.5,
    (_T.ROCK, _T.FIGHTING): 0.5,
    # ── NORMAL ──────────────────────────────────────────────────────
    (_T.NORMAL, _T.ROCK):   0.5,
    (_T.NORMAL, _T.GHOST):  0.0,
    (_T.NORMAL, _T.STEEL):  0.5,
    # ── ICE ─────────────────────────────────────────────────────────
    (_T.ICE, _T.ICE):       0.5,
    (_T.ICE, _T.FIRE):      0.5,
    (_T.ICE, _T.WATER):     0.5,
    (_T.ICE, _T.GRASS):     2.0,
    (_T.ICE, _T.GROUND):    2.0,
    (_T.ICE, _T.FLYING):    2.0,
    (_T.ICE, _T.DRAGON):    2.0,
    (_T.ICE, _T.STEEL):     0.5,
    # ── FIGHTING ────────────────────────────────────────────────────
    (_T.FIGHTING, _T.NORMAL):   2.0,
    (_T.FIGHTING, _T.ICE):      2.0,
    (_T.FIGHTING, _T.ROCK):     2.0,
    (_T.FIGHTING, _T.DARK):     2.0,
    (_T.FIGHTING, _T.STEEL):    2.0,
    (_T.FIGHTING, _T.POISON):   0.5,
    (_T.FIGHTING, _T.FLYING):   0.5,
    (_T.FIGHTING, _T.PSYCHIC):  0.5,
    (_T.FIGHTING, _T.BUG):      0.5,
    (_T.FIGHTING, _T.FAIRY):    0.5,
    (_T.FIGHTING, _T.GHOST):    0.0,
    # ── POISON ──────────────────────────────────────────────────────
    (_T.POISON, _T.GRASS):   2.0,
    (_T.POISON, _T.FAIRY):   2.0,
    (_T.POISON, _T.POISON):  0.5,
    (_T.POISON, _T.GROUND):  0.5,
    (_T.POISON, _T.ROCK):    0.5,
    (_T.POISON, _T.GHOST):   0.5,
    (_T.POISON, _T.STEEL):   0.0,
    # ── GROUND ──────────────────────────────────────────────────────
    (_T.GROUND, _T.FIRE):     2.0,
    (_T.GROUND, _T.ELECTRIC): 2.0,
    (_T.GROUND, _T.POISON):   2.0,
    (_T.GROUND, _T.ROCK):     2.0,
    (_T.GROUND, _T.STEEL):    2.0,
    (_T.GROUND, _T.GRASS):    0.5,
    (_T.GROUND, _T.BUG):      0.5,
    (_T.GROUND, _T.FLYING):   0.0,
    # ── FLYING ──────────────────────────────────────────────────────
    (_T.FLYING, _T.GRASS):    2.0,
    (_T.FLYING, _T.FIGHTING): 2.0,
    (_T.FLYING, _T.BUG):      2.0,
    (_T.FLYING, _T.ELECTRIC): 0.5,
    (_T.FLYING, _T.ROCK):     0.5,
    (_T.FLYING, _T.STEEL):    0.5,
    # ── PSYCHIC ─────────────────────────────────────────────────────
    (_T.PSYCHIC, _T.FIGHTING): 2.0,
    (_T.PSYCHIC, _T.POISON):   2.0,
    (_T.PSYCHIC, _T.PSYCHIC):  0.5,
    (_T.PSYCHIC, _T.STEEL):    0.5,
    (_T.PSYCHIC, _T.DARK):     0.0,
    # ── BUG ─────────────────────────────────────────────────────────
    (_T.BUG, _T.GRASS):    2.0,
    (_T.BUG, _T.PSYCHIC):  2.0,
    (_T.BUG, _T.DARK):     2.0,
    (_T.BUG, _T.FIRE):     0.5,
    (_T.BUG, _T.FIGHTING): 0.5,
    (_T.BUG, _T.FLYING):   0.5,
    (_T.BUG, _T.GHOST):    0.5,
    (_T.BUG, _T.STEEL):    0.5,
    (_T.BUG, _T.FAIRY):    0.5,
    # ── GHOST ───────────────────────────────────────────────────────
    (_T.GHOST, _T.GHOST):   2.0,
    (_T.GHOST, _T.PSYCHIC): 2.0,
    (_T.GHOST, _T.NORMAL):  0.0,
    (_T.GHOST, _T.DARK):    0.5,
    # ── DRAGON ──────────────────────────────────────────────────────
    (_T.DRAGON, _T.DRAGON): 2.0,
    (_T.DRAGON, _T.STEEL):  0.5,
    (_T.DRAGON, _T.FAIRY):  0.0,
    # ── DARK ────────────────────────────────────────────────────────
    (_T.DARK, _T.GHOST):    2.0,
    (_T.DARK, _T.PSYCHIC):  2.0,
    (_T.DARK, _T.FIGHTING): 0.5,
    (_T.DARK, _T.DARK):     0.5,
    (_T.DARK, _T.FAIRY):    0.5,
    # ── STEEL ───────────────────────────────────────────────────────
    (_T.STEEL, _T.ICE):     2.0,
    (_T.STEEL, _T.ROCK):    2.0,
    (_T.STEEL, _T.FAIRY):   2.0,
    (_T.STEEL, _T.FIRE):    0.5,
    (_T.STEEL, _T.WATER):   0.5,
    (_T.STEEL, _T.ELECTRIC):0.5,
    (_T.STEEL, _T.STEEL):   0.5,
    # ── FAIRY ───────────────────────────────────────────────────────
    (_T.FAIRY, _T.FIGHTING): 2.0,
    (_T.FAIRY, _T.DRAGON):   2.0,
    (_T.FAIRY, _T.DARK):     2.0,
    (_T.FAIRY, _T.FIRE):     0.5,
    (_T.FAIRY, _T.POISON):   0.5,
    (_T.FAIRY, _T.STEEL):    0.5,
}


def get_type_multiplier(attacker_type: Type, defender_type: Type) -> float:
    return TYPE_CHART.get((attacker_type, defender_type), 1.0)


# ═══════════════════════════════════════════════════════════════════
#  DATACLASSES
# ═══════════════════════════════════════════════════════════════════

@dataclass
class Ability:
    name: str
    description: str
    cooldown_max: int
    damage_bonus: int
    heal_amount: int
    aoe: bool
    pushback: bool
    shield: bool
    freeze: bool
    burn: bool


@dataclass
class PokemonPiece:
    name: str
    team: str
    role: ChessRole
    poke_type: Type
    max_hp: int
    attack: int
    defense: int
    ability: Ability

    current_hp: int = 0
    ability_cooldown: int = 0
    status: Optional[str] = None
    status_turns: int = 0
    has_moved: bool = False
    sprite_key: str = ""

    def __post_init__(self):
        if self.current_hp == 0:
            self.current_hp = self.max_hp

    @property
    def is_alive(self) -> bool:
        return self.current_hp > 0

    @property
    def can_use_ability(self) -> bool:
        return self.ability_cooldown == 0

    def take_damage(self, raw_damage: int, attacker_type: Type) -> int:
        multiplier = get_type_multiplier(attacker_type, self.poke_type)
        effective_damage = max(1, int(raw_damage * multiplier) - self.defense // 2)
        self.current_hp = max(0, self.current_hp - effective_damage)
        return effective_damage

    def heal(self, amount: int):
        self.current_hp = min(self.max_hp, self.current_hp + amount)

    def use_ability(self):
        self.ability_cooldown = self.ability.cooldown_max

    def tick_cooldown(self):
        if self.ability_cooldown > 0:
            self.ability_cooldown -= 1
        if self.status == "burned":
            burn_dmg = max(1, self.max_hp // 8)
            self.current_hp = max(0, self.current_hp - burn_dmg)
            self.status_turns -= 1
            if self.status_turns <= 0:
                self.status = None
        elif self.status == "frozen":
            self.status_turns -= 1
            if self.status_turns <= 0:
                self.status = None

    def hp_ratio(self) -> float:
        return self.current_hp / self.max_hp

    def clone(self) -> "PokemonPiece":
        import copy
        return copy.deepcopy(self)

    def __repr__(self):
        return f"{self.name}[{self.team}]({self.current_hp}/{self.max_hp}HP)"


# ═══════════════════════════════════════════════════════════════════
#  HELPER — quick factory builder
# ═══════════════════════════════════════════════════════════════════

def _ab(name, desc, cd, dmg=0, heal=0, aoe=False, push=False,
        shield=False, freeze=False, burn=False) -> Ability:
    return Ability(name=name, description=desc, cooldown_max=cd,
                   damage_bonus=dmg, heal_amount=heal, aoe=aoe,
                   pushback=push, shield=shield, freeze=freeze, burn=burn)


def _p(name, team, role, ptype, hp, atk, dfn, sk, ability) -> "PokemonPiece":
    return PokemonPiece(name=name, team=team, role=role, poke_type=ptype,
                        max_hp=hp, attack=atk, defense=dfn,
                        sprite_key=sk, ability=ability)


# ═══════════════════════════════════════════════════════════════════
#  TEAM FACTORIES
# ═══════════════════════════════════════════════════════════════════

# ─── FIRE ───────────────────────────────────────────────────────────

def make_fire_team() -> dict:
    def litten(team="fire"):
        return _p("Litten", team, ChessRole.PAWN, Type.FIRE, 45, 12, 4, "litten",
            _ab("Ember Dash", "Dash 1 extra square, dealing 8 fire damage on arrival.",
                3, dmg=8))
    def entei(team="fire"):
        return _p("Entei", team, ChessRole.KING, Type.FIRE, 115, 15, 8, "entei",
            _ab("Sacred Fire", "Burns all adjacent enemies (DoT 2 turns). Cooldown 4.",
                4, aoe=True, burn=True))
    def delphox(team="fire"):
        return _p("Delphox", team, ChessRole.QUEEN, Type.FIRE, 75, 22, 5, "delphox",
            _ab("Mystical Fire", "Ranged psychic fire bolt: +20 damage, reduces enemy attack.",
                3, dmg=20))
    def emboar(team="fire"):
        return _p("Emboar", team, ChessRole.ROOK, Type.FIRE, 110, 18, 10, "emboar",
            _ab("Heat Crash", "Charges forward, pushes enemy back 2 squares, deals 15 damage.",
                3, dmg=15, push=True))
    def rapidash(team="fire"):
        return _p("Rapidash", team, ChessRole.KNIGHT, Type.FIRE, 65, 16, 6, "rapidash",
            _ab("Flame Charge", "Extra L-shape move this turn. +10 dmg on hit.",
                2, dmg=10))
    def salazzle(team="fire"):
        return _p("Salazzle", team, ChessRole.BISHOP, Type.FIRE, 60, 19, 4, "salazzle",
            _ab("Corrosive Gas", "Burns diagonal target for 3 turns and halves their defense.",
                3, dmg=5, burn=True))
    return {ChessRole.PAWN: litten, ChessRole.KING: entei, ChessRole.QUEEN: delphox,
            ChessRole.ROOK: emboar, ChessRole.KNIGHT: rapidash, ChessRole.BISHOP: salazzle}


# ─── WATER ──────────────────────────────────────────────────────────

def make_water_team() -> dict:
    def squirtle(team="water"):
        return _p("Squirtle", team, ChessRole.PAWN, Type.WATER, 44, 11, 6, "squirtle",
            _ab("Withdraw Shell", "Boosts own defense +5 for 2 turns. Cannot be pushed back.",
                3, shield=True))
    def kyogre(team="water"):
        return _p("Kyogre", team, ChessRole.KING, Type.WATER, 125, 14, 9, "kyogre",
            _ab("Origin Pulse", "Massive AOE water blast hits all enemies in same row/col.",
                5, dmg=18, aoe=True))
    def primarina(team="water"):
        return _p("Primarina", team, ChessRole.QUEEN, Type.WATER, 80, 20, 6, "primarina",
            _ab("Sparkling Aria", "Heals self 20 HP and cleanses status, deals 10 water dmg to target.",
                3, dmg=10, heal=20))
    def swampert(team="water"):
        return _p("Swampert", team, ChessRole.ROOK, Type.WATER, 100, 16, 12, "swampert",
            _ab("Muddy Water", "Creates muddy terrain: enemy entering tile loses 5 HP and accuracy.",
                3, dmg=8))
    def basculegion(team="water"):
        return _p("Basculegion", team, ChessRole.KNIGHT, Type.WATER, 70, 17, 5, "basculegion",
            _ab("Wave Crash", "Freezes target for 1 turn (skips next action). Deals 12 water damage.",
                3, dmg=12, freeze=True))
    def greninja(team="water"):
        return _p("Greninja", team, ChessRole.BISHOP, Type.WATER, 55, 21, 3, "greninja",
            _ab("Water Shuriken", "Hits target twice (2× attack). Ignores defense.",
                2))
    return {ChessRole.PAWN: squirtle, ChessRole.KING: kyogre, ChessRole.QUEEN: primarina,
            ChessRole.ROOK: swampert, ChessRole.KNIGHT: basculegion, ChessRole.BISHOP: greninja}


# ─── GRASS ──────────────────────────────────────────────────────────

def make_grass_team() -> dict:
    def treecko(team="grass"):
        return _p("Treecko", team, ChessRole.PAWN, Type.GRASS, 40, 12, 4, "treecko",
            _ab("Bullet Seed", "Fires 2 seeds at target: +6 damage each hit.",
                3, dmg=12))
    def decidueye(team="grass"):
        return _p("Decidueye", team, ChessRole.BISHOP, Type.GRASS, 65, 19, 5, "decidueye",
            _ab("Spirit Shackle", "Pins target: prevents them from moving next turn. +8 dmg.",
                3, dmg=8, freeze=True))
    def rillaboom(team="grass"):
        return _p("Rillaboom", team, ChessRole.ROOK, Type.GRASS, 105, 17, 9, "rillaboom",
            _ab("Drum Beating", "Drums shockwave hits all enemies in row/col, slowing movement.",
                4, dmg=12, aoe=True))
    def gogoat(team="grass"):
        return _p("Gogoat", team, ChessRole.KNIGHT, Type.GRASS, 70, 14, 7, "gogoat",
            _ab("Horn Leech", "Drains 18 HP from target to heal self.",
                3, dmg=10, heal=18))
    def serperior(team="grass"):
        return _p("Serperior", team, ChessRole.QUEEN, Type.GRASS, 75, 21, 6, "serperior",
            _ab("Leaf Storm", "Devastating AoE grass blast, -22 damage to all adjacent foes.",
                4, dmg=22, aoe=True))
    def celebi(team="grass"):
        return _p("Celebi", team, ChessRole.KING, Type.GRASS, 100, 13, 10, "celebi",
            _ab("Healing Wish", "Restores 30 HP to self and cleanses all status ailments.",
                4, heal=30))
    return {ChessRole.PAWN: treecko, ChessRole.BISHOP: decidueye, ChessRole.ROOK: rillaboom,
            ChessRole.KNIGHT: gogoat, ChessRole.QUEEN: serperior, ChessRole.KING: celebi}


# ─── ELECTRIC ───────────────────────────────────────────────────────

def make_electric_team() -> dict:
    def pikachu(team="electric"):
        return _p("Pikachu", team, ChessRole.PAWN, Type.ELECTRIC, 35, 14, 3, "pikachu",
            _ab("Thunder Shock", "Zaps adjacent enemy, chance to paralyze (freeze 1 turn).",
                3, dmg=10, freeze=True))
    def luxray(team="electric"):
        return _p("Luxray", team, ChessRole.BISHOP, Type.ELECTRIC, 62, 20, 6, "luxray",
            _ab("Wild Charge", "Recoil tackle: +18 dmg but self takes 5 damage.",
                2, dmg=18))
    def bellibolt(team="electric"):
        return _p("Bellibolt", team, ChessRole.ROOK, Type.ELECTRIC, 109, 12, 11, "bellibolt",
            _ab("Discharge", "Electric burst hits all adjacent tiles. Paralyzes one target.",
                3, dmg=14, aoe=True, freeze=True))
    def oricorio_pompom(team="electric"):
        return _p("Oricorio PomPom", team, ChessRole.KNIGHT, Type.ELECTRIC, 60, 16, 5, "oricorio_pompom",
            _ab("Revelation Dance", "Dances to boost own attack +4 and speed for 2 turns.",
                3, dmg=8))
    def lanturn(team="electric"):
        return _p("Lanturn", team, ChessRole.QUEEN, Type.ELECTRIC, 125, 15, 7, "lanturn",
            _ab("Volt Absorb", "Heals 20 HP when hit by electric type; counter-zaps for 15 dmg.",
                3, dmg=15, heal=20))
    def zekrom(team="electric"):
        return _p("Zekrom", team, ChessRole.KING, Type.ELECTRIC, 130, 18, 12, "zekrom",
            _ab("Bolt Strike", "Devastating lightning strike: +25 dmg, paralyzes all adjacent foes.",
                5, dmg=25, aoe=True, freeze=True))
    return {ChessRole.PAWN: pikachu, ChessRole.BISHOP: luxray, ChessRole.ROOK: bellibolt,
            ChessRole.KNIGHT: oricorio_pompom, ChessRole.QUEEN: lanturn, ChessRole.KING: zekrom}


# ─── ROCK ────────────────────────────────────────────────────────────

def make_rock_team() -> dict:
    def nosepass(team="rock"):
        return _p("Nosepass", team, ChessRole.PAWN, Type.ROCK, 48, 9, 10, "nosepass",
            _ab("Rock Throw", "Lobs a rock at target, +8 damage, small chance to stun.",
                3, dmg=8))
    def aerodactyl(team="rock"):
        return _p("Aerodactyl", team, ChessRole.BISHOP, Type.ROCK, 58, 20, 6, "aerodactyl",
            _ab("Sky Drop", "Grabs enemy and drops from height: +16 dmg, pushes back 2 tiles.",
                3, dmg=16, push=True))
    def rhyperior(team="rock"):
        return _p("Rhyperior", team, ChessRole.ROOK, Type.ROCK, 115, 16, 14, "rhyperior",
            _ab("Rock Wrecker", "Fires a massive boulder: +20 dmg in a line, can't move next turn after use.",
                4, dmg=20))
    def hisuian_arcanine(team="rock"):
        return _p("Hisuian Arcanine", team, ChessRole.KNIGHT, Type.ROCK, 72, 17, 8, "hisuian_arcanine",
            _ab("Raging Fury", "Charges target square, burns path with magma, +14 dmg.",
                3, dmg=14, burn=True))
    def cradily(team="rock"):
        return _p("Cradily", team, ChessRole.QUEEN, Type.ROCK, 78, 14, 9, "cradily",
            _ab("Ingrain", "Roots self: heals 10 HP per turn for 3 turns, raises defense +6.",
                4, heal=10, shield=True))
    def terrakion(team="rock"):
        return _p("Terrakion", team, ChessRole.KING, Type.ROCK, 120, 19, 13, "terrakion",
            _ab("Sacred Sword", "Ignores enemy defense entirely; hits all adjacent for 18 dmg.",
                4, dmg=18, aoe=True))
    return {ChessRole.PAWN: nosepass, ChessRole.BISHOP: aerodactyl, ChessRole.ROOK: rhyperior,
            ChessRole.KNIGHT: hisuian_arcanine, ChessRole.QUEEN: cradily, ChessRole.KING: terrakion}


# ─── NORMAL ──────────────────────────────────────────────────────────

def make_normal_team() -> dict:
    def meowth(team="normal"):
        return _p("Meowth", team, ChessRole.PAWN, Type.NORMAL, 40, 10, 4, "meowth",
            _ab("Pay Day", "Coins rain on target; +10 dmg, steals 2 defense permanently.",
                3, dmg=10))
    def noctowl(team="normal"):
        return _p("Noctowl", team, ChessRole.BISHOP, Type.NORMAL, 60, 13, 6, "noctowl",
            _ab("Hypnosis", "Puts target to sleep (frozen 2 turns), no damage.",
                4, freeze=True))
    def snorlax(team="normal"):
        return _p("Snorlax", team, ChessRole.ROOK, Type.NORMAL, 160, 14, 12, "snorlax",
            _ab("Body Slam", "Massive body-check: +18 dmg, paralyzes target for 1 turn.",
                3, dmg=18, freeze=True))
    def dudunsparce(team="normal"):
        return _p("Dudunsparce", team, ChessRole.KNIGHT, Type.NORMAL, 65, 13, 7, "dudunsparce",
            _ab("Hyper Drill", "Drills through defense, ignores 50% of target's DEF, +12 dmg.",
                3, dmg=12))
    def lopunny(team="normal"):
        return _p("Lopunny", team, ChessRole.QUEEN, Type.NORMAL, 65, 18, 6, "lopunny",
            _ab("High Jump Kick", "Flying kick: +22 dmg, if it misses Lopunny takes 10 recoil.",
                3, dmg=22))
    def terapagos(team="normal"):
        return _p("Terapagos", team, ChessRole.KING, Type.NORMAL, 128, 14, 14, "terapagos",
            _ab("Tera Starstorm", "Crystal blast hits all enemies on board in a row for 16 dmg.",
                5, dmg=16, aoe=True))
    return {ChessRole.PAWN: meowth, ChessRole.BISHOP: noctowl, ChessRole.ROOK: snorlax,
            ChessRole.KNIGHT: dudunsparce, ChessRole.QUEEN: lopunny, ChessRole.KING: terapagos}


# ─── ICE ──────────────────────────────────────────────────────────

def make_ice_team() -> dict:
    def sneasel(team="ice"):
        return _p("Sneasel", team, ChessRole.PAWN, Type.ICE, 38, 13, 4, "sneasel",
            _ab("Ice Shard", "Priority ice crystal: +8 dmg, always strikes first.",
                3, dmg=8))
    def alolan_sandslash(team="ice"):
        return _p("Alolan Sandslash", team, ChessRole.BISHOP, Type.ICE, 62, 16, 9, "alolan_sandslash",
            _ab("Icicle Crash", "Diagonal ice lance: +14 dmg, may flinch target (freeze 1 turn).",
                3, dmg=14, freeze=True))
    def baxcalibur(team="ice"):
        return _p("Baxcalibur", team, ChessRole.ROOK, Type.ICE, 115, 20, 11, "baxcalibur",
            _ab("Glaive Rush", "Charges in a line, hits everything in path for +18 dmg.",
                4, dmg=18))
    def mamoswine(team="ice"):
        return _p("Mamoswine", team, ChessRole.KNIGHT, Type.ICE, 80, 17, 8, "mamoswine",
            _ab("Ice Fang", "Bites target: +12 dmg, freezes for 1 turn.",
                3, dmg=12, freeze=True))
    def froslass(team="ice"):
        return _p("Froslass", team, ChessRole.QUEEN, Type.ICE, 70, 18, 6, "froslass",
            _ab("Blizzard", "AoE ice storm hits all adjacent enemies, may freeze each.",
                4, dmg=16, aoe=True, freeze=True))
    def kyurem(team="ice"):
        return _p("Kyurem", team, ChessRole.KING, Type.ICE, 125, 17, 11, "kyurem",
            _ab("Glaciate", "Freezes and slows all enemies in column, deals 14 dmg to each.",
                5, dmg=14, aoe=True, freeze=True))
    return {ChessRole.PAWN: sneasel, ChessRole.BISHOP: alolan_sandslash, ChessRole.ROOK: baxcalibur,
            ChessRole.KNIGHT: mamoswine, ChessRole.QUEEN: froslass, ChessRole.KING: kyurem}


# ─── FIGHTING ─────────────────────────────────────────────────────

def make_fighting_team() -> dict:
    def tyrogue(team="fighting"):
        return _p("Tyrogue", team, ChessRole.PAWN, Type.FIGHTING, 35, 14, 5, "tyrogue",
            _ab("Mach Punch", "Priority quick jab: +8 dmg, always goes first.",
                2, dmg=8))
    def breloom(team="fighting"):
        return _p("Breloom", team, ChessRole.BISHOP, Type.FIGHTING, 60, 22, 5, "breloom",
            _ab("Spore Punch", "Delivers spores on hit: +10 dmg, poisons target (burn 2 turns).",
                3, dmg=10, burn=True))
    def annihilape(team="fighting"):
        return _p("Annihilape", team, ChessRole.ROOK, Type.FIGHTING, 110, 18, 9, "annihilape",
            _ab("Rage Fist", "Grows stronger with each hit taken; +15 base dmg, +3 per injury.",
                3, dmg=15))
    def sirfetchd(team="fighting"):
        return _p("Sirfetch'd", team, ChessRole.KNIGHT, Type.FIGHTING, 68, 20, 8, "sirfetchd",
            _ab("Meteor Assault", "Charges for full power: +24 dmg, but can't act next turn.",
                4, dmg=24))
    def hisuian_lilligant(team="fighting"):
        return _p("Hisuian Lilligant", team, ChessRole.QUEEN, Type.FIGHTING, 72, 19, 7, "hisuian_lilligant",
            _ab("Victory Dance", "Triple dance boosts ATK+4, DEF+2, heals 12 HP.",
                4, dmg=0, heal=12, shield=True))
    def koraidon(team="fighting"):
        return _p("Koraidon", team, ChessRole.KING, Type.FIGHTING, 128, 21, 12, "koraidon",
            _ab("Collision Course", "Prehistoric bulldoze: hits all in row for +20 dmg, pushes all back.",
                5, dmg=20, aoe=True, push=True))
    return {ChessRole.PAWN: tyrogue, ChessRole.BISHOP: breloom, ChessRole.ROOK: annihilape,
            ChessRole.KNIGHT: sirfetchd, ChessRole.QUEEN: hisuian_lilligant, ChessRole.KING: koraidon}


# ─── POISON ──────────────────────────────────────────────────────

def make_poison_team() -> dict:
    def ekans(team="poison"):
        return _p("Ekans", team, ChessRole.PAWN, Type.POISON, 35, 11, 4, "ekans",
            _ab("Poison Sting", "Injects venom: +6 dmg, poisons target (burn 2 turns).",
                3, dmg=6, burn=True))
    def beedrill(team="poison"):
        return _p("Beedrill", team, ChessRole.BISHOP, Type.POISON, 55, 20, 3, "beedrill",
            _ab("Twineedle", "Stings twice: each hit +9 dmg, second hit may poison.",
                2, dmg=18, burn=True))
    def venusaur(team="poison"):
        return _p("Venusaur", team, ChessRole.ROOK, Type.POISON, 100, 16, 10, "venusaur",
            _ab("Petal Blizzard", "Toxic petals hit all adjacent: +12 dmg each, poison on contact.",
                4, dmg=12, aoe=True, burn=True))
    def scolipede(team="poison"):
        return _p("Scolipede", team, ChessRole.KNIGHT, Type.POISON, 65, 17, 6, "scolipede",
            _ab("Toxic Spikes", "Lays hidden toxic traps on 2 adjacent tiles for 3 turns.",
                3, dmg=10, burn=True))
    def roserade(team="poison"):
        return _p("Roserade", team, ChessRole.QUEEN, Type.POISON, 68, 21, 5, "roserade",
            _ab("Poison Bouquet", "Ranged poisonous barrage: +18 dmg, spreads poison AoE.",
                3, dmg=18, aoe=True, burn=True))
    def eternatus(team="poison"):
        return _p("Eternatus", team, ChessRole.KING, Type.POISON, 130, 17, 10, "eternatus",
            _ab("Eternabeam", "Colossal energy blast: +28 dmg in a line, toxic residue lingers.",
                5, dmg=28))
    return {ChessRole.PAWN: ekans, ChessRole.BISHOP: beedrill, ChessRole.ROOK: venusaur,
            ChessRole.KNIGHT: scolipede, ChessRole.QUEEN: roserade, ChessRole.KING: eternatus}


# ─── GROUND ──────────────────────────────────────────────────────

def make_ground_team() -> dict:
    def geodude(team="ground"):
        return _p("Geodude", team, ChessRole.PAWN, Type.GROUND, 40, 10, 9, "geodude",
            _ab("Rollout", "Rolls forward dealing +8 dmg; damage doubles if used consecutively.",
                3, dmg=8))
    def gliscor(team="ground"):
        return _p("Gliscor", team, ChessRole.BISHOP, Type.GROUND, 65, 18, 8, "gliscor",
            _ab("Acrobatics", "Glides diagonally to poison target: +14 dmg, toxic on hit.",
                3, dmg=14, burn=True))
    def camerupt(team="ground"):
        return _p("Camerupt", team, ChessRole.ROOK, Type.GROUND, 100, 17, 10, "camerupt",
            _ab("Earth Power", "Eruption along file: +16 dmg to all in column, leaves burn terrain.",
                4, dmg=16, aoe=True, burn=True))
    def excadrill(team="ground"):
        return _p("Excadrill", team, ChessRole.KNIGHT, Type.GROUND, 75, 19, 8, "excadrill",
            _ab("Drill Run", "Drill ignores defense; +18 dmg, critical hit chance boosted.",
                3, dmg=18))
    def flygon(team="ground"):
        return _p("Flygon", team, ChessRole.QUEEN, Type.GROUND, 78, 20, 7, "flygon",
            _ab("Dragon Rush", "Soars and slams: +20 dmg, pushes target back 1 tile.",
                3, dmg=20, push=True))
    def groudon(team="ground"):
        return _p("Groudon", team, ChessRole.KING, Type.GROUND, 140, 18, 14, "groudon",
            _ab("Precipice Blades", "Jagged fissure hits all enemies in a 3×3 zone for +22 dmg.",
                5, dmg=22, aoe=True))
    return {ChessRole.PAWN: geodude, ChessRole.BISHOP: gliscor, ChessRole.ROOK: camerupt,
            ChessRole.KNIGHT: excadrill, ChessRole.QUEEN: flygon, ChessRole.KING: groudon}


# ─── FLYING ──────────────────────────────────────────────────────

def make_flying_team() -> dict:
    def vullaby(team="flying"):
        return _p("Vullaby", team, ChessRole.PAWN, Type.FLYING, 38, 11, 5, "vullaby",
            _ab("Bone Rush", "Swoops and jabs with bone shard: +9 dmg, chance to push back.",
                3, dmg=9, push=True))
    def xatu(team="flying"):
        return _p("Xatu", team, ChessRole.BISHOP, Type.FLYING, 58, 17, 5, "xatu",
            _ab("Future Sight", "Schedules a psychic hit 2 turns ahead for +20 dmg.",
                4, dmg=20))
    def corviknight(team="flying"):
        return _p("Corviknight", team, ChessRole.ROOK, Type.FLYING, 98, 15, 13, "corviknight",
            _ab("Steel Wing", "Iron wings strike for +16 dmg, raises own defense +4.",
                3, dmg=16, shield=True))
    def staraptor(team="flying"):
        return _p("Staraptor", team, ChessRole.KNIGHT, Type.FLYING, 70, 20, 6, "staraptor",
            _ab("Close Combat", "Reckless assault: +22 dmg, lowers own defense by 2.",
                3, dmg=22))
    def talonflame(team="flying"):
        return _p("Talonflame", team, ChessRole.QUEEN, Type.FLYING, 72, 19, 6, "talonflame",
            _ab("Brave Bird", "High-speed dive: +24 dmg, recoil 8 damage to self.",
                3, dmg=24))
    def rayquaza(team="flying"):
        return _p("Rayquaza", team, ChessRole.KING, Type.FLYING, 135, 20, 11, "rayquaza",
            _ab("Dragon Ascent", "Sky-high boost then crash: +26 dmg AoE, clears all adjacent foes.",
                5, dmg=26, aoe=True))
    return {ChessRole.PAWN: vullaby, ChessRole.BISHOP: xatu, ChessRole.ROOK: corviknight,
            ChessRole.KNIGHT: staraptor, ChessRole.QUEEN: talonflame, ChessRole.KING: rayquaza}


# ─── PSYCHIC ─────────────────────────────────────────────────────

def make_psychic_team() -> dict:
    def veluza(team="psychic"):
        return _p("Veluza", team, ChessRole.PAWN, Type.PSYCHIC, 38, 13, 5, "veluza",
            _ab("Psywave", "Variable psi wave: +4–12 random psychic damage.",
                2, dmg=8))
    def gothitelle(team="psychic"):
        return _p("Gothitelle", team, ChessRole.BISHOP, Type.PSYCHIC, 60, 17, 7, "gothitelle",
            _ab("Dark Pulse", "Psychic dark ripple: +14 dmg, may cause flinch (freeze 1 turn).",
                3, dmg=14, freeze=True))
    def metagross(team="psychic"):
        return _p("Metagross", team, ChessRole.ROOK, Type.PSYCHIC, 105, 18, 14, "metagross",
            _ab("Meteor Mash", "Meteor slam: +18 dmg, raises own attack +3.",
                3, dmg=18))
    def farigiraf(team="psychic"):
        return _p("Farigiraf", team, ChessRole.KNIGHT, Type.PSYCHIC, 70, 14, 8, "farigiraf",
            _ab("Twin Beam", "Fires two linked psychic beams to different targets: +10 each.",
                3, dmg=10))
    def gardevoir(team="psychic"):
        return _p("Gardevoir", team, ChessRole.QUEEN, Type.PSYCHIC, 78, 21, 6, "gardevoir",
            _ab("Moonblast", "Fairy-psychic fusion: +20 dmg, lowers enemy special attack.",
                3, dmg=20))
    def ultra_necrozma(team="psychic"):
        return _p("Ultra Necrozma", team, ChessRole.KING, Type.PSYCHIC, 130, 22, 11, "ultra_necrozma",
            _ab("Photon Geyser", "Ultra light eruption: +26 dmg, ignores all defense, hits AoE.",
                5, dmg=26, aoe=True))
    return {ChessRole.PAWN: veluza, ChessRole.BISHOP: gothitelle, ChessRole.ROOK: metagross,
            ChessRole.KNIGHT: farigiraf, ChessRole.QUEEN: gardevoir, ChessRole.KING: ultra_necrozma}


# ─── BUG ─────────────────────────────────────────────────────────

def make_bug_team() -> dict:
    def scyther(team="bug"):
        return _p("Scyther", team, ChessRole.PAWN, Type.BUG, 40, 15, 5, "scyther",
            _ab("Slash Frenzy", "Dual scythe slash: +8 dmg, lowers target defense by 2.",
                2, dmg=8))
    def lokix(team="bug"):
        return _p("Lokix", team, ChessRole.BISHOP, Type.BUG, 58, 19, 5, "lokix",
            _ab("Lunge", "Leaps at target: +14 dmg, lowers their attack by 2.",
                3, dmg=14))
    def golisopod(team="bug"):
        return _p("Golisopod", team, ChessRole.ROOK, Type.BUG, 105, 16, 13, "golisopod",
            _ab("First Impression", "Ambush strike: +24 dmg but only usable immediately after moving.",
                4, dmg=24))
    def vikavolt(team="bug"):
        return _p("Vikavolt", team, ChessRole.KNIGHT, Type.BUG, 62, 17, 6, "vikavolt",
            _ab("Bug Buzz", "Vibrating sonic blast: +14 dmg, lowers target's defense.",
                3, dmg=14))
    def volcarona(team="bug"):
        return _p("Volcarona", team, ChessRole.QUEEN, Type.BUG, 75, 22, 6, "volcarona",
            _ab("Fiery Dance", "Blazing moth dance: +18 dmg, raises own attack +3, burns target.",
                3, dmg=18, burn=True))
    def genesect(team="bug"):
        return _p("Genesect", team, ChessRole.KING, Type.BUG, 120, 19, 11, "genesect",
            _ab("Techno Blast", "Laser cannon: +24 dmg in a line ignoring all cover.",
                5, dmg=24))
    return {ChessRole.PAWN: scyther, ChessRole.BISHOP: lokix, ChessRole.ROOK: golisopod,
            ChessRole.KNIGHT: vikavolt, ChessRole.QUEEN: volcarona, ChessRole.KING: genesect}


# ─── GHOST ───────────────────────────────────────────────────────

def make_ghost_team() -> dict:
    def golett(team="ghost"):
        return _p("Golett", team, ChessRole.PAWN, Type.GHOST, 42, 11, 6, "golett",
            _ab("Shadow Punch", "Unavoidable ghost fist: +10 dmg, always hits.",
                2, dmg=10))
    def hisuian_typhlosion(team="ghost"):
        return _p("Hisuian Typhlosion", team, ChessRole.BISHOP, Type.GHOST, 66, 18, 6, "hisuian_typhlosion",
            _ab("Infernal Parade", "Ghostly fire torches target: +14 dmg, burns for 2 turns.",
                3, dmg=14, burn=True))
    def dusknoir(team="ghost"):
        return _p("Dusknoir", team, ChessRole.ROOK, Type.GHOST, 100, 14, 14, "dusknoir",
            _ab("Pain Split", "Splits HP total with target, equalizing both to average HP.",
                4, heal=15))
    def aegislash(team="ghost"):
        return _p("Aegislash", team, ChessRole.KNIGHT, Type.GHOST, 68, 18, 14, "aegislash",
            _ab("King's Shield", "Enters shield stance: blocks all damage for 1 turn, counters melee.",
                3, shield=True))
    def flutter_mane(team="ghost"):
        return _p("Flutter Mane", team, ChessRole.QUEEN, Type.GHOST, 72, 24, 5, "flutter_mane",
            _ab("Moongeist Beam", "Ignores target's ability and defense: +22 dmg, may freeze.",
                3, dmg=22, freeze=True))
    def giratina(team="ghost"):
        return _p("Giratina", team, ChessRole.KING, Type.GHOST, 140, 16, 12, "giratina",
            _ab("Shadow Force", "Vanishes then strikes: +28 dmg, untargetable for 1 turn.",
                5, dmg=28))
    return {ChessRole.PAWN: golett, ChessRole.BISHOP: hisuian_typhlosion, ChessRole.ROOK: dusknoir,
            ChessRole.KNIGHT: aegislash, ChessRole.QUEEN: flutter_mane, ChessRole.KING: giratina}


# ─── DRAGON ──────────────────────────────────────────────────────

def make_dragon_team() -> dict:
    def jangmo_o(team="dragon"):
        return _p("Jangmo-o", team, ChessRole.PAWN, Type.DRAGON, 42, 12, 7, "jangmo_o",
            _ab("Clangorous Smash", "Clashes scales together: +8 dmg, raises own all stats slightly.",
                3, dmg=8))
    def garchomp(team="dragon"):
        return _p("Garchomp", team, ChessRole.BISHOP, Type.DRAGON, 68, 22, 8, "garchomp",
            _ab("Sand Tomb", "Traps target in a sand vortex: +12 dmg, target can't move 1 turn.",
                3, dmg=12, freeze=True))
    def dragonite(team="dragon"):
        return _p("Dragonite", team, ChessRole.ROOK, Type.DRAGON, 105, 19, 10, "dragonite",
            _ab("Extreme Speed", "Priority rush: +16 dmg, always acts first this turn.",
                3, dmg=16))
    def kingdra(team="dragon"):
        return _p("Kingdra", team, ChessRole.KNIGHT, Type.DRAGON, 72, 17, 9, "kingdra",
            _ab("Draco Meteor", "Launches a meteor: +22 dmg, lowers own sp.atk after.",
                4, dmg=22))
    def dragapult(team="dragon"):
        return _p("Dragapult", team, ChessRole.QUEEN, Type.DRAGON, 78, 23, 7, "dragapult",
            _ab("Phantom Force", "Launches phantom: +20 dmg, phases through shields.",
                3, dmg=20))
    def zygarde_complete(team="dragon"):
        return _p("Zygarde Complete", team, ChessRole.KING, Type.DRAGON, 150, 18, 13, "zygarde_complete",
            _ab("Core Enforcer", "Nullifies all enemy abilities in range; +22 dmg AoE.",
                5, dmg=22, aoe=True))
    return {ChessRole.PAWN: jangmo_o, ChessRole.BISHOP: garchomp, ChessRole.ROOK: dragonite,
            ChessRole.KNIGHT: kingdra, ChessRole.QUEEN: dragapult, ChessRole.KING: zygarde_complete}


# ─── DARK ────────────────────────────────────────────────────────

def make_dark_team() -> dict:
    def houndour(team="dark"):
        return _p("Houndour", team, ChessRole.PAWN, Type.DARK, 40, 13, 4, "houndour",
            _ab("Bite", "Crunching bite: +9 dmg, may cause flinch (freeze 1 turn).",
                2, dmg=9, freeze=True))
    def krookodile(team="dark"):
        return _p("Krookodile", team, ChessRole.BISHOP, Type.DARK, 65, 20, 7, "krookodile",
            _ab("Crunch", "Powerful jaw: +16 dmg, lowers target's defense by 3.",
                3, dmg=16))
    def tyranitar(team="dark"):
        return _p("Tyranitar", team, ChessRole.ROOK, Type.DARK, 110, 18, 13, "tyranitar",
            _ab("Stone Edge", "Critical rock slice: +18 dmg, high crit ratio, creates sandstorm.",
                4, dmg=18))
    def kingambit(team="dark"):
        return _p("Kingambit", team, ChessRole.KNIGHT, Type.DARK, 72, 21, 10, "kingambit",
            _ab("Kowtow Cleave", "Never misses; +18 dmg, restores 6 HP to self.",
                3, dmg=18, heal=6))
    def meowscarada(team="dark"):
        return _p("Meowscarada", team, ChessRole.QUEEN, Type.DARK, 70, 23, 6, "meowscarada",
            _ab("Flower Trick", "Always crits: +22 dmg, ignores defense entirely.",
                3, dmg=22))
    def hoopa_unbound(team="dark"):
        return _p("Hoopa Unbound", team, ChessRole.KING, Type.DARK, 125, 21, 10, "hoopa_unbound",
            _ab("Hyperspace Fury", "Tears through dimensions: hits all enemies for +20 dmg, ignores shields.",
                5, dmg=20, aoe=True))
    return {ChessRole.PAWN: houndour, ChessRole.BISHOP: krookodile, ChessRole.ROOK: tyranitar,
            ChessRole.KNIGHT: kingambit, ChessRole.QUEEN: meowscarada, ChessRole.KING: hoopa_unbound}


# ─── STEEL ───────────────────────────────────────────────────────

def make_steel_team() -> dict:
    def mawile(team="steel"):
        return _p("Mawile", team, ChessRole.PAWN, Type.STEEL, 40, 13, 9, "mawile",
            _ab("Iron Head", "Steel headbutt: +10 dmg, may flinch target.",
                2, dmg=10, freeze=True))
    def lucario(team="steel"):
        return _p("Lucario", team, ChessRole.BISHOP, Type.STEEL, 62, 21, 7, "lucario",
            _ab("Aura Sphere", "Never misses, aura blast: +16 dmg ignoring defense.",
                3, dmg=16))
    def archaludon(team="steel"):
        return _p("Archaludon", team, ChessRole.ROOK, Type.STEEL, 105, 16, 14, "archaludon",
            _ab("Electro Shot", "Charges electricity then fires: +20 dmg, paralyzes target.",
                4, dmg=20, freeze=True))
    def empoleon(team="steel"):
        return _p("Empoleon", team, ChessRole.KNIGHT, Type.STEEL, 74, 17, 11, "empoleon",
            _ab("Aqua Jet", "Priority water dash: +12 dmg, always first to act.",
                3, dmg=12))
    def tinkaton(team="steel"):
        return _p("Tinkaton", team, ChessRole.QUEEN, Type.STEEL, 76, 20, 8, "tinkaton",
            _ab("Gigaton Hammer", "Colossal mallet swing: +26 dmg, can't use same move consecutively.",
                4, dmg=26))
    def dialga(team="steel"):
        return _p("Dialga", team, ChessRole.KING, Type.STEEL, 135, 18, 14, "dialga",
            _ab("Roar of Time", "Temporal shockwave: all enemies lose 1 turn, +22 dmg AoE.",
                5, dmg=22, aoe=True, freeze=True))
    return {ChessRole.PAWN: mawile, ChessRole.BISHOP: lucario, ChessRole.ROOK: archaludon,
            ChessRole.KNIGHT: empoleon, ChessRole.QUEEN: tinkaton, ChessRole.KING: dialga}


# ─── FAIRY ───────────────────────────────────────────────────────

def make_fairy_team() -> dict:
    def clefairy(team="fairy"):
        return _p("Clefairy", team, ChessRole.PAWN, Type.FAIRY, 40, 10, 6, "clefairy",
            _ab("Metronome", "Random move: effect varies wildly each use. +6–16 dmg.",
                2, dmg=10))
    def hatterene(team="fairy"):
        return _p("Hatterene", team, ChessRole.BISHOP, Type.FAIRY, 62, 19, 7, "hatterene",
            _ab("Mystical Explosion", "Stored psychic energy: +16 dmg, more powerful at low HP.",
                3, dmg=16))
    def grimmsnarl(team="fairy"):
        return _p("Grimmsnarl", team, ChessRole.ROOK, Type.FAIRY, 100, 17, 10, "grimmsnarl",
            _ab("Spirit Break", "Vicious attack: +16 dmg, heavily lowers target's special attack.",
                3, dmg=16))
    def alolan_ninetales(team="fairy"):
        return _p("Alolan Ninetales", team, ChessRole.KNIGHT, Type.FAIRY, 68, 16, 8, "alolan_ninetales",
            _ab("Dazzling Gleam", "Blinding fairy pulse: +14 dmg, freezes target for 1 turn.",
                3, dmg=14, freeze=True))
    def florges(team="fairy"):
        return _p("Florges", team, ChessRole.QUEEN, Type.FAIRY, 78, 18, 8, "florges",
            _ab("Moonblast Bloom", "Supercharged moonblast: +20 dmg, heals self 10 HP.",
                3, dmg=20, heal=10))
    def iron_valiant(team="fairy"):
        return _p("Iron Valiant", team, ChessRole.KING, Type.FAIRY, 126, 20, 12, "iron_valiant",
            _ab("Sword of Ruin", "Slashes all enemies on board in a cross: +22 dmg, lowers all defenses.",
                5, dmg=22, aoe=True))
    return {ChessRole.PAWN: clefairy, ChessRole.BISHOP: hatterene, ChessRole.ROOK: grimmsnarl,
            ChessRole.KNIGHT: alolan_ninetales, ChessRole.QUEEN: florges, ChessRole.KING: iron_valiant}


# ═══════════════════════════════════════════════════════════════════
#  MASTER REGISTRY
# ═══════════════════════════════════════════════════════════════════

FIRE_TEAM_FACTORY     = make_fire_team()
WATER_TEAM_FACTORY    = make_water_team()
GRASS_TEAM_FACTORY    = make_grass_team()
ELECTRIC_TEAM_FACTORY = make_electric_team()
ROCK_TEAM_FACTORY     = make_rock_team()
NORMAL_TEAM_FACTORY   = make_normal_team()
ICE_TEAM_FACTORY      = make_ice_team()
FIGHTING_TEAM_FACTORY = make_fighting_team()
POISON_TEAM_FACTORY   = make_poison_team()
GROUND_TEAM_FACTORY   = make_ground_team()
FLYING_TEAM_FACTORY   = make_flying_team()
PSYCHIC_TEAM_FACTORY  = make_psychic_team()
BUG_TEAM_FACTORY      = make_bug_team()
GHOST_TEAM_FACTORY    = make_ghost_team()
DRAGON_TEAM_FACTORY   = make_dragon_team()
DARK_TEAM_FACTORY     = make_dark_team()
STEEL_TEAM_FACTORY    = make_steel_team()
FAIRY_TEAM_FACTORY    = make_fairy_team()

ALL_TEAM_FACTORIES: dict[Type, dict] = {
    Type.FIRE:     FIRE_TEAM_FACTORY,
    Type.WATER:    WATER_TEAM_FACTORY,
    Type.GRASS:    GRASS_TEAM_FACTORY,
    Type.ELECTRIC: ELECTRIC_TEAM_FACTORY,
    Type.ROCK:     ROCK_TEAM_FACTORY,
    Type.NORMAL:   NORMAL_TEAM_FACTORY,
    Type.ICE:      ICE_TEAM_FACTORY,
    Type.FIGHTING: FIGHTING_TEAM_FACTORY,
    Type.POISON:   POISON_TEAM_FACTORY,
    Type.GROUND:   GROUND_TEAM_FACTORY,
    Type.FLYING:   FLYING_TEAM_FACTORY,
    Type.PSYCHIC:  PSYCHIC_TEAM_FACTORY,
    Type.BUG:      BUG_TEAM_FACTORY,
    Type.GHOST:    GHOST_TEAM_FACTORY,
    Type.DRAGON:   DRAGON_TEAM_FACTORY,
    Type.DARK:     DARK_TEAM_FACTORY,
    Type.STEEL:    STEEL_TEAM_FACTORY,
    Type.FAIRY:    FAIRY_TEAM_FACTORY,
}


# ═══════════════════════════════════════════════════════════════════
#  SPRITE URLS  (PokeAPI official artwork — all 18 types)
# ═══════════════════════════════════════════════════════════════════

_BASE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork"

SPRITE_URLS: dict[str, str] = {
    # ── Fire ────────────────────────────────────────────────────────
    "litten":              f"{_BASE}/725.png",
    "entei":               f"{_BASE}/1020.png",
    "delphox":             f"{_BASE}/10293.png",
    "emboar":              f"{_BASE}/10286.png",
    "rapidash":            f"{_BASE}/78.png",
    "salazzle":            f"{_BASE}/758.png",
    # ── Water ───────────────────────────────────────────────────────
    "squirtle":            f"{_BASE}/7.png",
    "kyogre":              f"{_BASE}/10077.png",
    "primarina":           f"{_BASE}/730.png",
    "swampert":            f"{_BASE}/10064.png",
    "basculegion":         f"{_BASE}/902.png",
    "greninja":            f"{_BASE}/10294.png",
    # ── Grass ───────────────────────────────────────────────────────
    "treecko":             f"{_BASE}/252.png",
    "decidueye":           f"{_BASE}/724.png",
    "rillaboom":           f"{_BASE}/812.png",
    "gogoat":              f"{_BASE}/672.png",
    "serperior":           f"{_BASE}/497.png",
    "celebi":              f"{_BASE}/251.png",
    # ── Electric ────────────────────────────────────────────────────
    "pikachu":             f"{_BASE}/25.png",
    "luxray":              f"{_BASE}/405.png",
    "bellibolt":           f"{_BASE}/939.png",
    "oricorio_pompom":     f"{_BASE}/10123.png",
    "lanturn":             f"{_BASE}/171.png",
    "zekrom":              f"{_BASE}/644.png",
    # ── Rock ────────────────────────────────────────────────────────
    "nosepass":            f"{_BASE}/299.png",
    "aerodactyl":          f"{_BASE}/142.png",
    "rhyperior":           f"{_BASE}/464.png",
    "hisuian_arcanine":    f"{_BASE}/10230.png",
    "cradily":             f"{_BASE}/346.png",
    "terrakion":           f"{_BASE}/639.png",
    # ── Normal ──────────────────────────────────────────────────────
    "meowth":              f"{_BASE}/52.png",
    "noctowl":             f"{_BASE}/164.png",
    "snorlax":             f"{_BASE}/143.png",
    "dudunsparce":         f"{_BASE}/982.png",
    "lopunny":             f"{_BASE}/10088.png",
    "terapagos":           f"{_BASE}/10276.png",
    # ── Ice ─────────────────────────────────────────────────────────
    "sneasel":             f"{_BASE}/215.png",
    "alolan_sandslash":    f"{_BASE}/10102.png",
    "baxcalibur":          f"{_BASE}/10325.png",
    "mamoswine":           f"{_BASE}/473.png",
    "froslass":            f"{_BASE}/10285.png",
    "kyurem":              f"{_BASE}/646.png",
    # ── Fighting ────────────────────────────────────────────────────
    "tyrogue":             f"{_BASE}/236.png",
    "breloom":             f"{_BASE}/286.png",
    "annihilape":          f"{_BASE}/979.png",
    "sirfetchd":           f"{_BASE}/865.png",
    "hisuian_lilligant":   f"{_BASE}/10237.png",
    "koraidon":            f"{_BASE}/1007.png",
    # ── Poison ──────────────────────────────────────────────────────
    "ekans":               f"{_BASE}/23.png",
    "beedrill":            f"{_BASE}/10090.png",
    "venusaur":            f"{_BASE}/10033.png",
    "scolipede":           f"{_BASE}/10288.png",
    "roserade":            f"{_BASE}/407.png",
    "eternatus":           f"{_BASE}/890.png",
    # ── Ground ──────────────────────────────────────────────────────
    "geodude":             f"{_BASE}/74.png",
    "gliscor":             f"{_BASE}/472.png",
    "camerupt":            f"{_BASE}/10087.png",
    "excadrill":           f"{_BASE}/10287.png",
    "flygon":              f"{_BASE}/330.png",
    "groudon":             f"{_BASE}/10078.png",
    # ── Flying ──────────────────────────────────────────────────────
    "vullaby":             f"{_BASE}/629.png",
    "xatu":                f"{_BASE}/178.png",
    "corviknight":         f"{_BASE}/823.png",
    "staraptor":           f"{_BASE}/10308.png",
    "talonflame":          f"{_BASE}/663.png",
    "rayquaza":            f"{_BASE}/10079.png",
    # ── Psychic ─────────────────────────────────────────────────────
    "veluza":              f"{_BASE}/976.png",
    "gothitelle":          f"{_BASE}/576.png",
    "metagross":           f"{_BASE}/10076.png",
    "farigiraf":           f"{_BASE}/981.png",
    "gardevoir":           f"{_BASE}/10051.png",
    "ultra_necrozma":      f"{_BASE}/10157.png",
    # ── Bug ─────────────────────────────────────────────────────────
    "scyther":             f"{_BASE}/123.png",
    "lokix":               f"{_BASE}/920.png",
    "golisopod":           f"{_BASE}/10316.png",
    "vikavolt":            f"{_BASE}/738.png",
    "volcarona":           f"{_BASE}/637.png",
    "genesect":            f"{_BASE}/649.png",
    # ── Ghost ───────────────────────────────────────────────────────
    "golett":              f"{_BASE}/622.png",
    "hisuian_typhlosion":  f"{_BASE}/10233.png",
    "dusknoir":            f"{_BASE}/477.png",
    "aegislash":           f"{_BASE}/681.png",
    "flutter_mane":        f"{_BASE}/987.png",
    "giratina":            f"{_BASE}/487.png",
    # ── Dragon ──────────────────────────────────────────────────────
    "jangmo_o":            f"{_BASE}/782.png",
    "garchomp":            f"{_BASE}/445.png",
    "dragonite":           f"{_BASE}/10281.png",
    "kingdra":             f"{_BASE}/230.png",
    "dragapult":           f"{_BASE}/887.png",
    "zygarde_complete":    f"{_BASE}/10301.png",
    # ── Dark ────────────────────────────────────────────────────────
    "houndour":            f"{_BASE}/228.png",
    "krookodile":          f"{_BASE}/553.png",
    "tyranitar":           f"{_BASE}/10049.png",
    "kingambit":           f"{_BASE}/983.png",
    "meowscarada":         f"{_BASE}/908.png",
    "hoopa_unbound":       f"{_BASE}/10086.png",
    # ── Steel ───────────────────────────────────────────────────────
    "mawile":              f"{_BASE}/303.png",
    "lucario":             f"{_BASE}/10310.png",
    "archaludon":          f"{_BASE}/1018.png",
    "empoleon":            f"{_BASE}/395.png",
    "tinkaton":            f"{_BASE}/959.png",
    "dialga":              f"{_BASE}/483.png",
    # ── Fairy ───────────────────────────────────────────────────────
    "clefairy":            f"{_BASE}/35.png",
    "hatterene":           f"{_BASE}/858.png",
    "grimmsnarl":          f"{_BASE}/861.png",
    "alolan_ninetales":    f"{_BASE}/10104.png",
    "florges":             f"{_BASE}/671.png",
    "iron_valiant":        f"{_BASE}/1006.png",
}