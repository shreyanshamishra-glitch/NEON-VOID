import json
import math
import random

import pygame

from game.constants import (
    BG_DARK,
    BG_MID,
    GRAY,
    NEON_CYAN,
    NEON_GREEN,
    NEON_MAGENTA,
    NEON_YELLOW,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
)
from game.entities import Bullet, Player
from game.level_manager import LevelManager
from game.save_manager import SaveManager
from game.world import Enemy, ParticleSystem, PowerUp


class StarField:
    def __init__(self, count=120):
        self.stars = [
            {
                "x": random.randint(0, SCREEN_WIDTH),
                "y": random.randint(0, SCREEN_HEIGHT),
                "speed": random.uniform(0.2, 1.8),
                "size": random.choice([1, 1, 2]),
                "brightness": random.randint(120, 255),
            }
            for _ in range(count)
        ]

    def set_count(self, count):
        while len(self.stars) < count:
            self.stars.append(
                {
                    "x": random.randint(0, SCREEN_WIDTH),
                    "y": random.randint(0, SCREEN_HEIGHT),
                    "speed": random.uniform(0.2, 1.8),
                    "size": random.choice([1, 1, 2]),
                    "brightness": random.randint(120, 255),
                }
            )
        self.stars = self.stars[:count]

    def update(self, dt):
        for star in self.stars:
            star["y"] += star["speed"] * dt * 40
            if star["y"] > SCREEN_HEIGHT:
                star["y"] = 0
                star["x"] = random.randint(0, SCREEN_WIDTH)

    def draw(self, surface, accent):
        for star in self.stars:
            color = (
                min(255, accent[0] // 4 + star["brightness"] // 2),
                min(255, accent[1] // 4 + star["brightness"] // 2),
                min(255, accent[2] // 4 + star["brightness"] // 2),
            )
            pygame.draw.circle(surface, color, (int(star["x"]), int(star["y"])), star["size"])


class NeonVoidGame:
    STATE_MENU = "menu"
    STATE_LEVEL_SELECT = "level_select"
    STATE_PLAYING = "playing"
    STATE_PAUSED = "paused"
    STATE_LEVEL_COMPLETE = "level_complete"
    STATE_GAME_OVER = "game_over"

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("NEON VOID — Futuristic Arcade Shooter")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 22)
        self.font_lg = pygame.font.SysFont("consolas", 42, bold=True)
        self.font_sm = pygame.font.SysFont("consolas", 16)

        self.level_manager = LevelManager()
        self.save = SaveManager()
        self.state = self.STATE_MENU
        self.running = True
        self.tick = 0

        self.player = Player()
        self.enemies: list[Enemy] = []
        self.player_bullets: list[Bullet] = []
        self.enemy_bullets: list[Bullet] = []
        self.powerups: list[PowerUp] = []
        self.particles = ParticleSystem()
        self.stars = StarField()

        self.current_level_id = 1
        self.current_level = None
        self.wave_index = 0
        self.wave_timer = 0.0
        self.wave_spawning = False
        self.level_score = 0
        self.session_coins = 0
        self.selected_level_index = 0

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self.tick += 1
            self._handle_events()
            self._update(dt)
            self._draw()
        pygame.quit()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if self.state == self.STATE_MENU:
                self._menu_events(event)
            elif self.state == self.STATE_LEVEL_SELECT:
                self._level_select_events(event)
            elif self.state == self.STATE_PLAYING:
                self._playing_events(event)
            elif self.state == self.STATE_PAUSED:
                self._paused_events(event)
            elif self.state == self.STATE_LEVEL_COMPLETE:
                self._level_complete_events(event)
            elif self.state == self.STATE_GAME_OVER:
                self._game_over_events(event)

    def _menu_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.state = self.STATE_LEVEL_SELECT
            elif event.key == pygame.K_p:
                self.save.unlock_premium()
            elif event.key == pygame.K_ESCAPE:
                self.running = False

    def _level_select_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected_level_index = max(0, self.selected_level_index - 1)
            elif event.key == pygame.K_DOWN:
                self.selected_level_index = min(self.level_manager.level_count() - 1, self.selected_level_index + 1)
            elif event.key == pygame.K_RETURN:
                level = self.level_manager.levels[self.selected_level_index]
                if self.save.can_play_level(level.id, level.premium):
                    self.start_level(level.id)
            elif event.key == pygame.K_ESCAPE:
                self.state = self.STATE_MENU

    def _playing_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = self.STATE_PAUSED
            elif event.key == pygame.K_SPACE:
                if self.player.can_fire():
                    self.player_bullets.extend(self.player.fire())

    def _paused_events(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = self.STATE_PLAYING

    def _level_complete_events(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
            next_id = self.current_level_id + 1
            if self.level_manager.get_level(next_id) and self.save.can_play_level(
                next_id, self.level_manager.get_level(next_id).premium
            ):
                self.start_level(next_id)
            else:
                self.state = self.STATE_LEVEL_SELECT

    def _game_over_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.start_level(self.current_level_id)
            elif event.key == pygame.K_c:
                if self.save.use_continue_token():
                    self.player.health = 1
                    self.player.invincible_timer = 2.0
                    self.enemy_bullets.clear()
                    self.state = self.STATE_PLAYING
            elif event.key == pygame.K_ESCAPE:
                self.state = self.STATE_LEVEL_SELECT

    def start_level(self, level_id: int):
        level = self.level_manager.get_level(level_id)
        if not level:
            return
        if not self.save.can_play_level(level_id, level.premium):
            return

        self.current_level_id = level_id
        self.current_level = level
        self.wave_index = 0
        self.wave_timer = level.waves[0].delay if level.waves else 0.0
        self.wave_spawning = bool(level.waves)
        self.level_score = 0
        self.session_coins = 0

        self.player.reset()
        self.enemies.clear()
        self.player_bullets.clear()
        self.enemy_bullets.clear()
        self.powerups.clear()
        self.particles = ParticleSystem()
        self.stars.set_count(level.star_count)
        self.state = self.STATE_PLAYING

    def _spawn_next_wave(self):
        if not self.current_level:
            return
        if self.wave_index >= len(self.current_level.waves):
            self.wave_spawning = False
            return
        wave = self.current_level.waves[self.wave_index]
        self.enemies.extend(self.level_manager.spawn_wave_enemies(wave, self.current_level))
        self.wave_index += 1
        if self.wave_index < len(self.current_level.waves):
            self.wave_timer = self.current_level.waves[self.wave_index].delay
            self.wave_spawning = True
        else:
            self.wave_spawning = False

    def _maybe_drop_powerup(self, x, y):
        if random.random() < 0.18:
            kind = random.choice(["shield", "rapid", "multi", "health"])
            self.powerups.append(PowerUp(kind, x, y))

    def _update(self, dt):
        if self.state != self.STATE_PLAYING:
            accent = self.current_level.accent_color if self.current_level else [0, 255, 255]
            self.stars.update(dt)
            return

        keys = pygame.key.get_pressed()
        if keys[pygame.K_SPACE] and self.player.can_fire():
            self.player_bullets.extend(self.player.fire())

        self.player.update(dt, keys)
        self.stars.update(dt)
        self.particles.update(dt)

        if self.wave_spawning:
            self.wave_timer -= dt
            if self.wave_timer <= 0:
                self._spawn_next_wave()

        for bullet in self.player_bullets:
            bullet.update()
        self.player_bullets = [b for b in self.player_bullets if b.y > -20]

        for enemy in self.enemies:
            enemy.update(dt, self.tick, self.enemy_bullets)
        self.enemies = [e for e in self.enemies if e.y < SCREEN_HEIGHT + 60]

        for bullet in self.enemy_bullets:
            bullet.update()
        self.enemy_bullets = [b for b in self.enemy_bullets if b.y < SCREEN_HEIGHT + 20]

        for powerup in self.powerups:
            powerup.update(dt)
        self.powerups = [p for p in self.powerups if p.y < SCREEN_HEIGHT + 30]

        self._check_collisions()

        if self.player.health <= 0:
            self.state = self.STATE_GAME_OVER
        elif not self.enemies and not self.wave_spawning:
            coins = self.current_level.reward_coins
            self.session_coins += coins
            self.save.complete_level(self.current_level_id, self.level_score, coins)
            self.state = self.STATE_LEVEL_COMPLETE

    def _check_collisions(self):
        for bullet in list(self.player_bullets):
            for enemy in list(self.enemies):
                if enemy.rect.colliderect(bullet.rect):
                    if bullet in self.player_bullets:
                        self.player_bullets.remove(bullet)
                    if enemy.take_damage(bullet.damage):
                        self.level_score += enemy.score
                        self.particles.burst(enemy.x, enemy.y, enemy.color, 22)
                        self.enemies.remove(enemy)
                        self._maybe_drop_powerup(enemy.x, enemy.y)
                    break

        if self.player.invincible_timer <= 0:
            for enemy in self.enemies:
                if enemy.rect.colliderect(self.player.rect):
                    if self.player.hit():
                        self.particles.burst(self.player.x, self.player.y, NEON_MAGENTA, 20)
                    break

            for bullet in self.enemy_bullets:
                if bullet.rect.colliderect(self.player.rect):
                    self.enemy_bullets.remove(bullet)
                    if self.player.hit():
                        self.particles.burst(self.player.x, self.player.y, NEON_CYAN, 16)
                    break

        for powerup in list(self.powerups):
            if powerup.rect.colliderect(self.player.rect):
                self.player.apply_powerup(powerup.kind)
                self.powerups.remove(powerup)
                self.particles.burst(powerup.x, powerup.y, powerup.color, 12)

    def _draw_background(self, accent):
        self.screen.fill(BG_DARK)
        for y in range(0, SCREEN_HEIGHT, 40):
            shade = BG_MID if (y // 40) % 2 == 0 else (12, 8, 32)
            pygame.draw.line(self.screen, shade, (0, y), (SCREEN_WIDTH, y), 1)
        self.stars.draw(self.screen, accent)
        pygame.draw.line(self.screen, (*accent[:3],), (0, SCREEN_HEIGHT - 48), (SCREEN_WIDTH, SCREEN_HEIGHT - 48), 1)

    def _draw(self):
        accent = self.current_level.accent_color if self.current_level else [0, 255, 255]

        if self.state == self.STATE_MENU:
            self._draw_menu()
        elif self.state == self.STATE_LEVEL_SELECT:
            self._draw_level_select()
        elif self.state in (self.STATE_PLAYING, self.STATE_PAUSED):
            self._draw_background(accent)
            for enemy in self.enemies:
                enemy.draw(self.screen, self.tick)
            for bullet in self.player_bullets + self.enemy_bullets:
                bullet.draw(self.screen)
            for powerup in self.powerups:
                powerup.draw(self.screen, self.tick)
            self.player.draw(self.screen, self.tick)
            self.particles.draw(self.screen)
            self._draw_hud()
            if self.state == self.STATE_PAUSED:
                self._draw_overlay("PAUSED", "ESC to resume")
        elif self.state == self.STATE_LEVEL_COMPLETE:
            self._draw_background(accent)
            self._draw_overlay("SECTOR CLEARED", f"+{self.session_coins} coins — ENTER for next")
        elif self.state == self.STATE_GAME_OVER:
            self._draw_background(accent)
            self._draw_overlay(
                "CRITICAL FAILURE",
                f"R retry | C continue ({self.save.data.get('continue_tokens', 0)}) | ESC menu",
            )

        pygame.display.flip()

    def _draw_menu(self):
        self._draw_background([0, 255, 255])
        title = self.font_lg.render("NEON VOID", True, NEON_CYAN)
        sub = self.font.render("Futuristic Sector Defense", True, GRAY)
        prompt = self.font.render("ENTER — Select Level   |   P — Demo Premium Unlock", True, WHITE)
        coins = self.font_sm.render(f"Coins: {self.save.coins}", True, NEON_YELLOW)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 180)))
        self.screen.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, 240)))
        self.screen.blit(prompt, prompt.get_rect(center=(SCREEN_WIDTH // 2, 420)))
        self.screen.blit(coins, (20, SCREEN_HEIGHT - 36))

    def _draw_level_select(self):
        self._draw_background([160, 80, 255])
        title = self.font_lg.render("SELECT SECTOR", True, NEON_MAGENTA)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 60)))

        for i, level in enumerate(self.level_manager.levels):
            locked = not self.save.can_play_level(level.id, level.premium)
            selected = i == self.selected_level_index
            color = GRAY if locked else (NEON_YELLOW if selected else WHITE)
            prefix = "▸ " if selected else "  "
            tag = ""
            if level.premium:
                tag = " [PREMIUM]"
            if locked:
                tag = " [LOCKED]"
            line = f"{prefix}L{level.id:02d} {level.name}{tag}"
            text = self.font.render(line, True, color)
            self.screen.blit(text, (SCREEN_WIDTH // 2 - 220, 130 + i * 42))
            if selected and not locked:
                desc = self.font_sm.render(level.description, True, GRAY)
                self.screen.blit(desc, (SCREEN_WIDTH // 2 - 200, 130 + i * 42 + 26))

        hint = self.font_sm.render("UP/DOWN navigate — ENTER start — ESC back", True, GRAY)
        self.screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40)))

    def _draw_hud(self):
        if not self.current_level:
            return
        pygame.draw.rect(self.screen, (20, 16, 40), (0, 0, SCREEN_WIDTH, 36))
        info = self.font_sm.render(
            f"L{self.current_level.id} {self.current_level.name}  |  Score {self.level_score}  |  Coins {self.save.coins}",
            True,
            WHITE,
        )
        self.screen.blit(info, (12, 8))
        for i in range(self.player.health):
            pygame.draw.circle(self.screen, NEON_GREEN, (SCREEN_WIDTH - 30 - i * 22, 18), 8)

    def _draw_overlay(self, title, subtitle):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))
        t = self.font_lg.render(title, True, NEON_CYAN)
        s = self.font.render(subtitle, True, WHITE)
        self.screen.blit(t, t.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)))
        self.screen.blit(s, s.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30)))
