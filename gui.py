"""Pygame GUI for the Adaptive Enemies game - playable version with plug-in support."""
from __future__ import annotations

import os
import sys
import random
from typing import Tuple, Optional, List, Dict

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from grid import Grid, Position
from game.engine import Game
from game.levels import get_archetype_for_level, get_map_size_for_level, get_num_levels

# Import constants from gui_constants
from gui_constants import (
    TILE, PANEL_W,
    COL_WALL, COL_FLOOR, COL_START, COL_VAULT, COL_EXIT,
    COL_PLAYER, COL_ENEMY_1, COL_ENEMY_2, COL_ENEMY_3, COL_ENEMIES,
    COL_PANEL_BG, COL_PANEL_TEXT, COL_PANEL_ACCENT, COL_CAUGHT, COL_ESCAPED,
    COL_STATUS_BG, COL_STATUS_TEXT, COL_GRID_LINE, COL_PANEL_BORDER, COL_STATUS_BORDER,
    _SPRITE_NAMES, MENU_TITLE, MENU_FONT_SIZE, MENU_ITEM_FONT_SIZE, MENU_SMALL_FONT_SIZE,
    HEATMAP_MIN_ALPHA, HEATMAP_MAX_ALPHA,
    HEATMAP_LEGEND_WIDTH, HEATMAP_LEGEND_HEIGHT, HEATMAP_LEGEND_PADDING,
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
    TOGGLE_PATH_COMPARISON = pygame.K_c  # C - path comparison (legacy)
else:
    MOVE_KEYS = {}
    TOGGLE_HEATMAP = TOGGLE_ENEMY_PATHS = TOGGLE_REPLAY = TOGGLE_RESULTS = TOGGLE_PATH_COMPARISON = None


# ============================================================
# OVERLAY REGISTRY - plug-in toggles
# ============================================================

OVERLAYS = {
    "heatmap": False,
    "enemy_paths": False,
    "replay": False,
    "results": False,
}


# ============================================================
# PLUG-IN IMPORTS (graceful fallback if module doesn't exist)
# ============================================================

# gui_heatmap.draw_heatmap(screen, game, tile=24, origin=(0, 0))
try:
    from gui_heatmap import draw_heatmap
except ImportError:
    def draw_heatmap(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_enemy_overlay.draw_enemy_overlay(screen, game, tile=24, origin=(0, 0))
try:
    from gui_enemy_overlay import draw_enemy_overlay
except ImportError:
    def draw_enemy_overlay(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_panel.draw_panel(screen, game, tile=24, origin=(0, 0))
try:
    from gui_panel import draw_panel as draw_panel_plugin
except ImportError:
    def draw_panel_plugin(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_results.draw_results(screen, game, tile=24, origin=(0, 0))
try:
    from gui_results import draw_results
except ImportError:
    def draw_results(screen, game, tile=24, origin=(0, 0)):
        pass

# gui_replay.recorder = Recorder() with record(game) and finish_round(result)
try:
    from gui_replay import recorder
except ImportError:
    class _DummyRecorder:
        def record(self, game):
            pass
        def finish_round(self, result):
            pass
    recorder = _DummyRecorder()


# ============================================================
# LEGACY OVERLAY FUNCTIONS (built-in, not plug-ins)
# ============================================================

def draw_heatmap_overlay(screen: "pygame.Surface", game: Game, player_pos: Position,
                          tile: int = 24, origin: Tuple[int, int] = (0, 0),
                          font: Optional["pygame.font.Font"] = None) -> None:
    """Draw the tracker probability heatmap overlay on the map with amber gradient."""
    grid = game.grid
    tracker = game.tracker

    prob_map = tracker.probability_map()
    if not prob_map:
        return

    ox, oy = origin

    def get_heat_color(prob: float) -> Tuple[int, int, int, int]:
        if prob <= 0.0:
            return (0, 0, 0, 0)
        alpha = int(HEATMAP_MIN_ALPHA + (HEATMAP_MAX_ALPHA - HEATMAP_MIN_ALPHA) * prob)

        # Amber/gold gradient: dark amber -> amber -> gold -> orange -> red
        if prob < 0.2:
            # Very dark amber
            t = prob / 0.2
            return (int(180 * t), int(120 * t), int(30 * t), alpha)
        elif prob < 0.4:
            # Amber
            t = (prob - 0.2) / 0.2
            return (180, int(120 + 60 * t), int(30 + 40 * t), alpha)
        elif prob < 0.6:
            # Gold
            t = (prob - 0.4) / 0.2
            return (int(180 + 40 * t), int(180 + 30 * t), int(70 - 20 * t), alpha)
        elif prob < 0.8:
            # Orange
            t = (prob - 0.6) / 0.2
            return (255, int(210 - 60 * t), int(50 - 30 * t), alpha)
        else:
            # Red (highest probability)
            t = (prob - 0.8) / 0.2
            return (255, int(150 - 80 * t), int(20 - 10 * t), alpha)

    for pos, prob in prob_map.items():
        if prob <= 0.0:
            continue
        x, y = pos
        rect = pygame.Rect(ox + x * tile, oy + y * tile, tile, tile)
        color = get_heat_color(prob)
        heat_surf = pygame.Surface((tile, tile), pygame.SRCALPHA)
        heat_surf.fill(color)
        screen.blit(heat_surf, rect)


def draw_heatmap_legend(screen: "pygame.Surface", x: int, y: int,
                         font: "pygame.font.Font", small_font: "pygame.font.Font") -> None:
    """Draw a small heatmap legend in the sidebar."""
    # Legend background
    legend_rect = pygame.Rect(x, y, HEATMAP_LEGEND_WIDTH, HEATMAP_LEGEND_HEIGHT)
    pygame.draw.rect(screen, COL_PANEL_BG, legend_rect)
    pygame.draw.rect(screen, COL_PANEL_BORDER, legend_rect, 1)

    # Title
    title = font.render("Heatmap (H)", True, COL_PANEL_ACCENT)
    screen.blit(title, (x + HEATMAP_LEGEND_PADDING, y + HEATMAP_LEGEND_PADDING))

    # Gradient bar
    bar_x = x + HEATMAP_LEGEND_PADDING
    bar_y = y + 35
    bar_w = HEATMAP_LEGEND_WIDTH - 2 * HEATMAP_LEGEND_PADDING
    bar_h = 20

    # Draw gradient segments
    segments = 20
    seg_w = bar_w // segments
    for i in range(segments):
        t = i / (segments - 1)
        prob = t
        if prob < 0.2:
            t2 = prob / 0.2
            color = (int(180 * t2), int(120 * t2), int(30 * t2))
        elif prob < 0.4:
            t2 = (prob - 0.2) / 0.2
            color = (180, int(120 + 60 * t2), int(30 + 40 * t2))
        elif prob < 0.6:
            t2 = (prob - 0.4) / 0.2
            color = (int(180 + 40 * t2), int(180 + 30 * t2), int(70 - 20 * t2))
        elif prob < 0.8:
            t2 = (prob - 0.6) / 0.2
            color = (255, int(210 - 60 * t2), int(50 - 30 * t2))
        else:
            t2 = (prob - 0.8) / 0.2
            color = (255, int(150 - 80 * t2), int(20 - 10 * t2))
        seg_rect = pygame.Rect(bar_x + i * seg_w, bar_y, seg_w + 1, bar_h)
        pygame.draw.rect(screen, color, seg_rect)

    pygame.draw.rect(screen, COL_PANEL_BORDER, (bar_x, bar_y, bar_w, bar_h), 1)

    # Labels
    low_label = small_font.render("Low", True, COL_PANEL_TEXT)
    high_label = small_font.render("High", True, COL_PANEL_TEXT)
    screen.blit(low_label, (bar_x, bar_y + bar_h + 4))
    screen.blit(high_label, (bar_x + bar_w - high_label.get_width(), bar_y + bar_h + 4))

    # Description
    desc_y = bar_y + bar_h + 22
    desc_lines = [
        "Shows predicted player",
        "position based on history.",
        "Amber = likely paths."
    ]
    for line in desc_lines:
        text = small_font.render(line, True, (160, 165, 175))
        screen.blit(text, (x + HEATMAP_LEGEND_PADDING, desc_y))
        desc_y += 18


def draw_path_comparison(screen: "pygame.Surface", game: Game, player_path: List[Position],
                          optimal_path: List[Position], tile: int = 24, origin: Tuple[int, int] = (0, 0)) -> None:
    """Draw both player path and optimal path for comparison (legacy built-in)."""
    ox, oy = origin

    # Draw optimal path in green (dashed/semi-transparent)
    if optimal_path:
        opt_color = (0, 255, 0, 180)  # Green with alpha
        for i, pos in enumerate(optimal_path):
            x, y = pos
            rect = pygame.Rect(ox + x * tile + 4, oy + y * tile + 4, tile - 8, tile - 8)
            path_surf = pygame.Surface((tile - 8, tile - 8), pygame.SRCALPHA)
            path_surf.fill(opt_color)
            screen.blit(path_surf, rect)

            if i % 3 == 0:
                font = pygame.font.Font(None, 14)
                step_text = font.render(str(i), True, (0, 200, 0))
                text_rect = step_text.get_rect(center=(ox + x * tile + tile // 2, oy + y * tile + tile // 2))
                screen.blit(step_text, text_rect)

    # Draw player's actual path in cyan
    if player_path:
        player_color = (0, 200, 255, 200)  # Cyan with alpha
        for i, pos in enumerate(player_path):
            x, y = pos
            rect = pygame.Rect(ox + x * tile + 2, oy + y * tile + 2, tile - 4, tile - 4)
            path_surf = pygame.Surface((tile - 4, tile - 4), pygame.SRCALPHA)
            path_surf.fill(player_color)
            screen.blit(path_surf, rect)

            if i % 3 == 0:
                font = pygame.font.Font(None, 12)
                step_text = font.render(str(i), True, (0, 150, 255))
                text_rect = step_text.get_rect(center=(ox + x * tile + tile // 2, oy + y * tile + tile // 2))
                screen.blit(step_text, text_rect)

    # Draw legend for path comparison
    font = pygame.font.Font(None, 16)
    legend_y = 10
    pygame.draw.rect(screen, (0, 255, 0, 180), (10, legend_y, 20, 20))
    opt_label = font.render("Optimal Path", True, (0, 255, 0))
    screen.blit(opt_label, (35, legend_y))
    legend_y += 22
    pygame.draw.rect(screen, (0, 200, 255, 200), (10, legend_y, 20, 20))
    player_label = font.render("Your Path", True, (0, 200, 255))
    screen.blit(player_label, (35, legend_y))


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

    path = os.path.join(os.path.dirname(__file__), "assets", f"{name}.png")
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


def init_sprite_cache() -> Dict[str, Optional["pygame.Surface"]]:
    """Initialize empty sprite cache."""
    return {name: None for name in _SPRITE_NAMES}


def compute_optimal_path(grid: Grid) -> List[Position]:
    """Compute the optimal path from Start -> Vault -> Exit using A*."""
    from pathing import astar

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


def draw_menu(screen: "pygame.Surface", selected_idx: int, level_entries: List[Tuple[int, str, str]]) -> None:
    """Draw the start menu screen."""
    screen.fill(COL_FLOOR)

    # Fonts
    title_font = pygame.font.Font(None, MENU_FONT_SIZE)
    item_font = pygame.font.Font(None, MENU_ITEM_FONT_SIZE)
    small_font = pygame.font.Font(None, MENU_SMALL_FONT_SIZE)

    w, h = screen.get_size()
    center_x = w // 2

    # Title
    title_surf = title_font.render(MENU_TITLE, True, COL_PANEL_ACCENT)
    title_rect = title_surf.get_rect(center=(center_x, 80))
    screen.blit(title_surf, title_rect)

    # Subtitle
    subtitle = small_font.render("Select a level to begin", True, COL_PANEL_TEXT)
    subtitle_rect = subtitle.get_rect(center=(center_x, 130))
    screen.blit(subtitle, subtitle_rect)

    # Level entries - use fixed column layout to prevent text overlapping
    start_y = 180
    spacing = 50

    # Column positions
    col_level_x = center_x - 220
    col_archetype_x = center_x - 60
    col_size_x = center_x + 180

    for i, (level_num, archetype, size_str) in enumerate(level_entries):
        y = start_y + i * spacing
        is_selected = (i == selected_idx)

        # Highlight background for selected
        if is_selected:
            highlight_rect = pygame.Rect(center_x - 220, y - 5, 440, 40)
            pygame.draw.rect(screen, (60, 80, 120), highlight_rect, border_radius=5)
            pygame.draw.rect(screen, COL_PANEL_ACCENT, highlight_rect, 2, border_radius=5)

        # Level number (left column)
        level_text = f"Level {level_num}"
        level_surf = item_font.render(level_text, True, COL_PANEL_ACCENT if is_selected else COL_PANEL_TEXT)
        level_rect = level_surf.get_rect(midleft=(col_level_x, y + 15))
        screen.blit(level_surf, level_rect)

        # Archetype (middle column) - truncate if too long
        archetype_display = archetype.replace("_", " ").title()
        arch_surf = item_font.render(archetype_display, True, COL_PANEL_TEXT)
        # Limit archetype text width to prevent overlap with size column
        max_arch_width = col_size_x - col_archetype_x - 20
        if arch_surf.get_width() > max_arch_width:
            # Truncate with ellipsis
            while arch_surf.get_width() > max_arch_width and len(archetype_display) > 3:
                archetype_display = archetype_display[:-1]
                arch_surf = item_font.render(archetype_display + "...", True, COL_PANEL_TEXT)
        arch_rect = arch_surf.get_rect(midleft=(col_archetype_x, y + 15))
        screen.blit(arch_surf, arch_rect)

        # Size (right column, right-aligned)
        size_surf = small_font.render(f"({size_str})", True, (150, 150, 160))
        size_rect = size_surf.get_rect(midright=(col_size_x, y + 15))
        screen.blit(size_surf, size_rect)

    # Controls hint
    hint_text = "UP/DOWN: Select  |  ENTER: Start (auto seed)  |  H: Heatmap  |  E: Enemy Paths  |  P: Replay  |  G: Results  |  ESC/Q: Quit"
    hint_surf = small_font.render(hint_text, True, (120, 120, 130))
    hint_rect = hint_surf.get_rect(center=(center_x, h - 50))
    screen.blit(hint_surf, hint_rect)


def handle_menu_event(event: "pygame.event.Event", selected_idx: int,
                      level_entries: List[Tuple[int, str, str]]) -> Tuple[int, Optional[int], Optional[int]]:
    """
    Handle a menu event.
    Returns: (new_selected_idx, chosen_level, chosen_seed)
    chosen_level/chosen_seed are None unless the game should start.
    Seed is always None (random) - automatically selected.
    """
    if event.type != pygame.KEYDOWN:
        return selected_idx, None, None

    if event.key in (pygame.K_UP, pygame.K_w):
        selected_idx = (selected_idx - 1) % len(level_entries)
    elif event.key in (pygame.K_DOWN, pygame.K_s):
        selected_idx = (selected_idx + 1) % len(level_entries)
    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        # Start game with selected level, random seed
        level_num, _, _ = level_entries[selected_idx]
        return selected_idx, level_num, None  # None seed = random
    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
        # Quit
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


def window_size(grid: Grid) -> Tuple[int, int]:
    """Calculate window size: map width + side panel."""
    map_w = grid.width * TILE
    map_h = grid.height * TILE
    return map_w + PANEL_W, map_h


def draw_map(screen: "pygame.Surface", game: Game, sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None) -> None:
    """Draw the map tiles: walls, floor, start, vault (if no key), exit.
    Uses sprites if provided and available, otherwise falls back to colored shapes.
    """
    grid = game.grid
    got_key = game.got_key
    for y in range(grid.height):
        for x in range(grid.width):
            pos = (x, y)
            rect = pygame.Rect(x * TILE, y * TILE, TILE, TILE)

            if pos in grid.walls:
                sprite = sprites.get("wall") if sprites else None
                if sprite:
                    screen.blit(sprite, rect)
                else:
                    pygame.draw.rect(screen, COL_WALL, rect)
            else:
                sprite = sprites.get("floor") if sprites else None
                if sprite:
                    screen.blit(sprite, rect)
                else:
                    pygame.draw.rect(screen, COL_FLOOR, rect)
                # Special tiles
                if pos == grid.start:
                    sprite = sprites.get("start") if sprites else None
                    if sprite:
                        screen.blit(sprite, rect)
                    else:
                        pygame.draw.rect(screen, COL_START, rect)
                elif pos == grid.vault and not got_key:
                    sprite = sprites.get("vault") if sprites else None
                    if sprite:
                        screen.blit(sprite, rect)
                    else:
                        pygame.draw.rect(screen, COL_VAULT, rect)
                elif pos == grid.exit:
                    sprite = sprites.get("exit") if sprites else None
                    if sprite:
                        screen.blit(sprite, rect)
                    else:
                        pygame.draw.rect(screen, COL_EXIT, rect)

            # Grid lines (subtle)
            pygame.draw.rect(screen, COL_GRID_LINE, rect, 1)


def draw_entities(screen: "pygame.Surface", game: Game, player_pos: Position, sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None) -> None:
    """Draw entities: player (cyan circle), enemies (colored circles with state letter).
    Uses sprites if provided and available, otherwise falls back to colored shapes.
    """
    font = pygame.font.Font(None, 18)

    # Player - cyan circle with subtle glow
    player_rect = pygame.Rect(
        player_pos[0] * TILE + 3,
        player_pos[1] * TILE + 3,
        TILE - 6,
        TILE - 6
    )
    player_sprite = sprites.get("player") if sprites else None
    if player_sprite:
        sprite_rect = player_sprite.get_rect(center=player_rect.center)
        screen.blit(player_sprite, sprite_rect)
    else:
        # Draw subtle glow behind player
        glow_rect = player_rect.inflate(4, 4)
        glow_surf = pygame.Surface((glow_rect.w, glow_rect.h), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (50, 220, 230, 60), glow_surf.get_rect())
        screen.blit(glow_surf, glow_rect)
        pygame.draw.ellipse(screen, COL_PLAYER, player_rect)
        # Inner highlight
        inner_rect = player_rect.inflate(-4, -4)
        pygame.draw.ellipse(screen, (100, 240, 250), inner_rect)

    # Enemies with state letters / sprites
    for i, enemy in enumerate(game.enemies):
        enemy_rect = pygame.Rect(
            enemy.position[0] * TILE + 3,
            enemy.position[1] * TILE + 3,
            TILE - 6,
            TILE - 6
        )

        # Choose sprite based on enemy state
        if enemy.state.value == "patrol":
            enemy_sprite = sprites.get("enemy_patrol") if sprites else None
        elif enemy.state.value == "chase":
            enemy_sprite = sprites.get("enemy_chase") if sprites else None
        elif enemy.state.value == "flank":
            enemy_sprite = sprites.get("enemy_flank") if sprites else None
        else:
            enemy_sprite = None

        if enemy_sprite:
            sprite_rect = enemy_sprite.get_rect(center=enemy_rect.center)
            screen.blit(enemy_sprite, sprite_rect)
        else:
            color = COL_ENEMIES[i % len(COL_ENEMIES)]
            # Draw subtle glow for chase state
            if enemy.state.value == "chase":
                glow_rect = enemy_rect.inflate(4, 4)
                glow_surf = pygame.Surface((glow_rect.w, glow_rect.h), pygame.SRCALPHA)
                pygame.draw.ellipse(glow_surf, (*color, 80), glow_surf.get_rect())
                screen.blit(glow_surf, glow_rect)
            pygame.draw.ellipse(screen, color, enemy_rect)
            # Draw state letter in center: P=Patrol, C=Chase, F=Flank
            state_char = enemy.state.value[0].upper()  # 'P', 'C', or 'F'
            text = font.render(state_char, True, (255, 255, 255))
            text_rect = text.get_rect(center=enemy_rect.center)
            screen.blit(text, text_rect)


def draw_panel(screen: "pygame.Surface", game: Game, player_pos: Optional[Position] = None,
                show_heatmap: bool = False) -> None:
    """Draw the side panel with game info - improved layout with integrated status."""
    grid = game.grid
    panel_x = grid.width * TILE
    panel_rect = pygame.Rect(panel_x, 0, PANEL_W, grid.height * TILE)
    pygame.draw.rect(screen, COL_PANEL_BG, panel_rect)
    pygame.draw.line(screen, COL_PANEL_BORDER, (panel_x, 0), (panel_x, grid.height * TILE), 2)

    font = pygame.font.Font(None, 22)
    small_font = pygame.font.Font(None, 16)
    tiny_font = pygame.font.Font(None, 14)
    y = 20

    # Title
    title = font.render(f"Level {game.level}", True, COL_PANEL_ACCENT)
    screen.blit(title, (panel_x + 15, y))
    y += 32

    # Archetype
    if hasattr(game, 'level_obj') and game.level_obj:
        arch = small_font.render(f"Archetype: {game.level_obj.archetype}", True, COL_PANEL_TEXT)
        screen.blit(arch, (panel_x + 15, y))
        y += 22

    # Seed
    if hasattr(game, 'level_obj') and game.level_obj:
        seed_text = small_font.render(f"Seed: {game.level_obj.seed}", True, (150, 155, 165))
        screen.blit(seed_text, (panel_x + 15, y))
        y += 22

    y += 8

    # Status section (integrated from status bar)
    status_title = font.render("Status", True, COL_PANEL_ACCENT)
    screen.blit(status_title, (panel_x + 15, y))
    y += 28

    # Round & Turn
    round_text = small_font.render(f"Round:  {game.round_number + 1}", True, COL_PANEL_TEXT)
    screen.blit(round_text, (panel_x + 15, y))
    y += 20

    turn_text = small_font.render(f"Turn:   {game.turn_count}", True, COL_PANEL_TEXT)
    screen.blit(turn_text, (panel_x + 15, y))
    y += 20

    # Key status with colored indicator
    key_status = "Yes" if game.got_key else "No"
    key_color = COL_ESCAPED if game.got_key else COL_CAUGHT
    key_label = small_font.render("Key:    ", True, COL_PANEL_TEXT)
    screen.blit(key_label, (panel_x + 15, y))
    key_value = small_font.render(key_status, True, key_color)
    screen.blit(key_value, (panel_x + 15 + key_label.get_width(), y))
    # Small colored box
    key_box = pygame.Rect(panel_x + PANEL_W - 35, y + 2, 20, 16)
    pygame.draw.rect(screen, key_color, key_box, border_radius=3)
    y += 24

    # Player zone
    if player_pos:
        zone = grid.zone_of(player_pos).replace("route_", "Route ").replace("_", " ").title()
        zone_text = small_font.render(f"Zone:   {zone}", True, COL_PANEL_TEXT)
        screen.blit(zone_text, (panel_x + 15, y))
        y += 24

    y += 8

    # Markov Prediction
    if game.zone_model.last_zone is not None and player_pos:
        current_zone = grid.zone_of(player_pos)
        predicted = game.zone_model.predict_next(current_zone)
        pred_text = small_font.render("Markov Prediction:", True, COL_PANEL_ACCENT)
        screen.blit(pred_text, (panel_x + 15, y))
        y += 20

        # Handle both dict and string return types
        if isinstance(predicted, dict) and predicted:
            # Show top prediction
            sorted_preds = sorted(predicted.items(), key=lambda x: -x[1])
            top_zone, top_prob = sorted_preds[0]
            top_zone_display = top_zone.replace("route_", "Route ").replace("_", " ").title()
            pred_display = small_font.render(f"  -> {top_zone_display} ({top_prob:.0%})", True, (180, 220, 255))
            screen.blit(pred_display, (panel_x + 15, y))
            y += 20
            # Show second prediction if significant
            if len(sorted_preds) > 1 and sorted_preds[1][1] > 0.1:
                sec_zone, sec_prob = sorted_preds[1]
                sec_zone_display = sec_zone.replace("route_", "Route ").replace("_", " ").title()
                sec_display = tiny_font.render(f"  -> {sec_zone_display} ({sec_prob:.0%})", True, (140, 160, 180))
                screen.blit(sec_display, (panel_x + 15, y))
                y += 18
        elif isinstance(predicted, str) and predicted:
            # String prediction (e.g., "route_0 -> route_1")
            pred_display = small_font.render(f"  -> {predicted}", True, (180, 220, 255))
            screen.blit(pred_display, (panel_x + 15, y))
            y += 20
        else:
            no_data = tiny_font.render("  Insufficient data", True, (120, 125, 135))
            screen.blit(no_data, (panel_x + 15, y))
            y += 18

    y += 8

    # Heatmap toggle indicator
    heatmap_status = "ON" if show_heatmap else "OFF"
    heatmap_color = COL_PANEL_ACCENT if show_heatmap else (100, 105, 115)
    heatmap_label = small_font.render("Heatmap: ", True, COL_PANEL_TEXT)
    screen.blit(heatmap_label, (panel_x + 15, y))
    heatmap_value = small_font.render(heatmap_status, True, heatmap_color)
    screen.blit(heatmap_value, (panel_x + 15 + heatmap_label.get_width(), y))
    y += 24

    # Heatmap legend (only show if heatmap is on)
    if show_heatmap:
        y += 4
        draw_heatmap_legend(screen, panel_x + 15, y, font, small_font)
        y += HEATMAP_LEGEND_HEIGHT + 10

    y += 8

    # Legend
    legend_title = font.render("Legend", True, COL_PANEL_ACCENT)
    screen.blit(legend_title, (panel_x + 15, y))
    y += 28

    legend_items = [
        (COL_WALL, "Wall"),
        (COL_FLOOR, "Floor"),
        (COL_START, "Start"),
        (COL_VAULT, "Vault"),
        (COL_EXIT, "Exit"),
        (COL_PLAYER, "Player"),
    ]

    for color, label in legend_items:
        pygame.draw.rect(screen, color, (panel_x + 15, y + 2, 16, 16), border_radius=2)
        text = small_font.render(label, True, COL_PANEL_TEXT)
        screen.blit(text, (panel_x + 38, y))
        y += 22

    y += 8

    # Enemy legend
    enemy_title = font.render("Enemies", True, COL_PANEL_ACCENT)
    screen.blit(enemy_title, (panel_x + 15, y))
    y += 28

    for i, enemy in enumerate(game.enemies):
        color = COL_ENEMIES[i % len(COL_ENEMIES)]
        state = enemy.state.value.capitalize() if hasattr(enemy.state, 'value') else str(enemy.state)
        # State color coding
        if enemy.state.value == "chase":
            state_color = COL_CAUGHT
        elif enemy.state.value == "flank":
            state_color = (255, 180, 60)
        else:
            state_color = (100, 200, 100)
        pygame.draw.rect(screen, color, (panel_x + 15, y + 2, 16, 16), border_radius=2)
        label = small_font.render(f"{type(enemy).__name__}", True, COL_PANEL_TEXT)
        screen.blit(label, (panel_x + 38, y))
        state_text = tiny_font.render(f"({state})", True, state_color)
        screen.blit(state_text, (panel_x + 38 + label.get_width() + 4, y + 2))
        y += 22

    y += 10

    # Controls
    controls_title = font.render("Controls", True, COL_PANEL_ACCENT)
    screen.blit(controls_title, (panel_x + 15, y))
    y += 28

    controls = [
        ("WASD / Arrows", "Move"),
        ("SPACE", "Wait"),
        ("R", "Restart round"),
        ("H", "Toggle heatmap"),
        ("E", "Enemy paths"),
        ("P", "Replay"),
        ("G", "Results"),
        ("ESC / Q", "Quit"),
    ]
    for key, desc in controls:
        key_surf = tiny_font.render(key, True, COL_PANEL_ACCENT)
        desc_surf = tiny_font.render(desc, True, (150, 155, 165))
        screen.blit(key_surf, (panel_x + 15, y))
        screen.blit(desc_surf, (panel_x + 15 + key_surf.get_width() + 8, y))
        y += 20


def draw_status_bar(screen: "pygame.Surface", game: Game, player_pos: Position) -> None:
    """Draw minimal status bar under the map - kept for backward compatibility but minimal."""
    grid = game.grid
    map_h = grid.height * TILE
    bar_rect = pygame.Rect(0, map_h, grid.width * TILE, 28)
    pygame.draw.rect(screen, COL_STATUS_BG, bar_rect)
    pygame.draw.line(screen, COL_STATUS_BORDER, (0, map_h), (grid.width * TILE, map_h), 1)

    font = pygame.font.Font(None, 18)
    key_status = "KEY" if game.got_key else "NO KEY"
    key_color = COL_ESCAPED if game.got_key else COL_CAUGHT
    status_text = f"Round {game.round_number + 1}   Turn {game.turn_count}   {key_status}"
    text = font.render(status_text, True, COL_STATUS_TEXT)
    screen.blit(text, (10, map_h + 5))

    # Small key indicator
    key_rect = pygame.Rect(grid.width * TILE - 70, map_h + 4, 60, 20)
    pygame.draw.rect(screen, key_color, key_rect, border_radius=3)
    key_label = font.render("VAULT", True, (255, 255, 255))
    key_label_rect = key_label.get_rect(center=key_rect.center)
    screen.blit(key_label, key_label_rect)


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


def run(level: int = 1, seed: Optional[int] = None) -> None:
    """Open the Pygame window and run the main game loop with menu system."""
    if pygame is None:
        raise RuntimeError("pygame not installed. Install with: pip install pygame")

    # Headless mode support
    is_headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"

    pygame.init()
    if is_headless:
        pygame.display.init()

    # Initialize sprite cache (loads from assets/ if present)
    sprites = init_sprite_cache()

    # Build level entries for menu
    level_entries = build_menu_level_entries()

    # Menu state
    selected_idx = level - 1 if 1 <= level <= len(level_entries) else 0
    in_menu = True

    # Game state (initialized when level selected)
    game = None
    player_pos = (0, 0)
    round_ended = False
    caught = False
    escaped = False
    show_round_end_menu = False

    # UI state for overlays
    show_heatmap = False
    show_enemy_paths = False
    show_replay = False
    show_results = False
    show_path_comparison = False
    player_path: List[Position] = []  # Track player's path for comparison
    optimal_path: List[Position] = []  # Pre-computed optimal path

    clock = pygame.time.Clock()
    running = True

    # Initial screen for menu
    screen = pygame.display.set_mode((800, 500))
    pygame.display.set_caption("Adaptive Enemies")

    while running:
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                continue

            if event.type != pygame.KEYDOWN:
                continue

            # In main menu
            if in_menu:
                selected_idx, chosen_level, chosen_seed = handle_menu_event(
                    event, selected_idx, level_entries
                )
                if chosen_level == -1:  # Quit
                    running = False
                    continue
                if chosen_level is not None:
                    # Start game with random seed (chosen_seed is always None)
                    in_menu = False
                    game = make_game(chosen_level, None)  # Always random seed
                    w, h = window_size(game.grid)
                    screen = pygame.display.set_mode((w, h))
                    pygame.display.set_caption(f"Adaptive Enemies - Level {chosen_level}")
                    player_pos = game.grid.start
                    round_ended = False
                    caught = False
                    escaped = False
                    show_round_end_menu = False
                    # Reset UI state and path tracking for new game
                    show_heatmap = False
                    show_enemy_paths = False
                    show_replay = False
                    show_results = False
                    show_path_comparison = False
                    player_path = [player_pos]  # Start with initial position
                    optimal_path = compute_optimal_path(game.grid)
                    OVERLAYS["heatmap"] = False
                    OVERLAYS["enemy_paths"] = False
                    OVERLAYS["replay"] = False
                    OVERLAYS["results"] = False
                continue

            # In round end menu
            if show_round_end_menu:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    # Next round - keep learning, reset enemies
                    game.reset_enemies()
                    player_pos = game.grid.start
                    round_ended = False
                    caught = False
                    escaped = False
                    show_round_end_menu = False
                    # Reset path tracking for new round
                    player_path = [player_pos]
                elif event.key == pygame.K_m:
                    # Back to main menu
                    in_menu = True
                    show_round_end_menu = False
                    screen = pygame.display.set_mode((800, 500))
                    pygame.display.set_caption("Adaptive Enemies")
                elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                continue

            # Normal gameplay
            if round_ended:
                # Should not reach here if show_round_end_menu is handled, but fallback
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    game.reset_enemies()
                    player_pos = game.grid.start
                    round_ended = False
                    caught = False
                    escaped = False
                    player_path = [player_pos]
                elif event.key == pygame.K_m:
                    in_menu = True
                    screen = pygame.display.set_mode((800, 500))
                    pygame.display.set_caption("Adaptive Enemies")
                elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                continue

            # Handle gameplay input
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False
            elif event.key == pygame.K_r:
                game.reset_enemies()
                player_pos = game.grid.start
                player_path = [player_pos]  # Reset path on restart
            elif event.key == TOGGLE_HEATMAP:
                show_heatmap = not show_heatmap
                OVERLAYS["heatmap"] = show_heatmap
            elif event.key == TOGGLE_ENEMY_PATHS:
                show_enemy_paths = not show_enemy_paths
                OVERLAYS["enemy_paths"] = show_enemy_paths
            elif event.key == TOGGLE_REPLAY:
                show_replay = not show_replay
                OVERLAYS["replay"] = show_replay
            elif event.key == TOGGLE_RESULTS:
                show_results = not show_results
                OVERLAYS["results"] = show_results
            elif event.key == TOGGLE_PATH_COMPARISON:
                show_path_comparison = not show_path_comparison
            elif event.key in MOVE_KEYS:
                dx, dy = MOVE_KEYS[event.key]
                target = (player_pos[0] + dx, player_pos[1] + dy)

                if game.grid.is_walkable(target):
                    caught, got_key, escaped = game.step(target)
                    player_pos = target
                    player_path.append(player_pos)  # Track player's path
                    round_ended = caught or escaped

                    # Record game state for replay
                    recorder.record(game)

                    if round_ended:
                        show_round_end_menu = True
                        # Finish round recording
                        result = "caught" if caught else "escaped"
                        recorder.finish_round(result)

        # Draw
        if in_menu:
            # Menu screen - use fixed size
            if screen.get_size() != (800, 500):
                screen = pygame.display.set_mode((800, 500))
            draw_menu(screen, selected_idx, level_entries)
        else:
            # Game screen
            screen.fill(COL_FLOOR)

            # If results overlay is on, draw results screen instead of game
            if show_results:
                draw_results(screen, game, tile=TILE, origin=(0, 0))
            else:
                # Standard draw order: map -> heatmap -> enemy paths -> entities -> side panel
                draw_map(screen, game, sprites)

                # Heatmap overlay
                if show_heatmap:
                    draw_heatmap_overlay(screen, game, player_pos, tile=TILE, origin=(0, 0))

                # Enemy paths overlay
                if show_enemy_paths:
                    draw_enemy_overlay(screen, game, tile=TILE, origin=(0, 0))

                # Entities
                draw_entities(screen, game, player_pos, sprites)

                # Replay overlay (draws on top of entities)
                if show_replay:
                    # Replay module would draw here - currently just uses recorder
                    pass

                # Side panel (now includes status info)
                draw_panel(screen, game, player_pos=player_pos, show_heatmap=show_heatmap)

                # Minimal status bar at bottom of map
                draw_status_bar(screen, game, player_pos)

                # Path comparison overlay (legacy, draws on top)
                if show_path_comparison:
                    draw_path_comparison(screen, game, player_path, optimal_path, tile=TILE, origin=(0, 0))

                if round_ended:
                    draw_banner(screen, game, caught, escaped)
                    draw_round_end_menu(screen, game, caught, escaped)

        pygame.display.flip()
        clock.tick(30)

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
    w, h = window_size(game.grid)
    screen = pygame.Surface((w, h))

    player_pos = game.grid.start
    round_ended = False

    # Simulate random key events
    move_keys = list(MOVE_KEYS.keys())

    for _ in range(num_steps):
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
        draw_map(screen, game, sprites)
        draw_entities(screen, game, player_pos, sprites)
        draw_status_bar(screen, game, player_pos)
        draw_panel(screen, game)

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