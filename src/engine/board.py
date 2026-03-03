"""
Pokemon Chess - Board Engine
Handles: board state, legal moves, combat resolution, ability effects, turn management
"""

from __future__ import annotations
import copy
from typing import Optional, List, Tuple, Dict
from enum import Enum
from .pokemon import (
    PokemonPiece, ChessRole, Type, FIRE_TEAM_FACTORY, WATER_TEAM_FACTORY,
    get_type_multiplier
)

Pos = Tuple[int, int]   # (row, col) 0-indexed, row 0 = top


class ActionType(Enum):
    MOVE = "move"
    ATTACK = "attack"
    ABILITY = "ability"


class GameStatus(Enum):
    ONGOING = "ongoing"
    FIRE_WINS = "fire_wins"
    WATER_WINS = "water_wins"
    DRAW = "draw"


class Action:
    def __init__(self, action_type: ActionType, from_pos: Pos, to_pos: Pos):
        self.action_type = action_type
        self.from_pos = from_pos
        self.to_pos = to_pos

    def __repr__(self):
        return f"Action({self.action_type.value} {self.from_pos}->{self.to_pos})"

    def to_dict(self):
        return {
            "type": self.action_type.value,
            "from": self.from_pos,
            "to": self.to_pos
        }


class Board:
    SIZE = 8

    def __init__(self):
        self.grid: Dict[Pos, Optional[PokemonPiece]] = {}
        self.turn: str = "fire"          # "fire" or "water"
        self.turn_number: int = 0
        self.history: List[dict] = []    # for RL replay buffer
        self.terrain: Dict[Pos, str] = {}  # "mud", etc.
        self.terrain_turns: Dict[Pos, int] = {}
        self._setup_board()

    def _setup_board(self):
        """Place all pieces in standard chess starting positions."""
        # Water team (top, rows 0-1)
        back_row_w = [ChessRole.ROOK, ChessRole.KNIGHT, ChessRole.BISHOP,
                      ChessRole.QUEEN, ChessRole.KING, ChessRole.BISHOP,
                      ChessRole.KNIGHT, ChessRole.ROOK]
        for col, role in enumerate(back_row_w):
            piece = WATER_TEAM_FACTORY[role](team="water")
            self.grid[(0, col)] = piece

        for col in range(self.SIZE):
            piece = WATER_TEAM_FACTORY[ChessRole.PAWN](team="water")
            self.grid[(1, col)] = piece

        # Fire team (bottom, rows 6-7)
        back_row_f = [ChessRole.ROOK, ChessRole.KNIGHT, ChessRole.BISHOP,
                      ChessRole.QUEEN, ChessRole.KING, ChessRole.BISHOP,
                      ChessRole.KNIGHT, ChessRole.ROOK]
        for col, role in enumerate(back_row_f):
            piece = FIRE_TEAM_FACTORY[role](team="fire")
            self.grid[(7, col)] = piece

        for col in range(self.SIZE):
            piece = FIRE_TEAM_FACTORY[ChessRole.PAWN](team="fire")
            self.grid[(6, col)] = piece

    # ─── Board helpers ───────────────────────────────────────────────────

    def get(self, pos: Pos) -> Optional[PokemonPiece]:
        return self.grid.get(pos)

    def is_empty(self, pos: Pos) -> bool:
        return self.get(pos) is None

    def in_bounds(self, pos: Pos) -> bool:
        r, c = pos
        return 0 <= r < self.SIZE and 0 <= c < self.SIZE

    def pieces(self, team: str) -> List[Tuple[Pos, PokemonPiece]]:
        return [(pos, p) for pos, p in self.grid.items() if p and p.team == team]

    def king_pos(self, team: str) -> Optional[Pos]:
        for pos, p in self.grid.items():
            if p and p.team == team and p.role == ChessRole.KING:
                return pos
        return None

    # ─── Legal move generation ───────────────────────────────────────────

    def legal_actions(self, team: Optional[str] = None) -> List[Action]:
        team = team or self.turn
        actions = []
        for pos, piece in self.pieces(team):
            if piece.status == "frozen":
                continue
            actions += self._moves_for(pos, piece)
            if piece.can_use_ability:
                actions += self._ability_targets(pos, piece)
        return actions

    def _moves_for(self, pos: Pos, piece: PokemonPiece) -> List[Action]:
        r, c = pos
        moves = []

        def add(to_pos, atype=ActionType.MOVE):
            if self.in_bounds(to_pos):
                target = self.get(to_pos)
                if target is None:
                    moves.append(Action(ActionType.MOVE, pos, to_pos))
                elif target.team != piece.team:
                    moves.append(Action(ActionType.ATTACK, pos, to_pos))

        def slide(dr, dc):
            nr, nc = r + dr, c + dc
            while self.in_bounds((nr, nc)):
                target = self.get((nr, nc))
                if target is None:
                    moves.append(Action(ActionType.MOVE, pos, (nr, nc)))
                elif target.team != piece.team:
                    moves.append(Action(ActionType.ATTACK, pos, (nr, nc)))
                    break
                else:
                    break
                nr += dr; nc += dc

        direction = -1 if piece.team == "fire" else 1  # fire moves up (row-), water moves down (row+)

        if piece.role == ChessRole.PAWN:
            # Forward move
            fwd = (r + direction, c)
            if self.in_bounds(fwd) and self.is_empty(fwd):
                moves.append(Action(ActionType.MOVE, pos, fwd))
                # Double step from start
                start_row = 6 if piece.team == "fire" else 1
                dbl = (r + 2 * direction, c)
                if r == start_row and self.is_empty(dbl):
                    moves.append(Action(ActionType.MOVE, pos, dbl))
            # Diagonal captures
            for dc in [-1, 1]:
                diag = (r + direction, c + dc)
                if self.in_bounds(diag):
                    t = self.get(diag)
                    if t and t.team != piece.team:
                        moves.append(Action(ActionType.ATTACK, pos, diag))

        elif piece.role == ChessRole.KNIGHT:
            for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
                add((r+dr, c+dc))

        elif piece.role == ChessRole.BISHOP:
            for dr, dc in [(-1,-1),(-1,1),(1,-1),(1,1)]:
                slide(dr, dc)

        elif piece.role == ChessRole.ROOK:
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                slide(dr, dc)

        elif piece.role == ChessRole.QUEEN:
            for dr, dc in [(-1,-1),(-1,1),(1,-1),(1,1),(-1,0),(1,0),(0,-1),(0,1)]:
                slide(dr, dc)

        elif piece.role == ChessRole.KING:
            for dr in [-1,0,1]:
                for dc in [-1,0,1]:
                    if dr == 0 and dc == 0:
                        continue
                    add((r+dr, c+dc))

        return moves

    def _ability_targets(self, pos: Pos, piece: PokemonPiece) -> List[Action]:
        """Generate ability-use actions based on piece role."""
        r, c = pos
        targets = []
        ability = piece.ability
        enemies = [(p2, pc) for p2, pc in self.grid.items() if pc and pc.team != piece.team]

        if piece.role == ChessRole.PAWN:
            # Ember Dash / Withdraw Shell: target self or adjacent forward
            direction = -1 if piece.team == "fire" else 1
            t = (r + direction, c)
            if piece.team == "fire":  # Ember Dash - targets enemy
                for ep, ec in enemies:
                    if abs(ep[0]-r) <= 2 and abs(ep[1]-c) == 0:
                        targets.append(Action(ActionType.ABILITY, pos, ep))
            else:  # Withdraw Shell - self target
                targets.append(Action(ActionType.ABILITY, pos, pos))

        elif piece.role == ChessRole.KING:
            # AOE: targets adjacent squares with enemies
            for ep, ec in enemies:
                if abs(ep[0]-r) <= 1 and abs(ep[1]-c) <= 1:
                    targets.append(Action(ActionType.ABILITY, pos, ep))
            if not targets:  # still register ability so RL can attempt it
                targets.append(Action(ActionType.ABILITY, pos, pos))

        elif piece.role in (ChessRole.QUEEN, ChessRole.BISHOP):
            # Ranged: any visible enemy
            for ep, ec in enemies:
                targets.append(Action(ActionType.ABILITY, pos, ep))

        elif piece.role == ChessRole.ROOK:
            # Charge: same row or col
            for ep, ec in enemies:
                if ep[0] == r or ep[1] == c:
                    targets.append(Action(ActionType.ABILITY, pos, ep))

        elif piece.role == ChessRole.KNIGHT:
            # Jump: L-shape reach (same as move but only enemies)
            for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
                tp = (r+dr, c+dc)
                if self.in_bounds(tp):
                    t = self.get(tp)
                    if t and t.team != piece.team:
                        targets.append(Action(ActionType.ABILITY, pos, tp))

        return targets

    # ─── Action resolution ───────────────────────────────────────────────

    def apply_action(self, action: Action) -> dict:
        """Execute an action, resolve combat/ability, return event log."""
        events = []
        piece = self.get(action.from_pos)
        target = self.get(action.to_pos)

        if action.action_type == ActionType.MOVE:
            self.grid[action.to_pos] = piece
            del self.grid[action.from_pos]
            events.append({"event": "move", "piece": piece.name,
                           "from": action.from_pos, "to": action.to_pos})
            # Terrain damage
            if action.to_pos in self.terrain and self.terrain[action.to_pos] == "mud":
                piece.take_damage(5, Type.WATER)
                events.append({"event": "terrain_damage", "piece": piece.name, "damage": 5})

        elif action.action_type == ActionType.ATTACK:
            dmg = piece.take_damage.__func__  # dummy ref; we call directly
            effective_dmg = target.take_damage(piece.attack, piece.poke_type)
            events.append({"event": "attack", "attacker": piece.name,
                           "defender": target.name, "damage": effective_dmg,
                           "defender_hp": target.current_hp})
            if not target.is_alive:
                del self.grid[action.to_pos]
                events.append({"event": "captured", "piece": target.name})
                self.grid[action.to_pos] = piece
                del self.grid[action.from_pos]
            # Pawn promotion
            self._check_promotion(action.to_pos if not target.is_alive else action.from_pos)

        elif action.action_type == ActionType.ABILITY:
            events += self._resolve_ability(action, piece, target)
            piece.use_ability()

        self.history.append({"turn": self.turn_number, "action": action.to_dict(), "events": events})
        return events

    def _resolve_ability(self, action: Action, piece: PokemonPiece, target: Optional[PokemonPiece]) -> list:
        events = []
        ab = piece.ability

        # Heal self (Primarina)
        if ab.heal_amount > 0:
            piece.heal(ab.heal_amount)
            piece.status = None
            events.append({"event": "heal", "piece": piece.name, "amount": ab.heal_amount})

        # Shield (Squirtle)
        if ab.shield:
            piece.defense += 5
            events.append({"event": "shield", "piece": piece.name})

        if target and target.team != piece.team:
            # Damage bonus
            if ab.damage_bonus > 0:
                if piece.name == "Greninja":
                    # Double hit ignoring defense
                    dmg = int(piece.attack * get_type_multiplier(piece.poke_type, target.poke_type)) * 2
                    target.current_hp = max(0, target.current_hp - dmg)
                    events.append({"event": "ability_hit", "ability": ab.name,
                                   "target": target.name, "damage": dmg, "hits": 2})
                else:
                    dmg = target.take_damage(piece.attack + ab.damage_bonus, piece.poke_type)
                    events.append({"event": "ability_hit", "ability": ab.name,
                                   "target": target.name, "damage": dmg})

            # Burn status
            if ab.burn and not target.status:
                target.status = "burned"
                target.status_turns = 3 if piece.name == "Salazzle" else 2
                target.defense = max(0, target.defense - (target.defense // 2) if piece.name == "Salazzle" else target.defense)
                events.append({"event": "status", "target": target.name, "status": "burned"})

            # Freeze
            if ab.freeze and not target.status:
                target.status = "frozen"
                target.status_turns = 1
                events.append({"event": "status", "target": target.name, "status": "frozen"})

            # Pushback
            if ab.pushback:
                self._pushback(action.to_pos, action.from_pos, target)
                events.append({"event": "pushback", "target": target.name})

            # Terrain (Swampert)
            if piece.name == "Swampert":
                self.terrain[action.to_pos] = "mud"
                self.terrain_turns[action.to_pos] = 3
                events.append({"event": "terrain", "pos": action.to_pos, "type": "mud"})

            # Remove dead
            if target and not target.is_alive:
                del self.grid[action.to_pos]
                events.append({"event": "captured", "piece": target.name})

        # AOE (Entei, Kyogre)
        if ab.aoe:
            r, c = action.from_pos
            for pos, pc in list(self.grid.items()):
                if pc and pc.team != piece.team:
                    if piece.name == "Kyogre":
                        if pos[0] == r or pos[1] == c:
                            dmg = pc.take_damage(piece.attack + ab.damage_bonus, piece.poke_type)
                            events.append({"event": "aoe_hit", "target": pc.name, "damage": dmg})
                    else:  # Entei - adjacent
                        if abs(pos[0]-r) <= 1 and abs(pos[1]-c) <= 1:
                            if ab.burn and not pc.status:
                                pc.status = "burned"; pc.status_turns = 2
                            events.append({"event": "aoe_burn", "target": pc.name})
            # Remove dead
            for pos in list(self.grid.keys()):
                if self.grid.get(pos) and not self.grid[pos].is_alive:
                    events.append({"event": "captured", "piece": self.grid[pos].name})
                    del self.grid[pos]

        return events

    def _pushback(self, target_pos: Pos, attacker_pos: Pos, target: PokemonPiece):
        tr, tc = target_pos
        ar, ac = attacker_pos
        dr = (tr - ar) // max(1, abs(tr - ar)) if tr != ar else 0
        dc = (tc - ac) // max(1, abs(tc - ac)) if tc != ac else 0
        new_pos = (tr + dr, tc + dc)
        if self.in_bounds(new_pos) and self.is_empty(new_pos):
            self.grid[new_pos] = target
            if target_pos in self.grid:
                del self.grid[target_pos]

    def _check_promotion(self, pos: Pos):
        piece = self.get(pos)
        if not piece or piece.role != ChessRole.PAWN:
            return
        if piece.team == "fire" and pos[0] == 0:
            self.grid[pos] = FIRE_TEAM_FACTORY[ChessRole.QUEEN](team="fire")
        elif piece.team == "water" and pos[0] == 7:
            self.grid[pos] = WATER_TEAM_FACTORY[ChessRole.QUEEN](team="water")

    # ─── Turn management ─────────────────────────────────────────────────

    def end_turn(self):
        # Tick cooldowns and status for current team's pieces
        for pos, piece in self.grid.items():
            if piece and piece.team == self.turn:
                piece.tick_cooldown()
        # Expire terrain
        for pos in list(self.terrain.keys()):
            self.terrain_turns[pos] -= 1
            if self.terrain_turns[pos] <= 0:
                del self.terrain[pos]; del self.terrain_turns[pos]

        self.turn = "water" if self.turn == "fire" else "fire"
        self.turn_number += 1

    def game_status(self) -> GameStatus:
        fire_king = self.king_pos("fire")
        water_king = self.king_pos("water")
        if not fire_king and not water_king:
            return GameStatus.DRAW
        if not fire_king:
            return GameStatus.WATER_WINS
        if not water_king:
            return GameStatus.FIRE_WINS
        return GameStatus.ONGOING

    # ─── RL state representation ─────────────────────────────────────────

    def to_state_vector(self) -> list:
        """
        Flat numeric state for RL:
        For each cell (64 cells): [has_piece, team, role, hp_ratio, cooldown_ratio, status]
        + turn indicator
        Total: 64*6 + 1 = 385 features
        """
        state = []
        role_map = {None: 0, ChessRole.PAWN: 1, ChessRole.KNIGHT: 2,
                    ChessRole.BISHOP: 3, ChessRole.ROOK: 4,
                    ChessRole.QUEEN: 5, ChessRole.KING: 6}
        status_map = {None: 0, "burned": 1, "frozen": 2}

        for r in range(8):
            for c in range(8):
                piece = self.get((r, c))
                if piece:
                    state += [
                        1,
                        1 if piece.team == "fire" else -1,
                        role_map[piece.role] / 6.0,
                        piece.hp_ratio(),
                        piece.ability_cooldown / max(1, piece.ability.cooldown_max),
                        status_map[piece.status] / 2.0
                    ]
                else:
                    state += [0, 0, 0, 0, 0, 0]

        state.append(1.0 if self.turn == "fire" else -1.0)
        return state

    def clone(self) -> "Board":
        return copy.deepcopy(self)

    def __repr__(self):
        lines = []
        for r in range(8):
            row = []
            for c in range(8):
                p = self.get((r, c))
                if p:
                    symbol = p.name[:3].upper()
                    row.append(f"{p.team[0].upper()}{symbol}")
                else:
                    row.append("  .  ")
            lines.append(" | ".join(row))
        return "\n".join(lines)