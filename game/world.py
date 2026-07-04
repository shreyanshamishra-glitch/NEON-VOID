import math
import random

import pygame

from game.constants import NEON_CYAN, NEON_GREEN, NEON_MAGENTA, NEON_ORANGE, NEON_RED, NEON_YELLOW, SCREEN_WIDTH
from game.entities import Bullet


ENEMY_TYPES = {
    "scout": {"health": 1, "speed": 1.8, "score": 100, "color": NEON_CYAN, "radius": 14, "fire_rate": 0.0},
    "drone": {"health": 2, "speed": 1.2, "score": 180, "color": NEON_MAGENTA, "radius": 18, "fire_rate": 0.012},
    "striker": {"health": 3, "speed": 2.4, "score": 260, "color": NEON_ORANGE, "radius": 16, "fire_rate": 0.018},
    "titan": {"health": 12, "speed": 0.7, "score": 800, "color": NEON_RED, "radius": 34, "fire_rate": 0.025},
    "boss": {"health": 40, "speed": 0.5, "score": 3000, "color": NEON_YELLOW, "radius": 48, "fire_rate": 0.035},
}


class Enemy:
    __slots__ = (
        "kind",
        "x",
        "y",
        "health",
        "max_health",
        "speed",
        "score",
        "color",
        "radius",
        "fire_rate",
        "fire_timer",
        "move_phase",
        "move_amp",
    )

    def __init__(self, kind, x, y, *, speed_mult=1.0, health_mult=1.0):
        stats = ENEMY_TYPES[kind]
        self.kind = kind
        self.x = x
        self.y = y
        self.max_health = max(1, int(stats["health"] * health_mult))
        self.health = self.max_health
        self.speed = stats["speed"] * speed_mult
        self.score = stats["score"]
        self.color = stats["color"]
        self.radius = stats["radius"]
        self.fire_rate = stats["fire_rate"]
        self.fire_timer = random.uniform(0.5, 2.0)
        self.move_phase = random.uniform(0, math.tau)
        self.move_amp = random.uniform(20, 60)

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)

    def update(self, dt, tick, bullets_out):
        self.move_phase += dt * 2.2
        self.x += math.sin(self.move_phase) * self.speed * 0.35
        self.x = max(self.radius, min(SCREEN_WIDTH - self.radius, self.x))
        self.y += self.speed * dt * 35

        if self.fire_rate > 0:
            self.fire_timer -= dt
            if self.fire_timer <= 0:
                bullets_out.append(
                    Bullet(self.x, self.y + self.radius, from_player=False, color=self.color, damage=1)
                )
                self.fire_timer = random.uniform(1.0, 2.5) / max(self.fire_rate * 40, 0.1)

    def take_damage(self, amount):
        self.health -= amount
        return self.health <= 0

    def draw(self, surface, tick):
        pulse = 0.5 + 0.5 * math.sin(tick * 0.06 + self.move_phase)
        glow_r = int(self.radius * (1.4 + 0.2 * pulse))
        glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 50), (glow_r, glow_r), glow_r)
        surface.blit(glow, (int(self.x - glow_r), int(self.y - glow_r)))

        if self.kind in ("titan", "boss"):
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius, 3)
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius - 8, 2)
            for angle in range(0, 360, 45):
                rad = math.radians(angle + tick * 2)
                ex = self.x + math.cos(rad) * (self.radius + 6)
                ey = self.y + math.sin(rad) * (self.radius + 6)
                pygame.draw.line(surface, self.color, (self.x, self.y), (ex, ey), 2)
        else:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
            pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), self.radius, 2)

        if self.max_health > 1:
            bar_w = self.radius * 2
            ratio = self.health / self.max_health
            bx = int(self.x - bar_w // 2)
            by = int(self.y - self.radius - 12)
            pygame.draw.rect(surface, (40, 40, 60), (bx, by, bar_w, 5))
            pygame.draw.rect(surface, NEON_GREEN, (bx, by, int(bar_w * ratio), 5))


class PowerUp:
    __slots__ = ("kind", "x", "y", "speed", "color")

    COLORS = {
        "shield": (160, 80, 255),
        "rapid": (255, 140, 40),
        "multi": (57, 255, 120),
        "health": (255, 60, 90),
    }

    def __init__(self, kind, x, y):
        self.kind = kind
        self.x = x
        self.y = y
        self.speed = 1.5
        self.color = self.COLORS[kind]

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 14), int(self.y - 14), 28, 28)

    def update(self, dt):
        self.y += self.speed * dt * 40

    def draw(self, surface, tick):
        pulse = int(3 * math.sin(tick * 0.1))
        pygame.draw.rect(surface, self.color, (int(self.x - 12 - pulse), int(self.y - 12 - pulse), 24 + pulse * 2, 24 + pulse * 2), 2)
        label = self.kind[0].upper()
        font = pygame.font.SysFont("consolas", 16, bold=True)
        text = font.render(label, True, self.color)
        surface.blit(text, text.get_rect(center=(int(self.x), int(self.y))))


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "color", "size")

    def __init__(self, x, y, color):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 5.5)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = random.uniform(0.3, 0.9)
        self.color = color
        self.size = random.randint(2, 5)

    def update(self, dt):
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.life -= dt

    def draw(self, surface):
        alpha = max(0, min(255, int(255 * (self.life / 0.9))))
        if alpha <= 0:
            return
        s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color[:3], alpha), (self.size, self.size), self.size)
        surface.blit(s, (int(self.x - self.size), int(self.y - self.size)))


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def burst(self, x, y, color, count=16):
        for _ in range(count):
            self.particles.append(Particle(x, y, color))

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)
