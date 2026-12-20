"""Pygame GUI for the Adaptive Enemies game - playable version with plug-in support."""
from __future__ import annotations

import os
import sys
import random
import time
import math
from dataclasses import dataclass
from typing import Tuple, Optional, List, Dict

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from game.grid import Grid, Position
from game.engine import Game
from game.levels import get_archetype_for_level, get_map_size_for_level, get_num_levels

# Import constants from gui_constants
from gui.constants import (
    TILE, PANEL_W, TIMELINE_H,
    COL_WALL, COL_FLOOR, COL_START, COL_VAULT, COL_EXIT,
    COL_PLAYER, COL_ENEMY_PATROL, COL_ENEMY_CHASE, COL_ENEMY_FLANK, COL_ENEMIES,
    COL_PANEL_BG, COL_PANEL_TEXT, COL_PANEL_ACCENT, COL_PANEL_DIM, COL_CAUGHT, COL_ESCAPED,
    COL_STATUS_BG, COL_STATUS_TEXT, COL_GRID_LINE, COL_PANEL_BORDER, COL_STATUS_BORDER,
    COL_VIGNETTE, COL_TORCH_GLOW, COL_VAULT_GLOW, COL_EXIT_GLOW,
    _SPRITE_NAMES, MENU_TITLE, MENU_FONT_SIZE, MENU_ITEM_FONT_SIZE, MENU_SMALL_FONT_SIZE,
    MENU_WIDTH, MENU_HEIGHT, COL_MENU_HIGHLIGHT_BG, COL_MENU_ROW_BG,
    COL_MENU_SELECTED_LEVEL_BG, COL_MENU_HINT,
    HEATMAP_MIN_ALPHA, HEATMAP_MAX_ALPHA,
    HEATMAP_LEGEND_WIDTH, HEATMAP_LEGEND_HEIGHT, HEATMAP_LEGEND_PADDING,
    TORCH_FLICKER_SPEED, TORCH_FRAMES, VIGNETTE_INTENSITY,
    MUSIC_VOLUME_STEP, COL_AUDIO_ON, COL_AUDIO_OFF,
    DEMO_DEFAULT_ROUNDS, DEMO_MIN_ROUNDS, DEMO_MAX_ROUNDS, DEMO_ROUNDS_STEP,
    DEMO_DEFAULT_SPEED, DEMO_SPEED_STEP, COL_DEMO_STATUS,
)

# Import plug-in modules
from gui.tiles import (
    compute_tile_size, init_sprite_cache, load_sprite, get_sprite,
    draw_tile, draw_entity, get_missing_sprites, clear_cache,
)
from gui.heatmap import draw_heatmap, draw_heatmap_legend
from gui.panel import draw_panel
from gui.enemy_overlay import draw_enemy_overlay
from gui.replay import recorder, draw_replay_overlay, Recorder
from gui.audio import MusicPlayer
from gui.demo import (
    BotDriver,
    MENU_MODES,
    DEMO_BOT_MODES,
    MODE_HUMAN,
    next_demo_bot_mode,
    draw_demo_banner,
    draw_demo_summary,
)

# ============================================================
# KEY MAPPINGS (require pygame)
# ============================================================

if pygame:
    MOVE_KEYS = {
        pygame.K_w: (0, -1), pygame.K_UP: (0, -1),
        pygame.K_s: (0, 1), pygame.K_DOWN: (0, 1),
        pygame.K_a: (-1, 0), pygame.K_LEFT: (-1, 0),
        pygame.K_d: (1, 0), pygame.K_RIGHT: (1, 0),
        pygame.K_SPACE: (0, 0),  # wait
    }

    # UI toggle keys for plug-in overlays
    TOGGLE_HEATMAP = pygame.K_h        # H - heatmap
    TOGGLE_ENEMY_PATHS = pygame.K_e    # E - enemy paths
    TOGGLE_REPLAY = pygame.K_p         # P - replay
    TOGGLE_RESULTS = pygame.K_g        # G - results
    # TOGGLE_PATH_COMPARISON removed per spec
else:
    MOVE_KEYS = {}
    TOGGLE_HEATMAP = TOGGLE_ENEMY_PATHS = TOGGLE_REPLAY = TOGGLE_RESULTS = None


# ============================================================
# OVERLAY REGISTRY - plug-in toggles
# ============================================================

OVERLAYS = {
    "heatmap": False,
    "enemy_paths": False,
    "replay": False,
    "results": False,
    "vision": True,  # Vision cones enabled by default
}


# ============================================================
# PLUG-IN IMPORTS (graceful fallback if module doesn't exist)
# ============================================================

# gui_heatmap.draw_heatmap(screen, game, tile=24, origin=(0, 0))
try:
    from gui.heatmap import draw_heatmap
except ImportError:
    def draw_heatmap(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_enemy_overlay.draw_enemy_overlay(screen, game, tile=24, origin=(0, 0))
try:
    from gui.enemy_overlay import draw_enemy_overlay
except ImportError:
    def draw_enemy_overlay(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_panel.draw_panel(screen, game, tile=24, origin=(0, 0))
try:
    from gui.panel import draw_panel as draw_panel_plugin
except ImportError:
    def draw_panel_plugin(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_results.draw_results(screen, game, tile=24, origin=(0, 0))
try:
    from gui.results import draw_results
except ImportError:
    def draw_results(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_replay.recorder = Recorder() with record(game) and finish_round(result)
try:
    from gui.replay import recorder
except ImportError:
    class _DummyRecorder:
        def record(self, game):
            pass
        def finish_round(self, result):
            pass
    recorder = _DummyRecorder()


# ============================================================
# VIGNETTE AND LIGHTING EFFECTS
# ============================================================

# Cache for glow surfaces (radial gradients)
_glow_cache: Dict[int, "pygame.Surface"] = {}


def _get_radial_glow(radius: int, color: Tuple[int, int, int], max_alpha: int) -> "pygame.Surface":
    """Get or create a radial gradient glow surface."""
    key = (radius, color, max_alpha)
    if key in _glow_cache:
        return _glow_cache[key]

    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (radius, radius)

    # Draw concentric circles with decreasing alpha for smooth gradient
    num_rings = 8
    for i in range(num_rings):
        r = radius - i * (radius // num_rings)
        if r <= 0:
            break
        # Alpha decreases quadratically from center
        t = i / (num_rings - 1) if num_rings > 1 else 0
        alpha = int(max_alpha * (1.0 - t * t))
        if alpha > 0:
            pygame.draw.circle(surf, (*color, alpha), center, r)

    _glow_cache[key] = surf
    return surf


def draw_vignette(screen: "pygame.Surface", map_w: int, map_h: int, time: float) -> None:
    """Draw a dark vignette overlay (darkens edges)."""
    if pygame is None:
        return

    # Vignette: dark gradient from edges to center
    vignette = pygame.Surface((map_w, map_h), pygame.SRCALPHA)

    # Draw radial gradient from center
    center_x, center_y = map_w // 2, map_h // 2
    max_radius = max(map_w, map_h) // 2
    max_alpha = int(180 * VIGNETTE_INTENSITY)  # Max ~117

    num_rings = 16
    for i in range(num_rings):
        r = max_radius - i * (max_radius // num_rings)
        if r <= 0:
            break
        t = i / (num_rings - 1) if num_rings > 1 else 0
        # Vignette is darkest at edges (t=1), transparent at center (t=0)
        alpha = int(max_alpha * (t * t))
        if alpha > 0:
            pygame.draw.circle(vignette, (0, 0, 0, alpha), (center_x, center_y), r)

    screen.blit(vignette, (0, 0))  # Normal blend (darkens)


def draw_glows(screen: "pygame.Surface", game: Game, tile: int, origin: Tuple[int, int], time: float) -> None:
    """Draw subtle additive glows for vault, exit, and start - clipped to map.

    Vault/Exit/Start: small soft ring radius <= 0.9 tile, alpha <= 0.25 (64/255)
    """
    if pygame is None:
        return

    grid = game.grid
    ox, oy = origin
    map_w = grid.width * tile
    map_h = grid.height * tile

    # Set clip to map area so glows don't bleed into panel
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(ox, oy, map_w, map_h))

    try:
        # --- VAULT: small soft ring (purple) ---
        if not game.got_key:
            vx, vy = grid.vault
            cx = ox + vx * tile + tile // 2
            cy = oy + vy * tile + tile // 2
            vault_radius = max(int(tile * 0.9), 8)  # at most 0.9 tile
            vault_max_alpha = 64  # 64/255 ≈ 0.25
            pulse = (math.sin(time * 2) + 1) / 2
            vault_alpha = int(vault_max_alpha * (0.4 + 0.6 * pulse))
            vault_glow = _get_radial_glow(vault_radius, COL_VAULT_GLOW[:3], vault_alpha)
            screen.blit(vault_glow, (cx - vault_radius, cy - vault_radius), special_flags=pygame.BLEND_ADD)

        # --- EXIT: small soft ring (green) ---
        ex, ey = grid.exit
        cx = ox + ex * tile + tile // 2
        cy = oy + ey * tile + tile // 2
        exit_radius = max(int(tile * 0.9), 8)
        exit_max_alpha = 64
        pulse = (math.sin(time * 1.5) + 1) / 2
        exit_alpha = int(exit_max_alpha * (0.4 + 0.6 * pulse))
        exit_glow = _get_radial_glow(exit_radius, COL_EXIT_GLOW[:3], exit_alpha)
        screen.blit(exit_glow, (cx - exit_radius, cy - exit_radius), special_flags=pygame.BLEND_ADD)

        # --- START: small soft ring (cyan) ---
        sx, sy = grid.start
        cx = ox + sx * tile + tile // 2
        cy = oy + sy * tile + tile // 2
        start_radius = max(int(tile * 0.9), 8)
        start_max_alpha = 64
        pulse = (math.sin(time * 1.8) + 1) / 2
        start_alpha = int(start_max_alpha * (0.4 + 0.6 * pulse))
        start_glow = _get_radial_glow(start_radius, COL_START, start_alpha)
        screen.blit(start_glow, (cx - start_radius, cy - start_radius), special_flags=pygame.BLEND_ADD)

    finally:
        screen.set_clip(old_clip)


# ============================================================
# SPRITE LOADING (optional pixel-art assets)
# ============================================================

def load_sprite(name: str, size: int, cache: Dict[str, Optional["pygame.Surface"]]) -> Optional["pygame.Surface"]:
    """
    Load a sprite from assets/<name>.png and scale to size x size.
    Returns the cached surface if already loaded, None if file doesn't exist.
    """
    if name in cache:
        return cache[name]

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(project_root, "assets", f"{name}.png")
    if not os.path.exists(path):
        cache[name] = None  # Cache the miss to avoid repeated filesystem checks
        return None

    try:
        surface = pygame.image.load(path).convert_alpha()
        if surface.get_width() != size or surface.get_height() != size:
            surface = pygame.transform.smoothscale(surface, (size, size))
        cache[name] = surface
        return surface
    except pygame.error:
        cache[name] = None
        return None


def compute_optimal_path(grid: Grid) -> List[Position]:
    """Compute the optimal path from Start -> Vault -> Exit using A*."""
    from ai.pathing import astar

    # Path from start to vault
    path1, _ = astar(grid, grid.start, grid.vault)
    if not path1:
        return []

    # Path from vault to exit
    path2, _ = astar(grid, grid.vault, grid.exit)
    if not path2:
        return path1

    # Combine (avoid duplicate vault)
    return path1 + path2[1:]


# ============================================================
# MENU SYSTEM
# ============================================================

@dataclass
class MenuState:
    """State for the start menu (level, play/bot mode, demo rounds, focused row)."""
    level_idx: int = 0
    mode_idx: int = 0
    demo_rounds: int = DEMO_DEFAULT_ROUNDS
    focus_row: int = 0  # 0..len(levels)-1 = level rows, len = Mode row, len+1 = Rounds row

    @property
    def mode_key(self) -> str:
        return MENU_MODES[self.mode_idx % len(MENU_MODES)].key


def _draw_speaker_indicator(
    screen: "pygame.Surface",
    text: str,
    right_x: int,
    center_y: int,
    is_on: bool,
    font: "pygame.font.Font",
) -> None:
    """Draw a tiny geometric speaker icon and audio status label aligned to right_x."""
    color = COL_AUDIO_ON if is_on else COL_AUDIO_OFF
    label_surf = font.render(text, True, color)
    label_rect = label_surf.get_rect(midright=(right_x, center_y))
    screen.blit(label_surf, label_rect)

    # Geometric speaker glyph to the left of the text
    icon_x = label_rect.left - 16
    icon_y = center_y
    body = [
        (icon_x, icon_y - 3),
        (icon_x + 4, icon_y - 3),
        (icon_x + 8, icon_y - 6),
        (icon_x + 8, icon_y + 6),
        (icon_x + 4, icon_y + 3),
        (icon_x, icon_y + 3),
    ]
    pygame.draw.polygon(screen, color, body)
    if is_on:
        pygame.draw.line(screen, color, (icon_x + 10, icon_y - 3), (icon_x + 12, icon_y - 1), 1)
        pygame.draw.line(screen, color, (icon_x + 10, icon_y + 3), (icon_x + 12, icon_y + 1), 1)
    else:
        pygame.draw.line(screen, COL_CAUGHT, (icon_x + 10, icon_y - 4), (icon_x + 14, icon_y + 4), 1)
        pygame.draw.line(screen, COL_CAUGHT, (icon_x + 14, icon_y - 4), (icon_x + 10, icon_y + 4), 1)


def _handle_audio_key(key: int, music: Optional[MusicPlayer]) -> bool:
    """Handle global audio keys (M mute, -/+ volume). Returns True if handled."""
    if music is None or pygame is None:
        return False
    if key == pygame.K_m:
        music.toggle_mute()
        return True
    if key in (pygame.K_MINUS, pygame.K_KP_MINUS):
        music.adjust_volume(-MUSIC_VOLUME_STEP)
        return True
    if key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
        music.adjust_volume(MUSIC_VOLUME_STEP)
        return True
    return False


def build_menu_level_entries() -> List[Tuple[int, str, str]]:
    """Build list of (level_number, archetype_name, size_string) for all levels."""
    num_levels = get_num_levels()
    entries = []
    for level in range(1, num_levels + 1):
        archetype = get_archetype_for_level(level)
        width, height = get_map_size_for_level(level)
        size_str = f"{width}x{height}"
        entries.append((level, archetype, size_str))
    return entries


def draw_menu(
    screen: "pygame.Surface",
    selected_idx: int,
    level_entries: List[Tuple[int, str, str]],
    mode_idx: int = 0,
    demo_rounds: int = DEMO_DEFAULT_ROUNDS,
    focus_row: Optional[int] = None,
    music_text: Optional[str] = None,
    music_on: bool = True,
) -> None:
    """Draw the start menu screen with level, mode, and demo round selectors."""
    screen.fill(COL_FLOOR)

    # Fonts
    title_font = pygame.font.Font(None, MENU_FONT_SIZE)
    item_font = pygame.font.Font(None, MENU_ITEM_FONT_SIZE)
    small_font = pygame.font.Font(None, MENU_SMALL_FONT_SIZE)
    tiny_font = pygame.font.Font(None, 18)

    w, h = screen.get_size()
    center_x = w // 2
    num_levels = len(level_entries)
    if focus_row is None:
        focus_row = selected_idx

    # Audio indicator in top-right corner
    if music_text:
        _draw_speaker_indicator(screen, music_text, w - 18, 24, music_on, tiny_font)

    # Title
    title_surf = title_font.render(MENU_TITLE, True, COL_PANEL_ACCENT)
    title_rect = title_surf.get_rect(center=(center_x, 58))
    screen.blit(title_surf, title_rect)

    # Subtitle
    subtitle = small_font.render("Select a level and play mode to begin", True, COL_PANEL_TEXT)
    subtitle_rect = subtitle.get_rect(center=(center_x, 100))
    screen.blit(subtitle, subtitle_rect)

    # Level entries - fixed column layout
    start_y = 132
    spacing = 46
    row_w = 520
    row_left = center_x - row_w // 2

    col_level_x = row_left + 16
    col_archetype_x = row_left + 145
    col_size_x = row_left + row_w - 16

    for i, (level_num, archetype, size_str) in enumerate(level_entries):
        y = start_y + i * spacing
        is_focused = (focus_row == i)
        is_selected_level = (selected_idx == i)
        row_rect = pygame.Rect(row_left, y - 4, row_w, 38)

        if is_focused:
            pygame.draw.rect(screen, COL_MENU_HIGHLIGHT_BG, row_rect, border_radius=5)
            pygame.draw.rect(screen, COL_PANEL_ACCENT, row_rect, 2, border_radius=5)
        elif is_selected_level:
            pygame.draw.rect(screen, COL_MENU_SELECTED_LEVEL_BG, row_rect, border_radius=5)
            pygame.draw.rect(screen, COL_PANEL_BORDER, row_rect, 1, border_radius=5)

        prefix = "> " if is_selected_level else "  "
        level_text = f"{prefix}Level {level_num}"
        level_surf = item_font.render(
            level_text, True, COL_PANEL_ACCENT if (is_focused or is_selected_level) else COL_PANEL_TEXT
        )
        level_rect = level_surf.get_rect(midleft=(col_level_x, y + 15))
        screen.blit(level_surf, level_rect)

        archetype_display = archetype.replace("_", " ").title()
        arch_surf = item_font.render(archetype_display, True, COL_PANEL_TEXT)
        max_arch_width = col_size_x - col_archetype_x - 20
        if arch_surf.get_width() > max_arch_width:
            while arch_surf.get_width() > max_arch_width and len(archetype_display) > 3:
                archetype_display = archetype_display[:-1]
                arch_surf = item_font.render(archetype_display + "...", True, COL_PANEL_TEXT)
        arch_rect = arch_surf.get_rect(midleft=(col_archetype_x, y + 15))
        screen.blit(arch_surf, arch_rect)

        size_surf = small_font.render(f"({size_str})", True, (150, 150, 160))
        size_rect = size_surf.get_rect(midright=(col_size_x, y + 15))
        screen.blit(size_surf, size_rect)

    # Mode selector row (between levels and rounds/seed)
    mode_row_y = start_y + num_levels * spacing + 14
    mode_focused = (focus_row == num_levels)
    mode_rect = pygame.Rect(row_left, mode_row_y - 4, row_w, 40)
    pygame.draw.rect(
        screen,
        COL_MENU_HIGHLIGHT_BG if mode_focused else COL_MENU_ROW_BG,
        mode_rect,
        border_radius=5,
    )
    pygame.draw.rect(
        screen,
        COL_PANEL_ACCENT if mode_focused else COL_PANEL_BORDER,
        mode_rect,
        2 if mode_focused else 1,
        border_radius=5,
    )

    mode_spec = MENU_MODES[mode_idx % len(MENU_MODES)]
    mode_label = item_font.render(
        "Mode:", True, COL_PANEL_ACCENT if mode_focused else COL_PANEL_TEXT
    )
    screen.blit(mode_label, mode_label.get_rect(midleft=(col_level_x, mode_row_y + 16)))

    mode_val_color = COL_DEMO_STATUS if mode_spec.key != MODE_HUMAN else COL_PANEL_TEXT
    mode_val = item_font.render(f"<  {mode_spec.label}  >", True, mode_val_color)
    screen.blit(mode_val, mode_val.get_rect(midright=(col_size_x, mode_row_y + 16)))

    # One-line explanation of highlighted mode
    desc_y = mode_row_y + 48
    desc_surf = tiny_font.render(mode_spec.description, True, COL_PANEL_DIM)
    screen.blit(desc_surf, desc_surf.get_rect(center=(center_x, desc_y)))

    # Rounds selector row
    rounds_row_y = desc_y + 22
    rounds_focused = (focus_row == num_levels + 1)
    rounds_rect = pygame.Rect(row_left, rounds_row_y - 4, row_w, 40)
    pygame.draw.rect(
        screen,
        COL_MENU_HIGHLIGHT_BG if rounds_focused else COL_MENU_ROW_BG,
        rounds_rect,
        border_radius=5,
    )
    pygame.draw.rect(
        screen,
        COL_PANEL_ACCENT if rounds_focused else COL_PANEL_BORDER,
        rounds_rect,
        2 if rounds_focused else 1,
        border_radius=5,
    )

    is_bot_mode = mode_spec.key != MODE_HUMAN
    rounds_label_color = (
        COL_PANEL_ACCENT if rounds_focused else (COL_PANEL_TEXT if is_bot_mode else COL_PANEL_DIM)
    )
    rounds_val_color = COL_DEMO_STATUS if is_bot_mode else COL_PANEL_DIM
    rounds_label = item_font.render("Rounds:", True, rounds_label_color)
    screen.blit(rounds_label, rounds_label.get_rect(midleft=(col_level_x, rounds_row_y + 16)))

    rounds_val = item_font.render(f"<  {demo_rounds}  >", True, rounds_val_color)
    screen.blit(rounds_val, rounds_val.get_rect(midright=(col_size_x, rounds_row_y + 16)))

    # Seed note (auto-generated)
    seed_y = rounds_row_y + 52
    seed_surf = tiny_font.render("Seed: auto-generated per run", True, COL_PANEL_DIM)
    screen.blit(seed_surf, seed_surf.get_rect(center=(center_x, seed_y)))

    # Controls hint
    hint1 = "UP/DOWN: Navigate  |  LEFT/RIGHT or TAB: Mode / Rounds  |  ENTER: Start"
    hint2 = "M: Mute Music  |  -/+: Volume  |  ESC/Q: Quit"
    hint1_surf = tiny_font.render(hint1, True, COL_MENU_HINT)
    hint2_surf = tiny_font.render(hint2, True, COL_MENU_HINT)
    screen.blit(hint1_surf, hint1_surf.get_rect(center=(center_x, h - 46)))
    screen.blit(hint2_surf, hint2_surf.get_rect(center=(center_x, h - 24)))


def handle_menu_state_event(
    event: "pygame.event.Event",
    state: MenuState,
    level_entries: List[Tuple[int, str, str]],
) -> Tuple[Optional[int], Optional[int]]:
    """Handle a menu KEYDOWN event, mutating state in place.

    Returns (chosen_level, chosen_seed):
    - (None, None) to stay in menu
    - (-1, -1) to quit
    - (level_num, None) to start game/demo with selected MenuState
    """
    if event.type != pygame.KEYDOWN:
        return None, None

    num_levels = len(level_entries)
    total_rows = num_levels + 2  # levels + Mode + Rounds
    mode_row = num_levels
    rounds_row = num_levels + 1

    if event.key in (pygame.K_UP, pygame.K_w):
        state.focus_row = (state.focus_row - 1) % total_rows
        if state.focus_row < num_levels:
            state.level_idx = state.focus_row
    elif event.key in (pygame.K_DOWN, pygame.K_s):
        state.focus_row = (state.focus_row + 1) % total_rows
        if state.focus_row < num_levels:
            state.level_idx = state.focus_row
    elif event.key == pygame.K_TAB:
        state.mode_idx = (state.mode_idx + 1) % len(MENU_MODES)
    elif event.key in (pygame.K_LEFT, pygame.K_a):
        if state.focus_row == rounds_row:
            state.demo_rounds = max(DEMO_MIN_ROUNDS, state.demo_rounds - DEMO_ROUNDS_STEP)
        else:
            state.mode_idx = (state.mode_idx - 1) % len(MENU_MODES)
    elif event.key in (pygame.K_RIGHT, pygame.K_d):
        if state.focus_row == rounds_row:
            state.demo_rounds = min(DEMO_MAX_ROUNDS, state.demo_rounds + DEMO_ROUNDS_STEP)
        else:
            state.mode_idx = (state.mode_idx + 1) % len(MENU_MODES)
    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        level_num, _, _ = level_entries[state.level_idx]
        return level_num, None
    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
        return -1, -1

    return None, None


def handle_menu_event(event: "pygame.event.Event", selected_idx: int,
                      level_entries: List[Tuple[int, str, str]]) -> Tuple[int, Optional[int], Optional[int]]:
    """
    Handle a menu event (legacy helper kept for backward compatibility).
    Returns: (new_selected_idx, chosen_level, chosen_seed)
    """
    if event.type != pygame.KEYDOWN:
        return selected_idx, None, None

    if event.key in (pygame.K_UP, pygame.K_w):
        selected_idx = (selected_idx - 1) % len(level_entries)
    elif event.key in (pygame.K_DOWN, pygame.K_s):
        selected_idx = (selected_idx + 1) % len(level_entries)
    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        level_num, _, _ = level_entries[selected_idx]
        return selected_idx, level_num, None
    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
        return selected_idx, -1, -1

    return selected_idx, None, None


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def make_game(level: int = 1, seed: Optional[int] = None) -> Game:
    """Create a Game instance for the given level and seed.
    If seed is None, uses a random seed (matching CLI behavior).
    """
    import random
    if seed is None:
        seed = random.randint(0, 2**31 - 1)
    return Game(level=level, seed=seed)


def window_size(grid: Grid, tile: int = TILE) -> Tuple[int, int]:
    """Calculate window size: map width + side panel."""
    map_w = grid.width * tile
    map_h = grid.height * tile
    return map_w + PANEL_W, map_h + TIMELINE_H


def draw_map(screen: "pygame.Surface", game: Game, sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None,
             tile: int = TILE, origin: Tuple[int, int] = (0, 0), seed: int = 0) -> None:
    """Draw the map tiles: walls, floor, start, vault (if no key), exit.
    Uses sprites if provided and available, otherwise falls back to colored shapes.
    Uses gui_tiles for deterministic variant selection.
    """
    grid = game.grid
    got_key = game.got_key
    ox, oy = origin

    for y in range(grid.height):
        for x in range(grid.width):
            pos = (x, y)
            rect = pygame.Rect(ox + x * tile, oy + y * tile, tile, tile)

            if pos in grid.walls:
                draw_tile(screen, "wall", rect, tile, pos, seed, COL_WALL)
            else:
                draw_tile(screen, "floor", rect, tile, pos, seed, COL_FLOOR)
                # Special tiles
                if pos == grid.start:
                    draw_tile(screen, "start", rect, tile, pos, seed, COL_START)
                elif pos == grid.vault and not got_key:
                    draw_tile(screen, "vault", rect, tile, pos, seed, COL_VAULT)
                elif pos == grid.exit:
                    draw_tile(screen, "exit", rect, tile, pos, seed, COL_EXIT)

            # Grid lines (subtle)
            pygame.draw.rect(screen, COL_GRID_LINE, rect, 1)


def draw_entities(screen: "pygame.Surface", game: Game, player_pos: Position,
                  sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None,
                  tile: int = TILE, origin: Tuple[int, int] = (0, 0),
                  time: float = 0.0) -> None:
    """Draw entities: player (cyan circle with glow), enemies (colored circles with state letter).
    Uses sprites if provided and available, otherwise falls back to colored shapes.
    Uses gui_tiles for deterministic variant selection.
    """
    if pygame is None:
        return

    ox, oy = origin

    # Player - cyan circle with subtle glow
    player_rect = pygame.Rect(
        ox + player_pos[0] * tile + 3,
        oy + player_pos[1] * tile + 3,
        tile - 6,
        tile - 6
    )
    # Draw subtle glow behind player
    glow_rect = player_rect.inflate(6, 6)
    glow_surf = pygame.Surface((glow_rect.w, glow_rect.h), pygame.SRCALPHA)
    pygame.draw.ellipse(glow_surf, (40, 230, 240, 80), glow_surf.get_rect())
    screen.blit(glow_surf, glow_rect)

    # Try player sprite
    if not draw_entity(screen, "player", player_rect, tile, COL_PLAYER, "", sprites=sprites):
        pygame.draw.ellipse(screen, COL_PLAYER, player_rect)
        inner_rect = player_rect.inflate(-4, -4)
        pygame.draw.ellipse(screen, (100, 240, 250), inner_rect)

    # Enemies with state letters / sprites
    font = pygame.font.Font(None, max(12, tile - 4))

    for i, enemy in enumerate(game.enemies):
        enemy_rect = pygame.Rect(
            ox + enemy.position[0] * tile + 3,
            oy + enemy.position[1] * tile + 3,
            tile - 6,
            tile - 6
        )

        center_x = enemy_rect.centerx
        center_y = enemy_rect.centery

        # State color and letter
        if enemy.state.value == "patrol":
            state_color = COL_ENEMY_PATROL
            state_letter = 'P'
            glow_base = 80
        elif enemy.state.value == "chase":
            state_color = COL_ENEMY_CHASE
            state_letter = 'C'
            glow_base = 120
        elif enemy.state.value == "flank":
            state_color = COL_ENEMY_FLANK
            state_letter = 'F'
            glow_base = 100
        else:
            state_color = COL_ENEMIES[i % len(COL_ENEMIES)]
            state_letter = '?'
            glow_base = 60

        # Pulsing glow behind enemy
        pulse = (math.sin(time * 4) + 1) / 2
        glow_alpha = int(glow_base * (0.5 + 0.5 * pulse))
        glow_radius = tile // 2 + 3
        gsurf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(gsurf, (*state_color, glow_alpha), (glow_radius, glow_radius), glow_radius)
        screen.blit(gsurf, (center_x - glow_radius, center_y - glow_radius))

        # Draw entity (sprite or fallback)
        sprite_name = f"enemy_{enemy.state.value}"
        if not draw_entity(screen, sprite_name, enemy_rect, tile, state_color, state_letter, sprites=sprites):
            pygame.draw.ellipse(screen, state_color, enemy_rect)
            pygame.draw.ellipse(screen, (20, 20, 30), enemy_rect, 2)
            text = font.render(state_letter, True, (255, 255, 255))
            text_rect = text.get_rect(center=enemy_rect.center)
            screen.blit(text, text_rect)


def draw_status_bar(
    screen: "pygame.Surface",
    game: Game,
    player_pos: Position,
    tile: int = TILE,
    origin: Tuple[int, int] = (0, 0),
    demo_text: Optional[str] = None,
    music_text: Optional[str] = None,
    music_on: bool = True,
) -> None:
    """Draw status bar under the map with game/demo info, music indicator, and key badge."""
    if pygame is None:
        return
    grid = game.grid
    ox, oy = origin
    map_w = grid.width * tile
    map_h = grid.height * tile
    bar_rect = pygame.Rect(ox, oy + map_h, map_w, 28)
    pygame.draw.rect(screen, COL_STATUS_BG, bar_rect)
    pygame.draw.line(screen, COL_STATUS_BORDER, (ox, oy + map_h), (ox + map_w, oy + map_h), 1)

    font = pygame.font.Font(None, 18)
    key_status = "KEY" if game.got_key else "NO KEY"
    key_color = COL_ESCAPED if game.got_key else COL_CAUGHT

    if demo_text:
        status_text = demo_text
        status_color = COL_DEMO_STATUS
    else:
        status_text = f"Round {game.round_number + 1}   Turn {game.turn_count}   {key_status}"
        status_color = COL_STATUS_TEXT

    text = font.render(status_text, True, status_color)
    screen.blit(text, (ox + 10, oy + map_h + 7))

    # Small key indicator on far right
    key_rect = pygame.Rect(ox + map_w - 70, oy + map_h + 4, 60, 20)
    pygame.draw.rect(screen, key_color, key_rect, border_radius=3)
    key_label = font.render("VAULT", True, (255, 255, 255))
    key_label_rect = key_label.get_rect(center=key_rect.center)
    screen.blit(key_label, key_label_rect)

    # Speaker indicator to the left of the VAULT badge
    if music_text:
        _draw_speaker_indicator(
            screen,
            music_text,
            key_rect.left - 14,
            oy + map_h + 14,
            music_on,
            font,
        )


def draw_banner(screen: "pygame.Surface", game: Game, caught: bool, escaped: bool) -> None:
    """Draw CAUGHT/ESCAPED banner over the map."""
    grid = game.grid
    map_w = grid.width * TILE
    map_h = grid.height * TILE

    # Semi-transparent overlay
    overlay = pygame.Surface((map_w, map_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    # Banner text
    font = pygame.font.Font(None, 64)
    small_font = pygame.font.Font(None, 28)

    if caught:
        color = COL_CAUGHT
        main_text = "CAUGHT"
        detail = "Enemies caught you!" + (" (had key)" if game.got_key else " (no key)")
    else:
        color = COL_ESCAPED
        main_text = "ESCAPED"
        detail = "You reached the exit with the key!"

    main_surf = font.render(main_text, True, color)
    main_rect = main_surf.get_rect(center=(map_w // 2, map_h // 2 - 40))
    screen.blit(main_surf, main_rect)

    detail_surf = small_font.render(detail, True, COL_PANEL_TEXT)
    detail_rect = detail_surf.get_rect(center=(map_w // 2, map_h // 2 + 10))
    screen.blit(detail_surf, detail_rect)

    sub_surf = small_font.render("Press any key for next round", True, COL_PANEL_TEXT)
    sub_rect = sub_surf.get_rect(center=(map_w // 2, map_h // 2 + 50))
    screen.blit(sub_surf, sub_rect)


def draw_round_end_menu(screen: "pygame.Surface", game: Game, caught: bool, escaped: bool) -> None:
    """Draw the round end menu overlay with options."""
    grid = game.grid
    map_w = grid.width * TILE
    map_h = grid.height * TILE

    # Semi-transparent overlay
    overlay = pygame.Surface((map_w, map_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))

    font = pygame.font.Font(None, 48)
    small_font = pygame.font.Font(None, 28)

    if caught:
        color = COL_CAUGHT
        main_text = "CAUGHT"
    else:
        color = COL_ESCAPED
        main_text = "ESCAPED"

    main_surf = font.render(main_text, True, color)
    main_rect = main_surf.get_rect(center=(map_w // 2, map_h // 2 - 80))
    screen.blit(main_surf, main_rect)

    # Options
    options = [
        ("ENTER", "Next Round (learning kept)"),
        ("M", "Main Menu"),
        ("Q / ESC", "Quit"),
    ]

    y = map_h // 2
    for key, desc in options:
        key_surf = small_font.render(key, True, COL_PANEL_ACCENT)
        desc_surf = small_font.render(desc, True, COL_PANEL_TEXT)
        key_rect = key_surf.get_rect(midright=(map_w // 2 - 20, y))
        desc_rect = desc_surf.get_rect(midleft=(map_w // 2 + 20, y))
        screen.blit(key_surf, key_rect)
        screen.blit(desc_surf, desc_rect)
        y += 40


def run(
    level: int = 1,
    seed: Optional[int] = None,
    demo_mode: Optional[str] = None,
    demo_rounds: int = DEMO_DEFAULT_ROUNDS,
    demo_speed: int = DEMO_DEFAULT_SPEED,
    max_seconds: Optional[float] = None,
    screenshot_path: Optional[str] = None,
) -> None:
    """Open the Pygame window and run the main game loop with menu, audio, and demo mode."""
    if pygame is None:
        raise RuntimeError("pygame not installed. Install with: pip install pygame")

    # Headless mode support
    is_headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"

    pygame.init()
    if is_headless:
        pygame.display.init()

    # Background music: starts when the menu opens and plays across rounds & replay
    music = MusicPlayer()
    music.play(loops=-1)

    # Build level entries for menu
    level_entries = build_menu_level_entries()

    # Menu state
    initial_level_idx = level - 1 if 1 <= level <= len(level_entries) else 0
    menu_state = MenuState(
        level_idx=initial_level_idx,
        mode_idx=0,
        demo_rounds=max(DEMO_MIN_ROUNDS, min(DEMO_MAX_ROUNDS, int(demo_rounds))),
        focus_row=initial_level_idx,
    )
    in_menu = True

    # Session state (initialized when level selected)
    game: Optional[Game] = None
    demo_driver: Optional[BotDriver] = None
    sprites: Dict[str, Optional["pygame.Surface"]] = {}
    tile = TILE
    player_pos: Position = (0, 0)
    round_ended = False
    caught = False
    escaped = False
    show_round_end_menu = False
    last_result: Optional[str] = None
    active_level = level
    active_seed = seed
    active_mode = MODE_HUMAN
    active_demo_rounds = menu_state.demo_rounds
    active_demo_speed = demo_speed

    # UI state for overlays
    show_heatmap = False
    show_enemy_paths = False
    show_vision = True
    show_replay = False
    show_results = False
    player_path: List[Position] = []
    optimal_path: List[Position] = []

    # Replay player
    replay_player = None

    # Time tracking for animations
    start_time = time.time()

    clock = pygame.time.Clock()
    running = True

    # Initial screen for menu
    screen = pygame.display.set_mode((MENU_WIDTH, MENU_HEIGHT))
    pygame.display.set_caption("Adaptive Enemies")

    # Report missing sprites once
    missing = get_missing_sprites()
    if missing:
        print(f"[gui] Missing sprites (using fallback): {missing}")

    def _return_to_menu() -> None:
        nonlocal in_menu, demo_driver, show_round_end_menu, show_replay, replay_player
        nonlocal round_ended, screen
        in_menu = True
        demo_driver = None
        show_round_end_menu = False
        show_replay = False
        replay_player = None
        round_ended = False
        OVERLAYS["replay"] = False
        screen = pygame.display.set_mode((MENU_WIDTH, MENU_HEIGHT))
        pygame.display.set_caption("Adaptive Enemies")

    def _start_session(
        chosen_level: int,
        chosen_seed: Optional[int],
        mode_key: str,
        rounds_count: int,
        speed_val: int,
    ) -> None:
        nonlocal in_menu, game, demo_driver, tile, screen, sprites
        nonlocal player_pos, round_ended, caught, escaped, show_round_end_menu, last_result
        nonlocal show_heatmap, show_enemy_paths, show_vision, show_replay, show_results
        nonlocal player_path, optimal_path, replay_player
        nonlocal active_level, active_seed, active_mode, active_demo_rounds, active_demo_speed

        in_menu = False
        active_level = chosen_level
        active_seed = chosen_seed
        active_mode = mode_key
        active_demo_rounds = rounds_count
        active_demo_speed = speed_val

        # Always start with a fresh Game
        game = make_game(chosen_level, chosen_seed)

        display_w, display_h = 1440, 900
        tile = compute_tile_size(display_w, display_h, game.grid.width, game.grid.height)
        w = game.grid.width * tile + PANEL_W
        h = game.grid.height * tile + TIMELINE_H

        screen = pygame.display.set_mode((w, h))
        caption_suffix = f" [DEMO: {mode_key}]" if mode_key in DEMO_BOT_MODES else ""
        pygame.display.set_caption(f"Adaptive Enemies - Level {chosen_level}{caption_suffix}")

        clear_cache()
        sprites = init_sprite_cache(tile)

        player_pos = game.grid.start
        round_ended = False
        caught = False
        escaped = False
        show_round_end_menu = False
        last_result = None

        show_heatmap = False
        show_enemy_paths = False
        show_vision = True
        show_replay = False
        show_results = False
        replay_player = None
        player_path = [player_pos]
        optimal_path = compute_optimal_path(game.grid)

        OVERLAYS["heatmap"] = False
        OVERLAYS["enemy_paths"] = False
        OVERLAYS["replay"] = False
        OVERLAYS["results"] = False
        OVERLAYS["vision"] = True

        recorder.start_round(game)

        if mode_key in DEMO_BOT_MODES:
            demo_driver = BotDriver(
                game=game,
                mode=mode_key,
                total_rounds=rounds_count,
                seed=game.level_obj.seed,
                speed=speed_val,
            )
            player_pos = demo_driver.player_pos
        else:
            demo_driver = None

    # Allow launching directly into demo mode (e.g. via CLI --demo)
    if demo_mode in DEMO_BOT_MODES:
        for idx, spec in enumerate(MENU_MODES):
            if spec.key == demo_mode:
                menu_state.mode_idx = idx
                break
        _start_session(level, seed, demo_mode, demo_rounds, demo_speed)

    try:
        while running:
            dt = clock.tick(30) / 1000.0
            current_time = time.time() - start_time

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    continue

                if event.type != pygame.KEYDOWN:
                    continue

                # 1. Start Menu
                if in_menu:
                    if _handle_audio_key(event.key, music):
                        continue
                    chosen_level, chosen_seed = handle_menu_state_event(
                        event, menu_state, level_entries
                    )
                    if chosen_level == -1:
                        running = False
                        continue
                    if chosen_level is not None:
                        _start_session(
                            chosen_level,
                            chosen_seed,
                            menu_state.mode_key,
                            menu_state.demo_rounds,
                            active_demo_speed,
                        )
                    continue

                # 2. Replay overlay (works in both human and demo mode)
                if show_replay and replay_player:
                    if _handle_audio_key(event.key, music):
                        continue
                    if event.key == pygame.K_ESCAPE:
                        show_replay = False
                        replay_player = None
                        OVERLAYS["replay"] = False
                    elif event.key == pygame.K_p:
                        if demo_driver is not None:
                            show_replay = False
                            replay_player = None
                            OVERLAYS["replay"] = False
                        else:
                            replay_player.toggle()
                    elif event.key == pygame.K_SPACE and demo_driver is not None:
                        replay_player.toggle()
                    elif event.key == pygame.K_LEFT:
                        replay_player.step(-1)
                    elif event.key == pygame.K_RIGHT:
                        replay_player.step(1)
                    elif event.key == pygame.K_HOME:
                        replay_player.seek(0)
                    elif event.key == pygame.K_END:
                        replay_player.seek(replay_player.last)
                    continue

                # 3. Demo mode input handling
                if demo_driver is not None:
                    if _handle_audio_key(event.key, music):
                        continue

                    if demo_driver.show_summary:
                        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                            _return_to_menu()
                        elif event.key == pygame.K_r:
                            _start_session(
                                active_level,
                                active_seed,
                                demo_driver.mode,
                                active_demo_rounds,
                                demo_driver.speed,
                            )
                        elif event.key == pygame.K_q:
                            running = False
                        continue

                    if event.key == pygame.K_ESCAPE:
                        _return_to_menu()
                    elif event.key == pygame.K_q:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        demo_driver.toggle_pause()
                    elif event.key == pygame.K_LEFTBRACKET:
                        demo_driver.adjust_speed(-DEMO_SPEED_STEP)
                        active_demo_speed = demo_driver.speed
                    elif event.key == pygame.K_RIGHTBRACKET:
                        demo_driver.adjust_speed(DEMO_SPEED_STEP)
                        active_demo_speed = demo_driver.speed
                    elif event.key == pygame.K_b:
                        new_mode = next_demo_bot_mode(demo_driver.mode)
                        _start_session(
                            active_level,
                            active_seed,
                            new_mode,
                            active_demo_rounds,
                            demo_driver.speed,
                        )
                    elif event.key == TOGGLE_HEATMAP:
                        show_heatmap = not show_heatmap
                        OVERLAYS["heatmap"] = show_heatmap
                    elif event.key == TOGGLE_ENEMY_PATHS:
                        show_enemy_paths = not show_enemy_paths
                        OVERLAYS["enemy_paths"] = show_enemy_paths
                    elif event.key == pygame.K_v:
                        show_vision = not show_vision
                        OVERLAYS["vision"] = show_vision
                    elif event.key == TOGGLE_REPLAY:
                        if recorder.store.latest:
                            replay_player = recorder.get_latest_replay()
                            show_replay = True
                            OVERLAYS["replay"] = True
                    continue

                # 4. Human mode round end menu (behavior preserved as before; -/+ still adjusts volume)
                if show_round_end_menu:
                    if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                        _handle_audio_key(event.key, music)
                        continue
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        game.reset_enemies()
                        player_pos = game.grid.start
                        round_ended = False
                        caught = False
                        escaped = False
                        show_round_end_menu = False
                        player_path = [player_pos]
                        recorder.start_round(game)
                    elif event.key == pygame.K_m:
                        _return_to_menu()
                    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
                    continue

                # 5. Human mode round_ended fallback
                if round_ended:
                    if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                        _handle_audio_key(event.key, music)
                        continue
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        game.reset_enemies()
                        player_pos = game.grid.start
                        round_ended = False
                        caught = False
                        escaped = False
                        player_path = [player_pos]
                        recorder.start_round(game)
                    elif event.key == pygame.K_m:
                        _return_to_menu()
                    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
                    continue

                # 6. Human mode active gameplay
                if _handle_audio_key(event.key, music):
                    continue
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_r:
                    game.reset_enemies()
                    player_pos = game.grid.start
                    player_path = [player_pos]
                    recorder.start_round(game)
                elif event.key == TOGGLE_HEATMAP:
                    show_heatmap = not show_heatmap
                    OVERLAYS["heatmap"] = show_heatmap
                elif event.key == TOGGLE_ENEMY_PATHS:
                    show_enemy_paths = not show_enemy_paths
                    OVERLAYS["enemy_paths"] = show_enemy_paths
                elif event.key == TOGGLE_REPLAY:
                    if not show_replay and recorder.store.latest:
                        replay_player = recorder.get_latest_replay()
                        show_replay = True
                        OVERLAYS["replay"] = True
                    else:
                        show_replay = False
                        replay_player = None
                        OVERLAYS["replay"] = False
                elif event.key == TOGGLE_RESULTS:
                    show_results = not show_results
                    OVERLAYS["results"] = show_results
                elif event.key == pygame.K_v:
                    show_vision = not show_vision
                    OVERLAYS["vision"] = show_vision
                elif event.key in MOVE_KEYS:
                    dx, dy = MOVE_KEYS[event.key]
                    target = (player_pos[0] + dx, player_pos[1] + dy)

                    if game.grid.is_walkable(target):
                        game._last_player_pos = player_pos

                        caught, got_key, escaped = game.step(target)
                        player_pos = target
                        player_path.append(player_pos)
                        round_ended = caught or escaped

                        recorder.record(game)

                        if round_ended:
                            show_round_end_menu = True
                            result = "caught" if caught else "escaped"
                            recorder.finish_round(game, result)
                            last_result = result

            # Update replay player if active
            if show_replay and replay_player:
                replay_player.update(dt)
            elif not in_menu and demo_driver is not None:
                demo_driver.update(dt, recorder=recorder)
                player_pos = demo_driver.player_pos
                last_result = demo_driver.last_result

            # Draw
            music_on = (not music.muted) and music.available
            if in_menu:
                if screen.get_size() != (MENU_WIDTH, MENU_HEIGHT):
                    screen = pygame.display.set_mode((MENU_WIDTH, MENU_HEIGHT))
                draw_menu(
                    screen,
                    menu_state.level_idx,
                    level_entries,
                    mode_idx=menu_state.mode_idx,
                    demo_rounds=menu_state.demo_rounds,
                    focus_row=menu_state.focus_row,
                    music_text=music.status_text,
                    music_on=music_on,
                )
            elif game is not None:
                grid = game.grid
                map_w = grid.width * tile
                map_h = grid.height * tile
                origin = (0, 0)

                screen.fill(COL_FLOOR)

                if show_results:
                    draw_results(screen, game, tile=tile, origin=origin)
                else:
                    draw_map(screen, game, sprites, tile, origin, game.level_obj.seed)
                    draw_glows(screen, game, tile, origin, current_time)

                    if show_heatmap:
                        draw_heatmap(screen, game, tile, origin)

                    if show_enemy_paths or show_vision:
                        draw_enemy_overlay(
                            screen, game, tile, origin,
                            show_vision=show_vision,
                            show_paths=show_enemy_paths,
                            time=current_time,
                        )

                    draw_entities(screen, game, player_pos, sprites, tile, origin, current_time)
                    draw_vignette(screen, map_w, map_h, current_time)

                    if show_replay and replay_player:
                        font = pygame.font.Font(None, max(14, tile - 2))
                        small_font = pygame.font.Font(None, max(11, tile - 5))
                        draw_replay_overlay(screen, game, replay_player, tile, origin, font, small_font)

                    draw_panel(
                        screen, game,
                        player_pos=player_pos,
                        show_heatmap=show_heatmap,
                        sprites=sprites,
                        tile=tile,
                        origin=origin,
                        last_result=last_result,
                        demo_results=demo_driver.results if demo_driver is not None else None,
                        demo_total_rounds=demo_driver.total_rounds if demo_driver is not None else None,
                    )

                    if not show_replay:
                        draw_status_bar(
                            screen, game, player_pos, tile, origin,
                            demo_text=demo_driver.status_text if demo_driver is not None else None,
                            music_text=music.status_text,
                            music_on=music_on,
                        )

                    if demo_driver is not None:
                        if demo_driver.show_summary:
                            draw_demo_summary(screen, demo_driver, tile=tile, origin=origin)
                        elif demo_driver.round_ended:
                            draw_demo_banner(screen, demo_driver, tile=tile, origin=origin)
                    elif round_ended:
                        draw_banner(screen, game, caught, escaped)
                        draw_round_end_menu(screen, game, caught, escaped)

            pygame.display.flip()

            if max_seconds is not None and current_time >= max_seconds:
                if screenshot_path:
                    os.makedirs(os.path.dirname(os.path.abspath(screenshot_path)), exist_ok=True)
                    pygame.image.save(screen, screenshot_path)
                running = False
    finally:
        music.shutdown()
        pygame.quit()


def run_headless_simulation(level: int = 1, seed: Optional[int] = None, num_steps: int = 20) -> None:
    """Run a headless simulation with random key events for testing."""
    if pygame is None:
        raise RuntimeError("pygame not installed")

    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.init()
    pygame.display.init()

    # Initialize sprite cache (loads from assets/ if present)
    sprites = init_sprite_cache()

    game = make_game(level, seed)
    tile = compute_tile_size(1280, 720, game.grid.width, game.grid.height)
    w, h = window_size(game.grid, tile)
    screen = pygame.Surface((w, h))

    player_pos = game.grid.start
    round_ended = False

    # Simulate random key events
    move_keys = list(MOVE_KEYS.keys())

    for step in range(num_steps):
        # Pick random move key
        key = random.choice(move_keys)

        # Create a fake event
        event = pygame.event.Event(pygame.KEYDOWN, key=key)

        if round_ended:
            # Any key starts next round
            game.reset_enemies()
            player_pos = game.grid.start
            round_ended = False
        else:
            dx, dy = MOVE_KEYS[key]
            target = (player_pos[0] + dx, player_pos[1] + dy)

            if game.grid.is_walkable(target):
                caught, got_key, escaped = game.step(target)
                player_pos = target
                round_ended = caught or escaped

        # Draw (just to verify no crashes)
        screen.fill(COL_FLOOR)
        draw_map(screen, game, sprites, tile, (0, 0), game.level_obj.seed)
        draw_entities(screen, game, player_pos, sprites, tile, (0, 0), step * 0.1)
        draw_status_bar(screen, game, player_pos, tile, (0, 0))
        draw_panel(screen, game, player_pos=player_pos, tile=tile, origin=(0, 0))

    pygame.quit()


if __name__ == "__main__":
    # Allow running with: python gui.py [level] [seed]
    lvl = 1
    sd = None
    if len(sys.argv) > 1:
        lvl = int(sys.argv[1])
    if len(sys.argv) > 2:
        sd = int(sys.argv[2])
    run(lvl, sd)