import json
import math
import os
from dataclasses import dataclass, field
from typing import Any

from game.constants import SCREEN_WIDTH
from game.world import Enemy


@dataclass
class WaveConfig:
    enemies: list[dict[str, Any]]
    delay: float = 1.0


@dataclass
class LevelConfig:
    id: int
    name: str
    description: str
    waves: list[WaveConfig]
    enemy_speed_mult: float = 1.0
    enemy_health_mult: float = 1.0
    star_count: int = 120
    accent_color: list[int] = field(default_factory=lambda: [0, 255, 255])
    reward_coins: int = 25
    premium: bool = False
    boss: bool = False


class LevelManager:
    """Loads level definitions from JSON and spawns wave enemies."""

    def __init__(self, levels_path=None):
        if levels_path is None:
            levels_path = os.path.join(os.path.dirname(__file__), "..", "levels", "levels.json")
        self.levels_path = os.path.normpath(levels_path)
        self.levels: list[LevelConfig] = []
        self._load()

    def _load(self):
        with open(self.levels_path, encoding="utf-8") as f:
            data = json.load(f)

        self.levels = []
        for entry in data["levels"]:
            waves = [WaveConfig(enemies=w["enemies"], delay=w.get("delay", 1.0)) for w in entry["waves"]]
            self.levels.append(
                LevelConfig(
                    id=entry["id"],
                    name=entry["name"],
                    description=entry.get("description", ""),
                    waves=waves,
                    enemy_speed_mult=entry.get("enemy_speed_mult", 1.0),
                    enemy_health_mult=entry.get("enemy_health_mult", 1.0),
                    star_count=entry.get("star_count", 120),
                    accent_color=entry.get("accent_color", [0, 255, 255]),
                    reward_coins=entry.get("reward_coins", 25),
                    premium=entry.get("premium", False),
                    boss=entry.get("boss", False),
                )
            )

    def get_level(self, level_id: int) -> LevelConfig | None:
        for level in self.levels:
            if level.id == level_id:
                return level
        return None

    def level_count(self) -> int:
        return len(self.levels)

    @staticmethod
    def spawn_wave_enemies(wave: WaveConfig, level: LevelConfig) -> list[Enemy]:
        enemies = []
        for group in wave.enemies:
            kind = group["type"]
            count = group.get("count", 1)
            pattern = group.get("pattern", "line")
            positions = _pattern_positions(pattern, count, group.get("offset_y", 60))
            for x, y in positions:
                enemies.append(
                    Enemy(
                        kind,
                        x,
                        y,
                        speed_mult=level.enemy_speed_mult,
                        health_mult=level.enemy_health_mult,
                    )
                )
        return enemies


def _pattern_positions(pattern: str, count: int, offset_y: int) -> list[tuple[float, float]]:
    margin = 80
    usable = SCREEN_WIDTH - margin * 2

    if pattern == "line":
        if count == 1:
            xs = [SCREEN_WIDTH / 2]
        else:
            xs = [margin + usable * i / (count - 1) for i in range(count)]
        return [(x, offset_y) for x in xs]

    if pattern == "grid":
        cols = max(2, math.ceil(math.sqrt(count)))
        rows = math.ceil(count / cols)
        positions = []
        for i in range(count):
            col = i % cols
            row = i // cols
            x = margin + (usable / max(cols - 1, 1)) * col
            y = offset_y + row * 55
            positions.append((x, y))
        return positions

    if pattern == "v_formation":
        center = SCREEN_WIDTH / 2
        positions = [(center, offset_y)]
        step = 0
        while len(positions) < count:
            step += 1
            positions.append((center - step * 45, offset_y + step * 40))
            if len(positions) >= count:
                break
            positions.append((center + step * 45, offset_y + step * 40))
        return positions[:count]

    if pattern == "diamond":
        center = SCREEN_WIDTH / 2
        ring = [(center, offset_y)]
        if count > 1:
            ring.extend(
                [
                    (center - 70, offset_y + 50),
                    (center + 70, offset_y + 50),
                    (center, offset_y + 100),
                ]
            )
        extras = []
        idx = 0
        while len(ring) + len(extras) < count:
            extras.append((margin + idx * 55, offset_y + 30))
            idx += 1
        return (ring + extras)[:count]

    # random scatter
    import random

    return [(random.randint(margin, SCREEN_WIDTH - margin), random.randint(offset_y, offset_y + 120)) for _ in range(count)]
