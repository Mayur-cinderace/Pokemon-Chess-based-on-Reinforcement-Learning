"""
Pokemon Chess - RL Environment
Gym-compatible environment for training RL agents.
State: flat board vector (385 features)
Action: index into legal action list (variable length - masked)
Reward: shaped rewards for captures, HP damage, king threat, win/loss
"""

from __future__ import annotations
import numpy as np
from typing import Optional, Tuple, List
from ..engine.board import Board, Action, ActionType, GameStatus
from ..engine.pokemon import ChessRole


class PokemonChessEnv:
    """
    A self-contained RL environment for Pokemon Chess.
    Compatible with standard RL training loops (DQN, PPO, etc.)

    Observation space: np.float32 array of shape (385,)
    Action space: integer index into legal_actions list
    """

    MAX_TURNS = 200       # draw if exceeded
    WIN_REWARD = 100.0
    LOSS_REWARD = -100.0
    DRAW_REWARD = -10.0

    # Shaped reward weights
    CAPTURE_REWARD = 8.0
    HP_DAMAGE_REWARD = 0.3
    KING_THREAT_REWARD = 2.0
    PAWN_ADVANCE_REWARD = 0.2
    ABILITY_USE_REWARD = 0.5
    PIECE_LOST_PENALTY = -6.0

    def __init__(self, agent_team: str = "fire"):
        self.agent_team = agent_team
        self.opponent_team = "water" if agent_team == "fire" else "fire"
        self.board: Optional[Board] = None
        self.done: bool = False
        self.info: dict = {}
        self._prev_piece_count = {"fire": 0, "water": 0}

    # ─── Gym interface ────────────────────────────────────────────────────

    def reset(self) -> np.ndarray:
        self.board = Board()
        self.done = False
        self.info = {}
        self._prev_piece_count = {
            "fire": len(self.board.pieces("fire")),
            "water": len(self.board.pieces("water"))
        }
        return self._obs()

    def step(self, action_idx: int) -> Tuple[np.ndarray, float, bool, dict]:
        """
        Apply agent action (by index), then apply opponent random action.
        Returns (obs, reward, done, info)
        """
        assert not self.done, "Environment is done. Call reset()."

        total_reward = 0.0

        # --- Agent turn ---
        legal = self.board.legal_actions(self.agent_team)
        if not legal:
            self.done = True
            return self._obs(), self.LOSS_REWARD, True, {"reason": "no_legal_moves"}

        action_idx = min(action_idx, len(legal) - 1)
        action = legal[action_idx]

        pre_enemy_count = len(self.board.pieces(self.opponent_team))
        pre_agent_count = len(self.board.pieces(self.agent_team))

        events = self.board.apply_action(action)
        total_reward += self._reward_from_events(events, action)

        post_enemy_count = len(self.board.pieces(self.opponent_team))
        post_agent_count = len(self.board.pieces(self.agent_team))

        # Piece capture rewards/penalties
        if post_enemy_count < pre_enemy_count:
            captured = pre_enemy_count - post_enemy_count
            total_reward += self.CAPTURE_REWARD * captured
        if post_agent_count < pre_agent_count:
            lost = pre_agent_count - post_agent_count
            total_reward += self.PIECE_LOST_PENALTY * lost

        self.board.end_turn()

        # Check terminal
        status = self.board.game_status()
        if status != GameStatus.ONGOING or self.board.turn_number >= self.MAX_TURNS:
            self.done = True
            return self._obs(), self._terminal_reward(status), True, {"status": status.value}

        # --- Opponent turn (random policy) ---
        opp_legal = self.board.legal_actions(self.opponent_team)
        if opp_legal:
            opp_action = opp_legal[np.random.randint(len(opp_legal))]
            opp_events = self.board.apply_action(opp_action)
            # Penalize agent for damage opponent dealt to agent's pieces
            for ev in opp_events:
                if ev.get("event") == "attack" and "damage" in ev:
                    total_reward -= ev["damage"] * 0.1

        self.board.end_turn()

        # Check terminal after opponent
        status = self.board.game_status()
        if status != GameStatus.ONGOING or self.board.turn_number >= self.MAX_TURNS:
            self.done = True
            return self._obs(), self._terminal_reward(status), True, {"status": status.value}

        return self._obs(), total_reward, False, {}

    def legal_action_count(self) -> int:
        return len(self.board.legal_actions(self.agent_team))

    def legal_actions(self) -> List[Action]:
        return self.board.legal_actions(self.agent_team)

    # ─── Internal helpers ─────────────────────────────────────────────────

    def _obs(self) -> np.ndarray:
        return np.array(self.board.to_state_vector(), dtype=np.float32)

    def _reward_from_events(self, events: list, action: Action) -> float:
        r = 0.0
        for ev in events:
            if ev["event"] == "attack":
                r += ev.get("damage", 0) * self.HP_DAMAGE_REWARD
            elif ev["event"] == "ability_hit":
                r += ev.get("damage", 0) * self.HP_DAMAGE_REWARD + self.ABILITY_USE_REWARD
            elif ev["event"] == "aoe_hit":
                r += ev.get("damage", 0) * self.HP_DAMAGE_REWARD * 0.5
            elif ev["event"] == "heal":
                r += ev.get("amount", 0) * 0.05
            elif ev["event"] == "status":
                r += 1.5   # inflicting a status condition
        # Pawn advance reward
        if action.action_type == ActionType.MOVE:
            from_r, _ = action.from_pos
            to_r, _ = action.to_pos
            piece = self.board.get(action.to_pos)
            if piece and piece.role == ChessRole.PAWN:
                advance = (from_r - to_r) if self.agent_team == "fire" else (to_r - from_r)
                r += advance * self.PAWN_ADVANCE_REWARD
        return r

    def _terminal_reward(self, status: GameStatus) -> float:
        if self.agent_team == "fire":
            if status == GameStatus.FIRE_WINS: return self.WIN_REWARD
            if status == GameStatus.WATER_WINS: return self.LOSS_REWARD
        else:
            if status == GameStatus.WATER_WINS: return self.WIN_REWARD
            if status == GameStatus.FIRE_WINS: return self.LOSS_REWARD
        if status == GameStatus.DRAW or self.board.turn_number >= self.MAX_TURNS:
            return self.DRAW_REWARD
        return 0.0

    def render(self):
        print(f"\n=== Turn {self.board.turn_number} | {self.board.turn.upper()} to move ===")
        print(self.board)
        print()


# ─── Simple Random Agent for baseline ────────────────────────────────────────

class RandomAgent:
    def select_action(self, env: PokemonChessEnv) -> int:
        n = env.legal_action_count()
        return np.random.randint(n) if n > 0 else 0


# ─── DQN Agent (lightweight, no torch dependency required) ───────────────────

class DQNAgent:
    """
    Minimal DQN implementation using numpy only.
    For serious training, swap this with a PyTorch/TF version.
    """

    def __init__(self, state_dim: int = 385, lr: float = 0.001,
                 gamma: float = 0.95, epsilon: float = 1.0,
                 epsilon_min: float = 0.05, epsilon_decay: float = 0.995):
        self.state_dim = state_dim
        self.lr = lr
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.replay_buffer: List[tuple] = []
        self.buffer_max = 10_000
        # Tiny linear Q-network weights (state_dim -> 128 -> 1)
        rng = np.random.default_rng(42)
        self.W1 = rng.normal(0, 0.1, (state_dim, 128)).astype(np.float32)
        self.W2 = rng.normal(0, 0.1, (128, 1)).astype(np.float32)

    def _forward(self, state: np.ndarray) -> float:
        h = np.tanh(state @ self.W1)
        return float(h @ self.W2)

    def select_action(self, env: PokemonChessEnv) -> int:
        legal = env.legal_actions()
        if not legal:
            return 0
        if np.random.rand() < self.epsilon:
            return np.random.randint(len(legal))
        # Greedy: score each legal action
        scores = []
        for i, action in enumerate(legal):
            sim_board = env.board.clone()
            sim_board.apply_action(action)
            state = np.array(sim_board.to_state_vector(), dtype=np.float32)
            scores.append(self._forward(state))
        return int(np.argmax(scores))

    def store(self, state, action, reward, next_state, done):
        if len(self.replay_buffer) >= self.buffer_max:
            self.replay_buffer.pop(0)
        self.replay_buffer.append((state, action, reward, next_state, done))

    def train_step(self, batch_size: int = 32):
        if len(self.replay_buffer) < batch_size:
            return
        indices = np.random.choice(len(self.replay_buffer), batch_size, replace=False)
        for idx in indices:
            state, action, reward, next_state, done = self.replay_buffer[idx]
            target = reward if done else reward + self.gamma * self._forward(next_state)
            pred = self._forward(state)
            error = target - pred
            # Backprop (manual gradient)
            h = np.tanh(state @ self.W1)
            dW2 = h.reshape(-1, 1) * error * self.lr
            dh = error * self.W2.flatten() * (1 - h ** 2)
            dW1 = np.outer(state, dh) * self.lr
            self.W1 += dW1
            self.W2 += dW2.reshape(-1, 1)
        # Decay epsilon
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def save(self, path: str):
        np.savez(path, W1=self.W1, W2=self.W2, epsilon=np.array([self.epsilon]))

    def load(self, path: str):
        data = np.load(path)
        self.W1 = data["W1"]
        self.W2 = data["W2"]
        self.epsilon = float(data["epsilon"][0])