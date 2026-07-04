import json
import os

from game.constants import COIN_SAVE_FILE


DEFAULT_SAVE = {
    "coins": 0,
    "unlocked_level": 1,
    "premium_unlocked": False,
    "levels_completed": [],
    "high_scores": {},
    "continue_tokens": 1,
}


class SaveManager:
    def __init__(self, path=None):
        self.path = path or COIN_SAVE_FILE
        self.data = dict(DEFAULT_SAVE)
        self.load()

    def load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                loaded = json.load(f)
            self.data.update(loaded)
        except (json.JSONDecodeError, OSError):
            self.data = dict(DEFAULT_SAVE)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    @property
    def coins(self) -> int:
        return int(self.data.get("coins", 0))

    @coins.setter
    def coins(self, value: int):
        self.data["coins"] = max(0, int(value))

    @property
    def unlocked_level(self) -> int:
        return int(self.data.get("unlocked_level", 1))

    def unlock_level(self, level_id: int):
        if level_id > self.unlocked_level:
            self.data["unlocked_level"] = level_id
            self.save()

    def complete_level(self, level_id: int, score: int, coins_earned: int):
        completed = set(self.data.get("levels_completed", []))
        completed.add(level_id)
        self.data["levels_completed"] = sorted(completed)
        self.coins += coins_earned
        self.unlock_level(level_id + 1)
        high_scores = self.data.setdefault("high_scores", {})
        high_scores[str(level_id)] = max(int(high_scores.get(str(level_id), 0)), score)
        self.save()

    def can_play_level(self, level_id: int, level_premium: bool) -> bool:
        if level_id > self.unlocked_level:
            return False
        if level_premium and not self.data.get("premium_unlocked", False):
            return False
        return True

    def unlock_premium(self):
        self.data["premium_unlocked"] = True
        self.save()

    def use_continue_token(self) -> bool:
        tokens = int(self.data.get("continue_tokens", 0))
        if tokens <= 0:
            return False
        self.data["continue_tokens"] = tokens - 1
        self.save()
        return True

    def add_continue_token(self, count=1):
        self.data["continue_tokens"] = int(self.data.get("continue_tokens", 0)) + count
        self.save()
