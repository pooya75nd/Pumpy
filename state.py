"""
État partagé entre le moniteur de wallets et le bot Telegram.
Persisté dans state.json pour survivre à un redémarrage.
"""
import json
import os
from dataclasses import dataclass, field, asdict
from threading import Lock

import config


@dataclass
class BotState:
    paused: bool = True  # démarre en pause par sécurité, /resume pour activer
    target_wallets: list = field(default_factory=list)
    position_mode: str = config.DEFAULT_POSITION_MODE
    position_value: float = config.DEFAULT_POSITION_VALUE
    slippage_percent: float = config.DEFAULT_SLIPPAGE_PERCENT
    daily_loss_limit_sol: float | None = None   # None = pas de limite
    sol_spent_today: float = 0.0
    trades_copied_total: int = 0


class StateStore:
    def __init__(self, path: str = config.STATE_FILE):
        self.path = path
        self.lock = Lock()
        self.state = self._load()

    def _load(self) -> BotState:
        if os.path.exists(self.path):
            with open(self.path, "r") as f:
                data = json.load(f)
            return BotState(**data)
        return BotState()

    def save(self):
        with self.lock:
            with open(self.path, "w") as f:
                json.dump(asdict(self.state), f, indent=2)

    # --- helpers utilisés par le bot Telegram ---
    def add_wallet(self, address: str) -> bool:
        with self.lock:
            if address in self.state.target_wallets:
                return False
            self.state.target_wallets.append(address)
        self.save()
        return True

    def remove_wallet(self, address: str) -> bool:
        with self.lock:
            if address not in self.state.target_wallets:
                return False
            self.state.target_wallets.remove(address)
        self.save()
        return True

    def set_pause(self, paused: bool):
        with self.lock:
            self.state.paused = paused
        self.save()

    def set_position(self, mode: str, value: float):
        with self.lock:
            self.state.position_mode = mode
            self.state.position_value = value
        self.save()

    def set_daily_loss_limit(self, limit_sol: float | None):
        with self.lock:
            self.state.daily_loss_limit_sol = limit_sol
        self.save()

    def record_spend(self, sol_amount: float):
        with self.lock:
            self.state.sol_spent_today += sol_amount
            self.state.trades_copied_total += 1
        self.save()

    def reset_daily_spend(self):
        with self.lock:
            self.state.sol_spent_today = 0.0
        self.save()

    def loss_limit_reached(self) -> bool:
        limit = self.state.daily_loss_limit_sol
        if limit is None:
            return False
        return self.state.sol_spent_today >= limit


store = StateStore()
