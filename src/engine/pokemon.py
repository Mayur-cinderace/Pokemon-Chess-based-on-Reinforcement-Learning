"""
Pokemon Chess - Pokemon Definitions
Each Pokemon has: HP, attack, type, chess_role, unique ability, ability cooldown
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple
from enum import Enum


class Type(Enum):
    FIRE = "fire"
    WATER = "water"
    NORMAL = "normal"


class ChessRole(Enum):
    PAWN = "pawn"
    KNIGHT = "knight"
    BISHOP = "bishop"
    ROOK = "rook"
    QUEEN = "queen"
    KING = "king"


# Type effectiveness chart
TYPE_CHART = {
    (Type.FIRE, Type.WATER): 0.5,   # Fire vs Water (attacker, defender)
    (Type.WATER, Type.FIRE): 2.0,   # Water vs Fire
    (Type.FIRE, Type.FIRE): 0.5,
    (Type.WATER, Type.WATER): 0.5,
    (Type.FIRE, Type.NORMAL): 1.0,
    (Type.WATER, Type.NORMAL): 1.0,
    (Type.NORMAL, Type.FIRE): 1.0,
    (Type.NORMAL, Type.WATER): 1.0,
    (Type.NORMAL, Type.NORMAL): 1.0,
}

def get_type_multiplier(attacker_type: Type, defender_type: Type) -> float:
    return TYPE_CHART.get((attacker_type, defender_type), 1.0)


@dataclass
class Ability:
    name: str
    description: str
    cooldown_max: int          # Turns before it can be used again
    damage_bonus: int          # Extra damage dealt (0 if utility)
    heal_amount: int           # HP restored to self (0 if offensive)
    aoe: bool                  # Hits all adjacent enemies
    pushback: bool             # Knocks enemy back 1 square
    shield: bool               # Grants temporary defense
    freeze: bool               # Prevents enemy from moving next turn
    burn: bool                 # Deals damage-over-time to enemy


@dataclass
class PokemonPiece:
    name: str
    team: str                  # "fire" or "water"
    role: ChessRole
    poke_type: Type
    max_hp: int
    attack: int
    defense: int
    ability: Ability

    # Runtime state
    current_hp: int = 0
    ability_cooldown: int = 0  # turns remaining before ability usable
    status: Optional[str] = None   # "burned", "frozen", None
    status_turns: int = 0
    has_moved: bool = False         # for pawns double-step tracking
    sprite_key: str = ""            # key into sprite lookup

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


# ─────────────────────────────────────────────
#  FIRE TEAM DEFINITIONS
# ─────────────────────────────────────────────

def make_fire_team() -> dict:
    """Returns a dict of role -> PokemonPiece factory callables."""

    def litten(team="fire"):
        return PokemonPiece(
            name="Litten", team=team, role=ChessRole.PAWN,
            poke_type=Type.FIRE, max_hp=45, attack=12, defense=4,
            sprite_key="litten",
            ability=Ability(
                name="Ember Dash",
                description="Dash forward 1 extra square, dealing 8 fire damage on arrival.",
                cooldown_max=3, damage_bonus=8, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    def entei(team="fire"):
        return PokemonPiece(
            name="Entei", team=team, role=ChessRole.KING,
            poke_type=Type.FIRE, max_hp=115, attack=15, defense=8,
            sprite_key="entei",
            ability=Ability(
                name="Sacred Fire",
                description="Burns all adjacent enemies (DoT 2 turns). Cooldown 4.",
                cooldown_max=4, damage_bonus=0, heal_amount=0,
                aoe=True, pushback=False, shield=False, freeze=False, burn=True
            )
        )

    def delphox(team="fire"):
        return PokemonPiece(
            name="Delphox", team=team, role=ChessRole.QUEEN,
            poke_type=Type.FIRE, max_hp=75, attack=22, defense=5,
            sprite_key="delphox",
            ability=Ability(
                name="Mystical Fire",
                description="Ranged psychic fire bolt: +20 damage, reduces enemy attack by 2 for 2 turns.",
                cooldown_max=3, damage_bonus=20, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    def emboar(team="fire"):
        return PokemonPiece(
            name="Emboar", team=team, role=ChessRole.ROOK,
            poke_type=Type.FIRE, max_hp=110, attack=18, defense=10,
            sprite_key="emboar",
            ability=Ability(
                name="Heat Crash",
                description="Charges forward, pushes enemy back 2 squares, deals 15 damage.",
                cooldown_max=3, damage_bonus=15, heal_amount=0,
                aoe=False, pushback=True, shield=False, freeze=False, burn=False
            )
        )

    def rapidash(team="fire"):
        return PokemonPiece(
            name="Rapidash", team=team, role=ChessRole.KNIGHT,
            poke_type=Type.FIRE, max_hp=65, attack=16, defense=6,
            sprite_key="rapidash",
            ability=Ability(
                name="Flame Charge",
                description="Boosts own movement: can move an extra L-shape this turn. +10 dmg.",
                cooldown_max=2, damage_bonus=10, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    def salazzle(team="fire"):
        return PokemonPiece(
            name="Salazzle", team=team, role=ChessRole.BISHOP,
            poke_type=Type.FIRE, max_hp=60, attack=19, defense=4,
            sprite_key="salazzle",
            ability=Ability(
                name="Corrosive Gas",
                description="Poisons diagonal target: burns for 3 turns and halves their defense.",
                cooldown_max=3, damage_bonus=5, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=False, burn=True
            )
        )

    return {
        ChessRole.PAWN:   litten,
        ChessRole.KING:   entei,
        ChessRole.QUEEN:  delphox,
        ChessRole.ROOK:   emboar,
        ChessRole.KNIGHT: rapidash,
        ChessRole.BISHOP: salazzle,
    }


# ─────────────────────────────────────────────
#  WATER TEAM DEFINITIONS
# ─────────────────────────────────────────────

def make_water_team() -> dict:

    def squirtle(team="water"):
        return PokemonPiece(
            name="Squirtle", team=team, role=ChessRole.PAWN,
            poke_type=Type.WATER, max_hp=44, attack=11, defense=6,
            sprite_key="squirtle",
            ability=Ability(
                name="Withdraw Shell",
                description="Boosts own defense by +5 for 2 turns. Cannot be pushed back.",
                cooldown_max=3, damage_bonus=0, heal_amount=0,
                aoe=False, pushback=False, shield=True, freeze=False, burn=False
            )
        )

    def kyogre(team="water"):
        return PokemonPiece(
            name="Kyogre", team=team, role=ChessRole.KING,
            poke_type=Type.WATER, max_hp=125, attack=14, defense=9,
            sprite_key="kyogre",
            ability=Ability(
                name="Origin Pulse",
                description="Massive AOE water blast hits all enemies in same row/col. Cooldown 5.",
                cooldown_max=5, damage_bonus=18, heal_amount=0,
                aoe=True, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    def primarina(team="water"):
        return PokemonPiece(
            name="Primarina", team=team, role=ChessRole.QUEEN,
            poke_type=Type.WATER, max_hp=80, attack=20, defense=6,
            sprite_key="primarina",
            ability=Ability(
                name="Sparkling Aria",
                description="Heals self 20 HP and cleanses status, then deals 10 water dmg to target.",
                cooldown_max=3, damage_bonus=10, heal_amount=20,
                aoe=False, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    def swampert(team="water"):
        return PokemonPiece(
            name="Swampert", team=team, role=ChessRole.ROOK,
            poke_type=Type.WATER, max_hp=100, attack=16, defense=12,
            sprite_key="swampert",
            ability=Ability(
                name="Muddy Water",
                description="Creates muddy terrain: enemy entering square loses 5HP and accuracy drops.",
                cooldown_max=3, damage_bonus=8, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    def basculegion(team="water"):
        return PokemonPiece(
            name="Basculegion", team=team, role=ChessRole.KNIGHT,
            poke_type=Type.WATER, max_hp=70, attack=17, defense=5,
            sprite_key="basculegion",
            ability=Ability(
                name="Wave Crash",
                description="Freezes target for 1 turn (skip next action). Deals 12 water damage.",
                cooldown_max=3, damage_bonus=12, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=True, burn=False
            )
        )

    def greninja(team="water"):
        return PokemonPiece(
            name="Greninja", team=team, role=ChessRole.BISHOP,
            poke_type=Type.WATER, max_hp=55, attack=21, defense=3,
            sprite_key="greninja",
            ability=Ability(
                name="Water Shuriken",
                description="Hits target twice (2x attack). Ignores defense.",
                cooldown_max=2, damage_bonus=0, heal_amount=0,
                aoe=False, pushback=False, shield=False, freeze=False, burn=False
            )
        )

    return {
        ChessRole.PAWN:   squirtle,
        ChessRole.KING:   kyogre,
        ChessRole.QUEEN:  primarina,
        ChessRole.ROOK:   swampert,
        ChessRole.KNIGHT: basculegion,
        ChessRole.BISHOP: greninja,
    }


FIRE_TEAM_FACTORY = make_fire_team()
WATER_TEAM_FACTORY = make_water_team()

SPRITE_URLS = {
    # Fire team
    "litten":    "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/725.png",
    "entei":     "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/244.png",
    "delphox":   "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/655.png",
    "emboar":    "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/500.png",
    "rapidash":  "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/78.png",
    "salazzle":  "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/758.png",
    # Water team
    "squirtle":  "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/7.png",
    "kyogre":    "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/382.png",
    "primarina": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/730.png",
    "swampert":  "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/260.png",
    "basculegion":"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/902.png",
    "greninja":  "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/658.png",
}