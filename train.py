"""
Pokemon Chess - RL Training Script
Run: python train.py --episodes 1000 --agent fire
"""

import argparse
import os
import sys
import json
import time
import numpy as np
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.rl.environment import PokemonChessEnv, DQNAgent, RandomAgent


def train(
    agent_team: str = "fire",
    episodes: int = 500,
    save_path: str = "saves/dqn_agent.npz",
    log_path: str = "saves/training_log.json",
    render_every: int = 50,
):
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    env = PokemonChessEnv(agent_team=agent_team)
    agent = DQNAgent(state_dim=385)
    opponent = RandomAgent()

    rewards_history = deque(maxlen=50)
    win_history = deque(maxlen=50)
    logs = []

    print(f"🔥 Training DQN Agent as [{agent_team.upper()}] team")
    print(f"   Episodes: {episodes} | Epsilon start: {agent.epsilon:.2f}")
    print("=" * 60)

    for ep in range(1, episodes + 1):
        state = env.reset()
        ep_reward = 0.0
        ep_len = 0
        result = "?"

        while not env.done:
            action_idx = agent.select_action(env)
            next_state, reward, done, info = env.step(action_idx)
            agent.store(state, action_idx, reward, next_state, done)
            agent.train_step(batch_size=32)
            state = next_state
            ep_reward += reward
            ep_len += 1

            if ep % render_every == 0 and ep_len == 1:
                env.render()

        status = info.get("status", "unknown")
        won = (agent_team == "fire" and status == "fire_wins") or \
              (agent_team == "water" and status == "water_wins")
        result = "WIN" if won else ("DRAW" if "draw" in status or "turn" in status else "LOSS")

        rewards_history.append(ep_reward)
        win_history.append(1 if won else 0)

        log_entry = {
            "episode": ep,
            "reward": round(ep_reward, 2),
            "length": ep_len,
            "result": result,
            "epsilon": round(agent.epsilon, 4),
            "win_rate_50": round(float(np.mean(win_history)), 3)
        }
        logs.append(log_entry)

        if ep % 10 == 0:
            avg_r = np.mean(rewards_history)
            win_rate = np.mean(win_history)
            print(f"Ep {ep:4d}/{episodes} | "
                  f"Avg Reward: {avg_r:7.2f} | "
                  f"Win Rate (50): {win_rate:.1%} | "
                  f"ε: {agent.epsilon:.3f} | "
                  f"Last: {result}")

        if ep % 100 == 0:
            agent.save(save_path)
            with open(log_path, "w") as f:
                json.dump(logs, f, indent=2)
            print(f"  💾 Saved agent to {save_path}")

    agent.save(save_path)
    with open(log_path, "w") as f:
        json.dump(logs, f, indent=2)

    print("\n" + "=" * 60)
    print(f"✅ Training complete!")
    print(f"   Final Win Rate (last 50): {np.mean(win_history):.1%}")
    print(f"   Agent saved: {save_path}")
    print(f"   Log saved:   {log_path}")


def evaluate(agent_path: str, episodes: int = 20, agent_team: str = "fire"):
    env = PokemonChessEnv(agent_team=agent_team)
    agent = DQNAgent(state_dim=385, epsilon=0.0)
    agent.load(agent_path)
    wins = losses = draws = 0

    print(f"\n🎯 Evaluating agent [{agent_team}] over {episodes} games...")
    for ep in range(episodes):
        state = env.reset()
        while not env.done:
            action_idx = agent.select_action(env)
            state, _, done, info = env.step(action_idx)
        status = info.get("status", "")
        if (agent_team == "fire" and "fire_wins" in status) or \
           (agent_team == "water" and "water_wins" in status):
            wins += 1
        elif "draw" in status or "turn" in status:
            draws += 1
        else:
            losses += 1
        env.render()

    total = wins + losses + draws
    print(f"\n Results: {wins}W / {losses}L / {draws}D")
    print(f" Win rate: {wins/total:.1%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pokemon Chess RL Trainer")
    parser.add_argument("--mode", choices=["train", "eval"], default="train")
    parser.add_argument("--episodes", type=int, default=500)
    parser.add_argument("--agent", choices=["fire", "water"], default="fire")
    parser.add_argument("--save", default="saves/dqn_agent.npz")
    parser.add_argument("--log", default="saves/training_log.json")
    parser.add_argument("--render-every", type=int, default=50)
    args = parser.parse_args()

    if args.mode == "train":
        train(
            agent_team=args.agent,
            episodes=args.episodes,
            save_path=args.save,
            log_path=args.log,
            render_every=args.render_every,
        )
    else:
        evaluate(agent_path=args.save, episodes=args.episodes, agent_team=args.agent)