"""Pygame GUI for the Adaptive Enemies game - Tactical Stealth (SNEAKOUT) UI."""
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

# Import constants
from gui.constants import (
    TILE, PANEL_W, TIMELINE_H, NAV_BAR_H, BOTTOM_CARDS_H, MINIMAP_W, MINIMAP_H,
    COL_VOID, COL_SURFACE, COL_SURFACE_ALT, COL_BORDER, COL_BORDER_BRIGHT,
    COL_ACCENT_LIME, COL_ACCENT_MINT, COL_ACCENT_RED, COL_ACCENT_AMBER,
    COL_TEXT_PRIMARY, COL_TEXT_SECONDARY, COL_TEXT_DIM,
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

# Import tactical UI theme helpers
from gui.theme import (
    get_font,
    get_sector_meta,
    SoundFX,
    draw_tactical_grid_bg,
    draw_top_nav_bar,
    draw_bottom_info_cards,
    draw_key_icon,
    draw_exit_door_icon,
    draw_isometric_preview,
    draw_minimap,
    draw_field_guide_modal,
    draw_settings_modal,
    draw_round_end_modal,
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

    TOGGLE_HEATMAP = pygame.K_h        # H - heatmap
    TOGGLE_ENEMY_PATHS = pygame.K_e    # E - enemy paths
    TOGGLE_REPLAY = pygame.K_p         # P - replay
    TOGGLE_RESULTS = pygame.K_g        # G - results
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
    "vision": True,
}


# ============================================================
# PLUG-IN IMPORTS (graceful fallback)
# ============================================================

try:
    from gui.results import draw_results
except ImportError:
    def draw_results(screen, game, tile=24, origin=(0, 0)):
        pass


# ============================================================
# VIGNETTE AND LIGHTING EFFECTS
# ============================================================

_glow_cache: Dict[Tuple[int, Tuple[int, int, int], int], "pygame.Surface"] = {}


def _get_radial_glow(radius: int, color: Tuple[int, int, int], max_alpha: int) -> "pygame.Surface":
    """Get or create a radial gradient glow surface."""
    key = (radius, color, max_alpha)
    if key in _glow_cache:
        return _glow_cache[key]

    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (radius, radius)
    num_rings = 8
    for i in range(num_rings):
        r = radius - i * (radius // num_rings)
        if r <= 0:
            break
        t = i / (num_rings - 1) if num_rings > 1 else 0
        alpha = int(max_alpha * (1.0 - t * t))
        if alpha > 0:
            pygame.draw.circle(surf, (*color, alpha), center, r)

    _glow_cache[key] = surf
    return surf


def draw_vignette(screen: "pygame.Surface", map_w: int, map_h: int, time: float, origin: Tuple[int, int] = (0, 0)) -> None:
    """Draw a subtle dark vignette overlay clipped to the map region."""
    if pygame is None:
        return
    ox, oy = origin
    vignette = pygame.Surface((map_w, map_h), pygame.SRCALPHA)
    center_x, center_y = map_w // 2, map_h // 2
    max_radius = max(map_w, map_h) // 2
    max_alpha = int(120 * VIGNETTE_INTENSITY)

    num_rings = 10
    for i in range(num_rings):
        r = max_radius - i * (max_radius // num_rings)
        if r <= 0:
            break
        t = i / (num_rings - 1) if num_rings > 1 else 0
        alpha = int(max_alpha * (t * t))
        if alpha > 0:
            pygame.draw.circle(vignette, (0, 0, 0, alpha), (center_x, center_y), r)

    screen.blit(vignette, (ox, oy))


def draw_glows(screen: "pygame.Surface", game: Game, tile: int, origin: Tuple[int, int], time: float) -> None:
    """Draw subtle additive glows for vault key, exit, and start clipped to map."""
    if pygame is None:
        return

    grid = game.grid
    ox, oy = origin
    map_w = grid.width * tile
    map_h = grid.height * tile

    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(ox, oy, map_w, map_h))

    try:
        if not game.got_key:
            vx, vy = grid.vault
            cx = ox + vx * tile + tile // 2
            cy = oy + vy * tile + tile // 2
            vault_radius = max(int(tile * 1.15), 10)
            pulse = (math.sin(time * 3.0) + 1) / 2
            vault_alpha = int(78 * (0.5 + 0.5 * pulse))
            vault_glow = _get_radial_glow(vault_radius, COL_ACCENT_LIME, vault_alpha)
            screen.blit(vault_glow, (cx - vault_radius, cy - vault_radius), special_flags=pygame.BLEND_ADD)

        ex, ey = grid.exit
        cx = ox + ex * tile + tile // 2
        cy = oy + ey * tile + tile // 2
        exit_radius = max(int(tile * 1.1), 10)
        pulse = (math.sin(time * 2.2) + 1) / 2
        exit_alpha = int((85 if game.got_key else 40) * (0.5 + 0.5 * pulse))
        exit_glow = _get_radial_glow(exit_radius, COL_ACCENT_MINT, exit_alpha)
        screen.blit(exit_glow, (cx - exit_radius, cy - exit_radius), special_flags=pygame.BLEND_ADD)
    finally:
        screen.set_clip(old_clip)


# ============================================================
# SPRITE LOADING (kept for backward compatibility)
# ============================================================

def load_sprite(name: str, size: int, cache: Dict[str, Optional["pygame.Surface"]]) -> Optional["pygame.Surface"]:
    if name in cache:
        return cache[name]
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(project_root, "assets", f"{name}.png")
    if not os.path.exists(path):
        cache[name] = None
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

    path1, _ = astar(grid, grid.start, grid.vault)
    if not path1:
        return []
    path2, _ = astar(grid, grid.vault, grid.exit)
    if not path2:
        return path1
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
    focus_row: int = 0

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
    color = COL_AUDIO_ON if is_on else COL_AUDIO_OFF
    label_surf = font.render(text, True, color)
    label_rect = label_surf.get_rect(midright=(right_x, center_y))
    screen.blit(label_surf, label_rect)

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
        entries.append((level, archetype, f"{width}x{height}"))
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
    anim_time: float = 0.0,
) -> Dict[str, "pygame.Rect"]:
    """Draw the SNEAKOUT-inspired tactical start menu screen and return clickable rects."""
    draw_tactical_grid_bg(screen)
    w, h = screen.get_size()
    if focus_row is None:
        focus_row = selected_idx

    rects: Dict[str, pygame.Rect] = {}

    # Top nav bar
    nav_rects = draw_top_nav_bar(
        screen,
        active_tab="OPERATIONS",
        music_on=music_on,
        music_text=music_text or ("MUSIC ON" if music_on else "MUSIC OFF"),
        height=NAV_BAR_H,
    )
    rects.update(nav_rects)

    # Content area between top bar and bottom info cards
    content_top = NAV_BAR_H + 22
    content_bottom = h - BOTTOM_CARDS_H - 18
    content_h = max(300, content_bottom - content_top)

    left_x = 46
    left_w = min(440, int(w * 0.40))
    right_x = left_x + left_w + 36
    right_w = max(260, w - right_x - 36)

    # --- LEFT COLUMN ---
    eyebrow_font = get_font(11, bold=True, mono=True)
    hero_font = get_font(72, bold=True)
    body_font = get_font(14)
    chip_font = get_font(11, bold=True, mono=True)
    btn_font = get_font(13, bold=True, mono=True)
    small_mono = get_font(11, mono=True)

    y = content_top + 10
    pygame.draw.circle(screen, COL_ACCENT_LIME, (left_x + 4, y + 6), 3)
    screen.blit(eyebrow_font.render("TACTICAL STEALTH SIM", True, COL_ACCENT_LIME), (left_x + 14, y))

    y += 22
    s1 = hero_font.render("SNEAK", True, COL_TEXT_PRIMARY)
    s2 = hero_font.render("OUT.", True, COL_ACCENT_LIME)
    screen.blit(s1, (left_x, y))
    y += int(s1.get_height() * 0.84)
    screen.blit(s2, (left_x, y))
    y += s2.get_height() + 12

    tagline = [
        "Get in. Grab the key. Get out. Every move",
        "leaves a trace, and the guards learn how you move.",
    ]
    for line in tagline:
        screen.blit(body_font.render(line, True, COL_TEXT_SECONDARY), (left_x, y))
        y += 20

    # --- MAP / SECTOR SELECTOR CHIPS ---
    y += 18
    screen.blit(small_mono.render("SELECT OPERATION MAP", True, COL_TEXT_DIM), (left_x, y))
    y += 18
    chip_cols = 2
    chip_gap = 8
    chip_w = (left_w - chip_gap) // chip_cols
    chip_h = 34
    for i, (level_num, archetype, size_str) in enumerate(level_entries):
        col_i = i % chip_cols
        row_i = i // chip_cols
        cx = left_x + col_i * (chip_w + chip_gap)
        cy = y + row_i * (chip_h + 6)
        r = pygame.Rect(cx, cy, chip_w, chip_h)
        is_sel = (selected_idx == i)
        is_foc = (focus_row == i)
        pygame.draw.rect(
            screen,
            COL_MENU_HIGHLIGHT_BG if (is_sel or is_foc) else COL_SURFACE_ALT,
            r,
            border_radius=4,
        )
        border_col = COL_ACCENT_LIME if is_sel else (COL_BORDER_BRIGHT if is_foc else COL_BORDER)
        pygame.draw.rect(screen, border_col, r, 1 if not is_sel else 2, border_radius=4)
        _, map_title, _ = get_sector_meta(level_num)
        label_txt = f"{level_num:02d} {map_title}"
        lbl_col = COL_ACCENT_LIME if is_sel else COL_TEXT_PRIMARY
        screen.blit(chip_font.render(label_txt, True, lbl_col), (r.left + 10, r.top + 9))
        sz_surf = get_font(10, mono=True).render(size_str, True, COL_TEXT_DIM)
        screen.blit(sz_surf, (r.right - sz_surf.get_width() - 8, r.top + 11))
        rects[f"level_{i}"] = r

    num_rows = (len(level_entries) + chip_cols - 1) // chip_cols
    y += num_rows * (chip_h + 6) + 12

    # --- MODE & ROUNDS BAR ---
    mode_spec = MENU_MODES[mode_idx % len(MENU_MODES)]
    is_bot_mode = mode_spec.key != MODE_HUMAN
    mode_focused = (focus_row == len(level_entries))
    mode_w = int(left_w * (0.64 if is_bot_mode else 1.0))
    mode_rect = pygame.Rect(left_x, y, mode_w, 34)
    pygame.draw.rect(screen, COL_SURFACE_ALT, mode_rect, border_radius=4)
    pygame.draw.rect(screen, COL_ACCENT_LIME if mode_focused else COL_BORDER, mode_rect, 1, border_radius=4)
    screen.blit(small_mono.render("MODE:", True, COL_TEXT_DIM), (mode_rect.left + 10, mode_rect.top + 10))
    mv_col = COL_ACCENT_AMBER if is_bot_mode else COL_TEXT_PRIMARY
    mv_surf = chip_font.render(f"<  {mode_spec.label}  >", True, mv_col)
    screen.blit(mv_surf, (mode_rect.right - mv_surf.get_width() - 10, mode_rect.top + 9))
    rects["mode"] = mode_rect

    if is_bot_mode:
        rounds_focused = (focus_row == len(level_entries) + 1)
        rnd_rect = pygame.Rect(mode_rect.right + 8, y, left_w - mode_w - 8, 34)
        pygame.draw.rect(screen, COL_SURFACE_ALT, rnd_rect, border_radius=4)
        pygame.draw.rect(screen, COL_ACCENT_LIME if rounds_focused else COL_BORDER, rnd_rect, 1, border_radius=4)
        rv_surf = chip_font.render(f"RND: {demo_rounds}", True, COL_ACCENT_AMBER)
        screen.blit(rv_surf, rv_surf.get_rect(center=rnd_rect.center))
        rects["rounds"] = rnd_rect

    y += 50

    # --- PRIMARY CTA BUTTONS ---
    start_rect = pygame.Rect(left_x, y, 200, 44)
    pygame.draw.rect(screen, COL_ACCENT_LIME, start_rect, border_radius=4)
    st_surf = btn_font.render("START MISSION   >", True, COL_VOID)
    screen.blit(st_surf, st_surf.get_rect(center=start_rect.center))
    rects["start"] = start_rect

    guide_rect = pygame.Rect(start_rect.right + 12, y, 146, 44)
    pygame.draw.rect(screen, COL_SURFACE_ALT, guide_rect, border_radius=4)
    pygame.draw.rect(screen, COL_BORDER_BRIGHT, guide_rect, 1, border_radius=4)
    gd_surf = btn_font.render("FIELD GUIDE", True, COL_TEXT_PRIMARY)
    screen.blit(gd_surf, gd_surf.get_rect(center=guide_rect.center))
    rects["field_guide_btn"] = guide_rect

    # --- RIGHT COLUMN: ISOMETRIC PREVIEW ---
    sel_level, sel_arch, sel_size = level_entries[selected_idx % len(level_entries)]
    sec_code, sec_title, _ = get_sector_meta(sel_level)
    preview_rect = pygame.Rect(right_x, content_top + 6, right_w, content_h - 12)
    draw_isometric_preview(screen, preview_rect, anim_time, f"{sec_code} / {sec_title} FACILITY")

    # --- BOTTOM 3 INFO CARDS ---
    draw_bottom_info_cards(
        screen,
        sel_level,
        sel_arch,
        sel_size,
        height=BOTTOM_CARDS_H,
        controls_hint="WASD / Arrows / Click to move",
        threat_hint="Guards learn your routes",
    )

    return rects


def handle_menu_state_event(
    event: "pygame.event.Event",
    state: MenuState,
    level_entries: List[Tuple[int, str, str]],
) -> Tuple[Optional[int], Optional[int]]:
    """Handle a menu KEYDOWN event, mutating state in place."""
    if event.type != pygame.KEYDOWN:
        return None, None

    num_levels = len(level_entries)
    total_rows = num_levels + 2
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
    """Legacy helper kept for backward compatibility."""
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
    if seed is None:
        seed = random.randint(0, 2**31 - 1)
    return Game(level=level, seed=seed)


def window_size(grid: Grid, tile: int = TILE) -> Tuple[int, int]:
    """Calculate compact window size (kept compatible with tests)."""
    map_w = grid.width * tile
    map_h = grid.height * tile
    return map_w + PANEL_W, map_h + TIMELINE_H


# ============================================================
# MAP & ENTITY RENDERING (Tactical 3D-Bevel Blocks + Visible Key)
# ============================================================

def draw_map(screen: "pygame.Surface", game: Game, sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None,
             tile: int = TILE, origin: Tuple[int, int] = (0, 0), seed: int = 0,
             pulse_t: float = 0.0) -> None:
    """Draw the tactical stealth map with beveled server-rack walls, visible key, and glowing exit."""
    grid = game.grid
    got_key = game.got_key
    ox, oy = origin

    for y in range(grid.height):
        for x in range(grid.width):
            pos = (x, y)
            rect = pygame.Rect(ox + x * tile, oy + y * tile, tile, tile)

            if pos in grid.walls:
                # 3D-extruded tactical server block wall
                pygame.draw.rect(screen, (20, 25, 31), rect)
                bevel_h = max(3, tile // 4)
                top_rect = pygame.Rect(rect.left, rect.top, rect.w, max(4, rect.h - bevel_h))
                pygame.draw.rect(screen, (40, 48, 59), top_rect)
                pygame.draw.line(screen, (58, 69, 82), (top_rect.left, top_rect.top), (top_rect.right - 1, top_rect.top), 1)
                pygame.draw.line(screen, (52, 62, 74), (top_rect.left, top_rect.bottom - 1), (top_rect.right - 1, top_rect.bottom - 1), 1)
                # Subtle server vent line on front face
                if tile >= 18 and (x + y * 3) % 5 == 0:
                    vent_y = top_rect.bottom + max(1, (rect.bottom - top_rect.bottom) // 2)
                    pygame.draw.line(screen, (54, 65, 78), (rect.left + 4, vent_y), (rect.right - 5, vent_y), 1)
            else:
                floor_col = (20, 25, 31) if (x + y) % 2 == 0 else (17, 22, 27)
                pygame.draw.rect(screen, floor_col, rect)
                pygame.draw.rect(screen, COL_GRID_LINE, rect, 1)

                if pos == grid.start:
                    inner = rect.inflate(-max(4, tile // 4), -max(4, tile // 4))
                    pygame.draw.rect(screen, (30, 52, 72), inner, 1, border_radius=2)
                elif pos == grid.vault and not got_key:
                    draw_key_icon(screen, rect.centerx, rect.centery, size=max(14, int(tile * 0.78)), color=COL_ACCENT_LIME, pulse_t=pulse_t)
                elif pos == grid.exit:
                    draw_exit_door_icon(screen, rect, unlocked=got_key, pulse_t=pulse_t)


def draw_entities(screen: "pygame.Surface", game: Game, player_pos: Position,
                  sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None,
                  tile: int = TILE, origin: Tuple[int, int] = (0, 0),
                  time: float = 0.0) -> None:
    """Draw tactical stealth operative (lime ring) and adaptive guards (crimson/amber)."""
    if pygame is None:
        return

    ox, oy = origin

    # --- PLAYER (lime stealth operative) ---
    px = ox + player_pos[0] * tile + tile // 2
    py = oy + player_pos[1] * tile + tile // 2
    pr = max(5, tile // 2 - 4)

    glow_r = pr + 6
    pglow = _get_radial_glow(glow_r, COL_ACCENT_LIME, 85)
    screen.blit(pglow, (px - glow_r, py - glow_r), special_flags=pygame.BLEND_ADD)

    pygame.draw.circle(screen, COL_VOID, (px, py), pr + 1)
    pygame.draw.circle(screen, COL_ACCENT_LIME, (px, py), pr, 2)
    pygame.draw.circle(screen, COL_ACCENT_LIME, (px, py), max(3, pr - 4))
    # Tiny key dot badge when carrying key
    if game.got_key:
        pygame.draw.circle(screen, COL_ACCENT_MINT, (px + pr - 1, py - pr + 1), max(2, tile // 10))

    # --- ENEMIES ---
    font = get_font(max(10, tile // 2 - 1), bold=True, mono=True)
    for i, enemy in enumerate(game.enemies):
        ex = ox + enemy.position[0] * tile + tile // 2
        ey = oy + enemy.position[1] * tile + tile // 2
        er = max(5, tile // 2 - 4)

        state_val = enemy.state.value
        if state_val == "patrol":
            state_color = COL_ENEMY_PATROL
            state_letter = "P"
            glow_base = 70
        elif state_val == "chase":
            state_color = COL_ENEMY_CHASE
            state_letter = "C"
            glow_base = 125
        elif state_val == "flank":
            state_color = COL_ENEMY_FLANK
            state_letter = "F"
            glow_base = 95
        else:
            state_color = COL_ENEMIES[i % len(COL_ENEMIES)]
            state_letter = "?"
            glow_base = 60

        pulse = (math.sin(time * 4.2) + 1) / 2
        glow_r = er + 6
        eglow = _get_radial_glow(glow_r, state_color, int(glow_base * (0.55 + 0.45 * pulse)))
        screen.blit(eglow, (ex - glow_r, ey - glow_r), special_flags=pygame.BLEND_ADD)

        pygame.draw.circle(screen, (28, 12, 16), (ex, ey), er)
        pygame.draw.circle(screen, state_color, (ex, ey), er, 2)
        lbl = font.render(state_letter, True, state_color)
        screen.blit(lbl, lbl.get_rect(center=(ex, ey)))


# ============================================================
# TACTICAL LEFT MISSION SIDEBAR (gameplay)
# ============================================================

def _draw_tactical_sidebar(
    screen: "pygame.Surface",
    sidebar_rect: "pygame.Rect",
    game: Game,
    player_pos: Position,
    show_vision: bool,
    show_heatmap: bool,
    show_enemy_paths: bool,
    demo_driver: Optional[BotDriver] = None,
) -> Dict[str, "pygame.Rect"]:
    """Draw the SNEAKOUT-style left mission sidebar and return clickable rects."""
    rects: Dict[str, pygame.Rect] = {}
    pygame.draw.rect(screen, COL_SURFACE, sidebar_rect)
    pygame.draw.line(screen, COL_BORDER, (sidebar_rect.right - 1, sidebar_rect.top), (sidebar_rect.right - 1, sidebar_rect.bottom), 1)

    x = sidebar_rect.left + 20
    w = sidebar_rect.w - 40
    y = sidebar_rect.top + 18

    eyebrow_font = get_font(10, bold=True, mono=True)
    title_font = get_font(34, bold=True)
    sub_font = get_font(11, mono=True)
    obj_font = get_font(13)
    btn_font = get_font(11, bold=True, mono=True)

    sec_code, map_title, _ = get_sector_meta(game.level_obj.level_number)
    mission_label = "DEMO IN PROGRESS" if demo_driver is not None else "MISSION IN PROGRESS"
    dot_col = COL_ACCENT_AMBER if demo_driver is not None else COL_ACCENT_LIME
    pygame.draw.circle(screen, dot_col, (x + 4, y + 6), 3)
    screen.blit(eyebrow_font.render(mission_label, True, dot_col), (x + 12, y))
    y += 18

    screen.blit(title_font.render(map_title, True, COL_TEXT_PRIMARY), (x, y))
    y += 40

    round_num = game.round_number + 1
    screen.blit(sub_font.render(f"{sec_code} / ROUND {round_num:02d}", True, COL_TEXT_DIM), (x, y))
    y += 22
    pygame.draw.line(screen, COL_BORDER, (x, y), (x + w, y), 1)
    y += 14

    # Objectives checklist
    objs = [
        ("Grab the vault key", game.got_key, COL_ACCENT_LIME),
        ("Reach extraction", False, COL_ACCENT_MINT),
    ]
    for label, done, col in objs:
        box = pygame.Rect(x, y + 2, 13, 13)
        pygame.draw.rect(screen, col if done else COL_SURFACE_ALT, box, border_radius=2)
        pygame.draw.rect(screen, col if done else COL_BORDER_BRIGHT, box, 1, border_radius=2)
        if done:
            pygame.draw.line(screen, COL_VOID, (box.left + 3, box.centery), (box.centerx - 1, box.bottom - 3), 2)
            pygame.draw.line(screen, COL_VOID, (box.centerx - 1, box.bottom - 3), (box.right - 2, box.top + 3), 2)
        screen.blit(obj_font.render(label, True, COL_TEXT_PRIMARY if not done else COL_TEXT_DIM), (x + 22, y))
        y += 24

    y += 6
    # Detection meter based on nearest guard distance / state
    min_dist = 99
    any_chase = False
    for enemy in game.enemies:
        d = abs(enemy.position[0] - player_pos[0]) + abs(enemy.position[1] - player_pos[1])
        if d < min_dist:
            min_dist = d
        if enemy.state.value == "chase":
            any_chase = True
    threat = 1.0 if any_chase else max(0.05, min(1.0, 1.0 - (min_dist - 1) / 10.0))
    det_col = COL_ACCENT_RED if (any_chase or threat > 0.65) else (COL_ACCENT_AMBER if threat > 0.35 else COL_ACCENT_MINT)
    det_lbl = "HUNTED" if any_chase else ("HIGH" if threat > 0.65 else ("ELEVATED" if threat > 0.35 else "LOW"))

    screen.blit(eyebrow_font.render("DETECTION", True, COL_TEXT_DIM), (x, y))
    dl_surf = eyebrow_font.render(det_lbl, True, det_col)
    screen.blit(dl_surf, (x + w - dl_surf.get_width(), y))
    y += 16
    bar_bg = pygame.Rect(x, y, w, 6)
    pygame.draw.rect(screen, COL_SURFACE_ALT, bar_bg, border_radius=3)
    fill_w = max(4, int(w * threat))
    pygame.draw.rect(screen, det_col, (x, y, fill_w, 6), border_radius=3)
    y += 16

    status_msg = "Key acquired. Reach exit." if game.got_key else "Locate the glowing key."
    if any_chase:
        status_msg = "Alert! Break line of sight."
    screen.blit(sub_font.render(status_msg, True, COL_TEXT_SECONDARY), (x, y))
    y += 24

    # Toggle buttons row: VISION | HEATMAP | PATHS
    gap = 6
    bw = (w - gap * 2) // 3
    toggles = [
        ("VISION", "toggle_vision", show_vision),
        ("MAP", "toggle_heatmap", show_heatmap),
        ("PATHS", "toggle_paths", show_enemy_paths),
    ]
    for i, (lbl, key, is_on) in enumerate(toggles):
        br = pygame.Rect(x + i * (bw + gap), y, bw, 32)
        pygame.draw.rect(screen, (32, 39, 44) if is_on else COL_SURFACE_ALT, br, border_radius=3)
        pygame.draw.rect(screen, COL_ACCENT_LIME if is_on else COL_BORDER, br, 1, border_radius=3)
        s = btn_font.render(lbl, True, COL_ACCENT_LIME if is_on else COL_TEXT_SECONDARY)
        screen.blit(s, s.get_rect(center=br.center))
        rects[key] = br
    y += 46

    # Enemy roster compact strip
    screen.blit(eyebrow_font.render(f"GUARDS ({len(game.enemies)})  ·  TURN {game.turn_count:02d}", True, COL_TEXT_DIM), (x, y))
    y += 16
    for i, enemy in enumerate(game.enemies[:4]):
        sv = enemy.state.value.upper()
        ec = COL_ENEMY_CHASE if sv == "CHASE" else (COL_ENEMY_FLANK if sv == "FLANK" else COL_ENEMY_PATROL)
        pygame.draw.circle(screen, ec, (x + 5, y + 6), 3)
        screen.blit(sub_font.render(f"G{i+1}", True, COL_TEXT_PRIMARY), (x + 14, y))
        st_s = sub_font.render(sv, True, ec)
        screen.blit(st_s, (x + w - st_s.get_width(), y))
        y += 16

    # Demo progress strip if in demo mode
    if demo_driver is not None:
        y += 6
        pygame.draw.line(screen, COL_BORDER, (x, y), (x + w, y), 1)
        y += 8
        screen.blit(eyebrow_font.render(f"DEMO: {demo_driver.mode.upper()} ({len(demo_driver.results)}/{demo_driver.total_rounds})", True, COL_ACCENT_AMBER), (x, y))
        y += 16
        sq = 9
        sg = 2
        per_row = max(1, w // (sq + sg))
        for idx in range(demo_driver.total_rounds):
            rx = x + (idx % per_row) * (sq + sg)
            ry = y + (idx // per_row) * (sq + sg)
            col = COL_SURFACE_ALT
            if idx < len(demo_driver.results):
                col = COL_ACCENT_MINT if demo_driver.results[idx] == "escaped" else COL_ACCENT_RED
            pygame.draw.rect(screen, col, (rx, ry, sq, sq), border_radius=1)

    # Bottom directional pad: [←] [↑] [↓] [→] [WAIT]
    pad_y = sidebar_rect.bottom - 52
    btn_s = 34
    p_gap = 6
    pad_items = [
        ("<", "move_left", btn_s),
        ("^", "move_up", btn_s),
        ("v", "move_down", btn_s),
        (">", "move_right", btn_s),
        ("WAIT", "move_wait", max(52, w - 4 * (btn_s + p_gap))),
    ]
    cx = x
    for lbl, key, bw_i in pad_items:
        pr = pygame.Rect(cx, pad_y, bw_i, btn_s)
        pygame.draw.rect(screen, COL_SURFACE_ALT, pr, border_radius=3)
        pygame.draw.rect(screen, COL_BORDER_BRIGHT, pr, 1, border_radius=3)
        s = btn_font.render(lbl, True, COL_TEXT_PRIMARY)
        screen.blit(s, s.get_rect(center=pr.center))
        rects[key] = pr
        cx += bw_i + p_gap

    return rects


# ============================================================
# LEGACY STATUS BAR / BANNER (kept for tests & compatibility)
# ============================================================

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
    status_text = demo_text if demo_text else f"Round {game.round_number + 1}   Turn {game.turn_count}   {key_status}"
    status_color = COL_DEMO_STATUS if demo_text else COL_STATUS_TEXT
    screen.blit(font.render(status_text, True, status_color), (ox + 10, oy + map_h + 7))
    if music_text:
        _draw_speaker_indicator(screen, music_text, ox + map_w - 14, oy + map_h + 14, music_on, font)


def draw_banner(screen: "pygame.Surface", game: Game, caught: bool, escaped: bool) -> None:
    if pygame is None:
        return
    w, h = screen.get_size()
    overlay = pygame.Surface((w, h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    screen.blit(overlay, (0, 0))
    font = get_font(48, bold=True)
    main_text = "SIGNAL LOST" if caught else "EXTRACTED"
    color = COL_CAUGHT if caught else COL_ESCAPED
    s = font.render(main_text, True, color)
    screen.blit(s, s.get_rect(center=(w // 2, h // 2 - 20)))


def draw_round_end_menu(screen: "pygame.Surface", game: Game, caught: bool, escaped: bool) -> None:
    sec_code, map_title, _ = get_sector_meta(game.level_obj.level_number)
    draw_round_end_modal(screen, f"{sec_code} / {map_title}", caught, game.turn_count, game.round_number + 1, game.got_key)


# ============================================================
# MAIN GAME LOOP
# ============================================================

def run(
    level: int = 1,
    seed: Optional[int] = None,
    demo_mode: Optional[str] = None,
    demo_rounds: int = DEMO_DEFAULT_ROUNDS,
    demo_speed: int = DEMO_DEFAULT_SPEED,
    max_seconds: Optional[float] = None,
    screenshot_path: Optional[str] = None,
) -> None:
    """Open the Pygame window and run the main game loop with SNEAKOUT tactical UI."""
    if pygame is None:
        raise RuntimeError("pygame not installed. Install with: pip install pygame")

    is_headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
    pygame.init()
    if is_headless:
        pygame.display.init()

    # Background music & procedural SFX
    music = MusicPlayer()
    music.play(loops=-1)
    sfx = SoundFX(enabled=True)

    level_entries = build_menu_level_entries()
    initial_level_idx = level - 1 if 1 <= level <= len(level_entries) else 0
    menu_state = MenuState(
        level_idx=initial_level_idx,
        mode_idx=0,
        demo_rounds=max(DEMO_MIN_ROUNDS, min(DEMO_MAX_ROUNDS, int(demo_rounds))),
        focus_row=initial_level_idx,
    )
    in_menu = True

    # Modal state
    active_modal: Optional[str] = None  # None | "field_guide" | "settings"

    # Session state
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

    show_heatmap = False
    show_enemy_paths = False
    show_vision = True
    show_replay = False
    show_results = False
    player_path: List[Position] = []
    optimal_path: List[Position] = []
    replay_player = None

    # Clickable hit-test caches updated each frame
    menu_rects: Dict[str, pygame.Rect] = {}
    nav_rects: Dict[str, pygame.Rect] = {}
    sidebar_rects: Dict[str, pygame.Rect] = {}
    modal_rects: Dict[str, pygame.Rect] = {}
    round_end_rects: Dict[str, pygame.Rect] = {}

    start_time = time.time()
    clock = pygame.time.Clock()
    running = True

    win_w, win_h = MENU_WIDTH, MENU_HEIGHT
    screen = pygame.display.set_mode((win_w, win_h))
    pygame.display.set_caption("SNEAKOUT · Adaptive Enemies")

    def _return_to_menu() -> None:
        nonlocal in_menu, demo_driver, show_round_end_menu, show_replay, replay_player
        nonlocal round_ended, active_modal, screen
        in_menu = True
        demo_driver = None
        show_round_end_menu = False
        show_replay = False
        replay_player = None
        round_ended = False
        active_modal = None
        OVERLAYS["replay"] = False
        screen = pygame.display.set_mode((MENU_WIDTH, MENU_HEIGHT))
        pygame.display.set_caption("SNEAKOUT · Adaptive Enemies")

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
        nonlocal player_path, optimal_path, replay_player, active_modal
        nonlocal active_level, active_seed, active_mode, active_demo_rounds, active_demo_speed

        in_menu = False
        active_modal = None
        active_level = chosen_level
        active_seed = chosen_seed
        active_mode = mode_key
        active_demo_rounds = rounds_count
        active_demo_speed = speed_val

        game = make_game(chosen_level, chosen_seed)

        play_w, play_h = 1280, 760
        avail_w = play_w - PANEL_W - 28
        avail_h = play_h - NAV_BAR_H - BOTTOM_CARDS_H - 28
        tile = max(14, min(36, min(avail_w // max(1, game.grid.width), avail_h // max(1, game.grid.height))))

        screen = pygame.display.set_mode((play_w, play_h))
        _, map_title, _ = get_sector_meta(chosen_level)
        suffix = f" [DEMO: {mode_key}]" if mode_key in DEMO_BOT_MODES else ""
        pygame.display.set_caption(f"SNEAKOUT · {map_title}{suffix}")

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

    def _try_move(dx: int, dy: int) -> None:
        nonlocal player_pos, round_ended, caught, escaped, show_round_end_menu, last_result
        if game is None or round_ended or demo_driver is not None:
            return
        target = (player_pos[0] + dx, player_pos[1] + dy)
        if game.grid.is_walkable(target):
            had_key = game.got_key
            game._last_player_pos = player_pos
            caught_now, got_key_now, escaped_now = game.step(target)
            player_pos = target
            player_path.append(player_pos)
            caught = caught_now
            escaped = escaped_now
            round_ended = caught or escaped
            recorder.record(game)

            if not had_key and got_key_now:
                sfx.play("key")
            elif not round_ended:
                sfx.play("step")

            if round_ended:
                show_round_end_menu = True
                result = "caught" if caught else "escaped"
                sfx.play("caught" if caught else "escaped")
                recorder.finish_round(game, result)
                last_result = result

    def _next_round() -> None:
        nonlocal player_pos, round_ended, caught, escaped, show_round_end_menu, player_path
        if game is None:
            return
        game.reset_enemies()
        player_pos = game.grid.start
        round_ended = False
        caught = False
        escaped = False
        show_round_end_menu = False
        player_path = [player_pos]
        recorder.start_round(game)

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

                # --- MOUSE HANDLING ---
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pos = event.pos

                    # Active modal clicks take priority
                    if active_modal == "field_guide":
                        if modal_rects.get("close") and modal_rects["close"].collidepoint(pos):
                            sfx.play("click")
                            active_modal = None
                        continue

                    if active_modal == "settings":
                        if modal_rects.get("close") and modal_rects["close"].collidepoint(pos):
                            sfx.play("click")
                            active_modal = None
                        elif modal_rects.get("toggle_sfx") and modal_rects["toggle_sfx"].collidepoint(pos):
                            sfx.toggle()
                            sfx.play("click")
                        elif modal_rects.get("toggle_music") and modal_rects["toggle_music"].collidepoint(pos):
                            music.toggle_mute()
                            sfx.play("click")
                        elif modal_rects.get("toggle_vision") and modal_rects["toggle_vision"].collidepoint(pos):
                            show_vision = not show_vision
                            OVERLAYS["vision"] = show_vision
                            sfx.play("click")
                        elif modal_rects.get("toggle_heatmap") and modal_rects["toggle_heatmap"].collidepoint(pos):
                            show_heatmap = not show_heatmap
                            OVERLAYS["heatmap"] = show_heatmap
                            sfx.play("click")
                        elif modal_rects.get("toggle_paths") and modal_rects["toggle_paths"].collidepoint(pos):
                            show_enemy_paths = not show_enemy_paths
                            OVERLAYS["enemy_paths"] = show_enemy_paths
                            sfx.play("click")
                        elif modal_rects.get("vol_down") and modal_rects["vol_down"].collidepoint(pos):
                            music.adjust_volume(-MUSIC_VOLUME_STEP)
                            sfx.play("click")
                        elif modal_rects.get("vol_up") and modal_rects["vol_up"].collidepoint(pos):
                            music.adjust_volume(MUSIC_VOLUME_STEP)
                            sfx.play("click")
                        continue

                    # Top nav bar clicks
                    active_nav = nav_rects if not in_menu else menu_rects
                    if active_nav.get("field_guide") and active_nav["field_guide"].collidepoint(pos):
                        sfx.play("click")
                        active_modal = "field_guide"
                        continue
                    if active_nav.get("settings") and active_nav["settings"].collidepoint(pos):
                        sfx.play("click")
                        active_modal = "settings"
                        continue
                    if active_nav.get("music") and active_nav["music"].collidepoint(pos):
                        music.toggle_mute()
                        sfx.play("click")
                        continue
                    if active_nav.get("operations") and active_nav["operations"].collidepoint(pos):
                        if not in_menu:
                            sfx.play("click")
                            _return_to_menu()
                        continue

                    if in_menu:
                        for i in range(len(level_entries)):
                            lr = menu_rects.get(f"level_{i}")
                            if lr and lr.collidepoint(pos):
                                menu_state.level_idx = i
                                menu_state.focus_row = i
                                sfx.play("click")
                                break
                        else:
                            if menu_rects.get("mode") and menu_rects["mode"].collidepoint(pos):
                                menu_state.mode_idx = (menu_state.mode_idx + 1) % len(MENU_MODES)
                                sfx.play("click")
                            elif menu_rects.get("rounds") and menu_rects["rounds"].collidepoint(pos):
                                nxt = menu_state.demo_rounds + DEMO_ROUNDS_STEP
                                menu_state.demo_rounds = DEMO_MIN_ROUNDS if nxt > DEMO_MAX_ROUNDS else nxt
                                sfx.play("click")
                            elif menu_rects.get("start") and menu_rects["start"].collidepoint(pos):
                                sfx.play("click")
                                lvl_num, _, _ = level_entries[menu_state.level_idx]
                                _start_session(lvl_num, None, menu_state.mode_key, menu_state.demo_rounds, active_demo_speed)
                            elif menu_rects.get("field_guide_btn") and menu_rects["field_guide_btn"].collidepoint(pos):
                                sfx.play("click")
                                active_modal = "field_guide"
                        continue

                    # Round end modal clicks
                    if show_round_end_menu and round_end_rects:
                        if round_end_rects.get("next_round") and round_end_rects["next_round"].collidepoint(pos):
                            sfx.play("click")
                            _next_round()
                        elif round_end_rects.get("main_menu") and round_end_rects["main_menu"].collidepoint(pos):
                            sfx.play("click")
                            _return_to_menu()
                        continue

                    # Sidebar clicks during gameplay
                    if sidebar_rects.get("toggle_vision") and sidebar_rects["toggle_vision"].collidepoint(pos):
                        show_vision = not show_vision
                        OVERLAYS["vision"] = show_vision
                        sfx.play("click")
                    elif sidebar_rects.get("toggle_heatmap") and sidebar_rects["toggle_heatmap"].collidepoint(pos):
                        show_heatmap = not show_heatmap
                        OVERLAYS["heatmap"] = show_heatmap
                        sfx.play("click")
                    elif sidebar_rects.get("toggle_paths") and sidebar_rects["toggle_paths"].collidepoint(pos):
                        show_enemy_paths = not show_enemy_paths
                        OVERLAYS["enemy_paths"] = show_enemy_paths
                        sfx.play("click")
                    elif sidebar_rects.get("move_left") and sidebar_rects["move_left"].collidepoint(pos):
                        _try_move(-1, 0)
                    elif sidebar_rects.get("move_right") and sidebar_rects["move_right"].collidepoint(pos):
                        _try_move(1, 0)
                    elif sidebar_rects.get("move_up") and sidebar_rects["move_up"].collidepoint(pos):
                        _try_move(0, -1)
                    elif sidebar_rects.get("move_down") and sidebar_rects["move_down"].collidepoint(pos):
                        _try_move(0, 1)
                    elif sidebar_rects.get("move_wait") and sidebar_rects["move_wait"].collidepoint(pos):
                        _try_move(0, 0)
                    continue

                if event.type != pygame.KEYDOWN:
                    continue

                # Close modals with ESC / F1 / O
                if active_modal is not None:
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_F1, pygame.K_o):
                        active_modal = None
                        sfx.play("click")
                    continue

                if event.key == pygame.K_F1:
                    active_modal = "field_guide"
                    sfx.play("click")
                    continue
                if event.key == pygame.K_o:
                    active_modal = "settings"
                    sfx.play("click")
                    continue

                # 1. Start Menu
                if in_menu:
                    if _handle_audio_key(event.key, music):
                        continue
                    chosen_level, chosen_seed = handle_menu_state_event(event, menu_state, level_entries)
                    if chosen_level == -1:
                        running = False
                        continue
                    if chosen_level is not None:
                        sfx.play("click")
                        _start_session(chosen_level, chosen_seed, menu_state.mode_key, menu_state.demo_rounds, active_demo_speed)
                    continue

                # 2. Replay overlay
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
                            _start_session(active_level, active_seed, demo_driver.mode, active_demo_rounds, demo_driver.speed)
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
                        _start_session(active_level, active_seed, new_mode, active_demo_rounds, demo_driver.speed)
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

                # 4. Human mode round end menu
                if show_round_end_menu or round_ended:
                    if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                        _handle_audio_key(event.key, music)
                        continue
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        sfx.play("click")
                        _next_round()
                    elif event.key == pygame.K_m:
                        _return_to_menu()
                    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
                    continue

                # 5. Human mode active gameplay
                if _handle_audio_key(event.key, music):
                    continue
                if event.key == pygame.K_ESCAPE:
                    _return_to_menu()
                elif event.key == pygame.K_q:
                    running = False
                elif event.key == pygame.K_r:
                    _next_round()
                elif event.key == TOGGLE_HEATMAP:
                    show_heatmap = not show_heatmap
                    OVERLAYS["heatmap"] = show_heatmap
                    sfx.play("click")
                elif event.key == TOGGLE_ENEMY_PATHS:
                    show_enemy_paths = not show_enemy_paths
                    OVERLAYS["enemy_paths"] = show_enemy_paths
                    sfx.play("click")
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
                    sfx.play("click")
                elif event.key in MOVE_KEYS:
                    dx, dy = MOVE_KEYS[event.key]
                    _try_move(dx, dy)

            # Update replay / demo
            if show_replay and replay_player:
                replay_player.update(dt)
            elif not in_menu and demo_driver is not None:
                demo_driver.update(dt, recorder=recorder)
                player_pos = demo_driver.player_pos
                last_result = demo_driver.last_result

            # --- RENDER ---
            music_on = (not music.muted) and music.available
            if in_menu:
                if screen.get_size() != (MENU_WIDTH, MENU_HEIGHT):
                    screen = pygame.display.set_mode((MENU_WIDTH, MENU_HEIGHT))
                menu_rects = draw_menu(
                    screen,
                    menu_state.level_idx,
                    level_entries,
                    mode_idx=menu_state.mode_idx,
                    demo_rounds=menu_state.demo_rounds,
                    focus_row=menu_state.focus_row,
                    music_text=music.status_text,
                    music_on=music_on,
                    anim_time=current_time,
                )
                sel_lvl, _, _ = level_entries[menu_state.level_idx]
                sec_code, sec_title, _ = get_sector_meta(sel_lvl)
                eyebrow = f"{sec_code} / {sec_title}"
            elif game is not None:
                sw, sh = screen.get_size()
                draw_tactical_grid_bg(screen)

                nav_rects = draw_top_nav_bar(
                    screen,
                    active_tab="OPERATIONS",
                    music_on=music_on,
                    music_text=music.status_text,
                    height=NAV_BAR_H,
                )

                sidebar_rect = pygame.Rect(0, NAV_BAR_H, PANEL_W, sh - NAV_BAR_H - BOTTOM_CARDS_H)
                sidebar_rects = _draw_tactical_sidebar(
                    screen,
                    sidebar_rect,
                    game,
                    player_pos=player_pos,
                    show_vision=show_vision,
                    show_heatmap=show_heatmap,
                    show_enemy_paths=show_enemy_paths,
                    demo_driver=demo_driver,
                )

                # Center the map in the remaining arena viewport
                grid = game.grid
                arena_rect = pygame.Rect(PANEL_W, NAV_BAR_H, sw - PANEL_W, sh - NAV_BAR_H - BOTTOM_CARDS_H)
                map_w = grid.width * tile
                map_h = grid.height * tile
                ox = arena_rect.left + (arena_rect.w - map_w) // 2
                oy = arena_rect.top + (arena_rect.h - map_h) // 2
                origin = (ox, oy)

                # Subtle frame behind the map board
                board_bg = pygame.Rect(ox - 6, oy - 6, map_w + 12, map_h + 12)
                pygame.draw.rect(screen, (11, 14, 18), board_bg, border_radius=4)
                pygame.draw.rect(screen, COL_BORDER_BRIGHT, board_bg, 1, border_radius=4)

                if show_results:
                    draw_results(screen, game, tile=tile, origin=origin)
                else:
                    draw_map(screen, game, sprites, tile, origin, game.level_obj.seed, pulse_t=current_time)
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
                    draw_vignette(screen, map_w, map_h, current_time, origin=origin)

                    if show_replay and replay_player:
                        font = pygame.font.Font(None, max(14, tile - 2))
                        small_font = pygame.font.Font(None, max(11, tile - 5))
                        draw_replay_overlay(screen, game, replay_player, tile, origin, font, small_font)

                # Bottom-right mini-map radar card
                minimap_rect = pygame.Rect(sw - MINIMAP_W - 18, arena_rect.bottom - MINIMAP_H - 14, MINIMAP_W, MINIMAP_H)
                draw_minimap(screen, minimap_rect, game, player_pos, show_heatmap=show_heatmap)

                # Bottom 3 info cards
                draw_bottom_info_cards(
                    screen,
                    game.level_obj.level_number,
                    game.level_obj.archetype,
                    f"{grid.width}x{grid.height}",
                    height=BOTTOM_CARDS_H,
                    controls_hint="WASD / Arrows / SPACE wait",
                    threat_hint="Guards learn your routes",
                )

                sec_code, sec_title, _ = get_sector_meta(game.level_obj.level_number)
                eyebrow = f"{sec_code} / {sec_title}"

                if demo_driver is not None:
                    if demo_driver.show_summary:
                        draw_demo_summary(screen, demo_driver, tile=tile, origin=origin)
                    elif demo_driver.round_ended:
                        draw_demo_banner(screen, demo_driver, tile=tile, origin=origin)
                elif round_ended:
                    round_end_rects = draw_round_end_modal(
                        screen, eyebrow, caught, game.turn_count, game.round_number + 1, game.got_key
                    )
                else:
                    round_end_rects = {}

            # Active modal overlays (Field Guide / Settings)
            if active_modal == "field_guide":
                modal_rects = draw_field_guide_modal(screen, eyebrow)
            elif active_modal == "settings":
                modal_rects = draw_settings_modal(
                    screen,
                    eyebrow,
                    sfx_on=sfx.enabled,
                    music_on=music_on,
                    music_volume=music.volume,
                    show_vision=show_vision,
                    show_heatmap=show_heatmap,
                    show_enemy_paths=show_enemy_paths,
                )
            else:
                modal_rects = {}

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

    sprites = init_sprite_cache()
    game = make_game(level, seed)
    tile = compute_tile_size(1280, 720, game.grid.width, game.grid.height)
    w, h = window_size(game.grid, tile)
    screen = pygame.Surface((w, h))

    player_pos = game.grid.start
    round_ended = False
    move_keys = list(MOVE_KEYS.keys())

    for step in range(num_steps):
        key = random.choice(move_keys)
        if round_ended:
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

        screen.fill(COL_FLOOR)
        draw_map(screen, game, sprites, tile, (0, 0), game.level_obj.seed, pulse_t=step * 0.1)
        draw_entities(screen, game, player_pos, sprites, tile, (0, 0), step * 0.1)
        draw_status_bar(screen, game, player_pos, tile, (0, 0))
        draw_panel(screen, game, player_pos=player_pos, tile=tile, origin=(0, 0))

    pygame.quit()


if __name__ == "__main__":
    lvl = 1
    sd = None
    if len(sys.argv) > 1:
        lvl = int(sys.argv[1])
    if len(sys.argv) > 2:
        sd = int(sys.argv[2])
    run(lvl, sd)
