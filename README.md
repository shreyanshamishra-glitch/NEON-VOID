# NEON VOID

A futuristic 2D arcade shooter built with Python and Pygame. Clear neon sectors wave by wave, collect coins, unlock levels, and expand the game with simple JSON level files.

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

**Python 3.14:** Standard `pygame` does not ship wheels for 3.14 yet. This project uses **`pygame-ce`** (Community Edition) instead — it installs as `pygame` and works the same in code.

If install still fails, use Python 3.12:

```bash
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
```

## Controls

| Key | Action |
|-----|--------|
| Arrow keys / WASD | Move ship |
| Space | Fire (hold for rapid when powered up) |
| Enter | Confirm / start level |
| Esc | Pause / back to menu |
| R | Retry after game over |
| C | Continue (uses a continue token) |

## Project Structure

```
Space-Invaders/
├── main.py                 # Run this
├── requirements.txt
├── save_data.json          # Auto-created player progress
├── levels/
│   └── levels.json         # All level definitions — add levels here
└── game/
    ├── engine.py           # Game loop, menus, states
    ├── level_manager.py    # Loads & spawns levels from JSON
    ├── save_manager.py     # Coins, unlocks, monetization hooks
    ├── entities.py         # Player, bullets
    ├── world.py            # Enemies, power-ups, particles
    └── constants.py        # Screen size, colors, tuning
```

## Adding a New Level (Easy)

Open `levels/levels.json` and append an object to the `"levels"` array:

```json
{
  "id": 7,
  "name": "Quantum Rift",
  "description": "Short tagline shown in level select.",
  "enemy_speed_mult": 1.2,
  "enemy_health_mult": 1.1,
  "star_count": 150,
  "accent_color": [57, 255, 120],
  "reward_coins": 60,
  "premium": false,
  "boss": false,
  "waves": [
    {
      "delay": 0.5,
      "enemies": [
        { "type": "scout", "count": 5, "pattern": "line", "offset_y": 70 }
      ]
    },
    {
      "delay": 1.5,
      "enemies": [
        { "type": "striker", "count": 4, "pattern": "v_formation", "offset_y": 80 },
        { "type": "titan", "count": 1, "pattern": "line", "offset_y": 160 }
      ]
    }
  ]
}
```

### Enemy types

| Type | Role |
|------|------|
| `scout` | Fast, weak, no shooting |
| `drone` | Medium, shoots occasionally |
| `striker` | Fast shooter |
| `titan` | Tank, high HP |
| `boss` | Final wave boss |

### Spawn patterns

| Pattern | Shape |
|---------|--------|
| `line` | Horizontal row |
| `grid` | Grid formation |
| `v_formation` | V shape |
| `diamond` | Diamond cluster |
| `random` | Scattered (default fallback) |

Set `"premium": true` to gate a level behind the premium unlock (see monetization below).

No code changes are required to add levels — only edit JSON and restart the game.

---

## Monetization Plan

This architecture is designed so you can ship free content first and layer revenue later.

### Phase 1 — Core loop (now)

- **5 free sectors** with increasing difficulty and a boss on level 5
- **Coins** earned per level clear (saved in `save_data.json`)
- **Continue tokens** — player gets 1 free continue; hook ready for “watch ad to continue”
- **Premium flag** on level 6+ (`premium: true` in JSON)

### Phase 2 — Mobile / web wrapper

| Platform | Tool | Notes |
|----------|------|-------|
| Android | [Buildozer](https://github.com/kivy/buildozer) or port to Godot later | Wrap Pygame or rebuild UI in Kivy |
| Web | [Pygbag](https://pygame-web.github.io/) | Pygame → WebAssembly for itch.io |
| Desktop | PyInstaller | Steam / itch.io desktop build |

### Phase 3 — Revenue streams

1. **Level packs (IAP)** — Group JSON levels into packs (e.g. “Dark Sector Pack”, levels 6–10). Gate with `save_manager.premium_unlocked` or per-pack flags.
2. **Rewarded ads** — On game over, offer `C` continue after watching an ad (integrate AdMob / Unity Ads in the wrapper).
3. **Remove ads** — One-time purchase sets a flag in save data.
4. **Cosmetic ships** — Swap player draw colors/shapes based on `equipped_ship` in save data (no gameplay pay-to-win).
5. **Coin shop** — Spend coins on continues, shields, or cosmetics; optional real-money coin packs.

### Phase 4 — Live ops

- Ship new levels by updating `levels.json` only
- Weekly “featured sector” with bonus coin multiplier
- Leaderboards per level using `high_scores` in save data (sync to Firebase/Play Games later)

### Demo keys in-game

- **P** on main menu — toggles premium unlock (for testing level 6)

---

## What Changed from Space Invaders

The old single-screen invaders clone was replaced with:

- Neon procedural graphics (no external image assets required)
- Wave-based levels driven by JSON
- Power-ups: shield, rapid fire, multi-shot, health
- Save system for coins, unlocks, and high scores
- Menu → level select → play → complete / game over flow

## License

MIT — customize, ship, and monetize as you like.
