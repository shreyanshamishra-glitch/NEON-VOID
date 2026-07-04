import math
import random

import pygame

from game.constants import (
    BULLET_SPEED,
    NEON_CYAN,
    NEON_GREEN,
    NEON_MAGENTA,
    NEON_ORANGE,
    NEON_PURPLE,
    NEON_YELLOW,
    PLAYER_FIRE_COOLDOWN,
    PLAYER_MAX_HEALTH,
    PLAYER_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
)


class Bullet:
    __slots__ = ("x", "y", "speed", "damage", "color", "radius", "from_player")

    def __init__(self, x, y, *, from_player=True, speed=BULLET_SPEED, damage=1, color=NEON_CYAN):
        self.x = x
        self.y = y
        self.speed = speed if from_player else -speed * 0.65
        self.damage = damage
        self.color = color
        self.radius = 4 if from_player else 5
        self.from_player = from_player

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)

    def update(self):
        self.y -= self.speed

    def draw(self, surface):
        glow = pygame.Surface((self.radius * 6, self.radius * 6), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 60), (self.radius * 3, self.radius * 3), self.radius * 3)
        surface.blit(glow, (int(self.x - self.radius * 3), int(self.y - self.radius * 3)))
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)


class Player:
    WIDTH = 44
    HEIGHT = 36

    def __init__(self):
        self.reset()

    def reset(self):
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT - 70
        self.health = PLAYER_MAX_HEALTH
        self.fire_timer = 0.0
        self.shield_timer = 0.0
        self.rapid_fire_timer = 0.0
        self.multi_shot_timer = 0.0
        self.invincible_timer = 0.0

    def update(self, dt, keys):
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += PLAYER_SPEED
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y -= PLAYER_SPEED * 0.6
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y += PLAYER_SPEED * 0.6

        self.x = max(self.WIDTH, min(SCREEN_WIDTH - self.WIDTH, self.x + dx))
        self.y = max(SCREEN_HEIGHT // 2, min(SCREEN_HEIGHT - 40, self.y))

        self.fire_timer = max(0.0, self.fire_timer - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        self.rapid_fire_timer = max(0.0, self.rapid_fire_timer - dt)
        self.multi_shot_timer = max(0.0, self.multi_shot_timer - dt)
        self.invincible_timer = max(0.0, self.invincible_timer - dt)

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.WIDTH // 2), int(self.y - self.HEIGHT // 2), self.WIDTH, self.HEIGHT)

    def can_fire(self):
        return self.fire_timer <= 0

    def fire(self):
        cooldown = PLAYER_FIRE_COOLDOWN * (0.45 if self.rapid_fire_timer > 0 else 1.0)
        self.fire_timer = cooldown
        bullets = [Bullet(self.x, self.y - 18, color=NEON_CYAN)]
        if self.multi_shot_timer > 0:
            bullets.extend(
                [
                    Bullet(self.x - 14, self.y - 10, color=NEON_GREEN),
                    Bullet(self.x + 14, self.y - 10, color=NEON_GREEN),
                ]
            )
        return bullets

    def hit(self):
        if self.shield_timer > 0 or self.invincible_timer > 0:
            return False
        self.health -= 1
        self.invincible_timer = 1.2
        return True

    def apply_powerup(self, kind):
        if kind == "shield":
            self.shield_timer = 8.0
        elif kind == "rapid":
            self.rapid_fire_timer = 10.0
        elif kind == "multi":
            self.multi_shot_timer = 10.0
        elif kind == "health":
            self.health = min(PLAYER_MAX_HEALTH, self.health + 1)

    def draw(self, surface, tick):
        pulse = 0.5 + 0.5 * math.sin(tick * 0.08)
        body_color = NEON_CYAN if self.invincible_timer <= 0 or int(tick * 0.2) % 2 == 0 else WHITE
        points = [
            (self.x, self.y - 20),
            (self.x - 22, self.y + 16),
            (self.x, self.y + 8),
            (self.x + 22, self.y + 16),
        ]
        glow = pygame.Surface((80, 80), pygame.SRCALPHA)
        pygame.draw.polygon(glow, (*NEON_CYAN, int(40 + 30 * pulse)), [(p[0] - self.x + 40, p[1] - self.y + 40) for p in points])
        surface.blit(glow, (int(self.x - 40), int(self.y - 40)))
        pygame.draw.polygon(surface, body_color, points, 0)
        pygame.draw.polygon(surface, WHITE, points, 2)
        engine_y = self.y + 14 + int(4 * pulse)
        pygame.draw.line(surface, NEON_ORANGE, (self.x - 8, self.y + 12), (self.x - 8, engine_y), 3)
        pygame.draw.line(surface, NEON_ORANGE, (self.x + 8, self.y + 12), (self.x + 8, engine_y), 3)

        if self.shield_timer > 0:
            radius = 34 + int(3 * pulse)
            pygame.draw.circle(surface, NEON_PURPLE, (int(self.x), int(self.y)), radius, 2)
