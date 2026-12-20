"""Debug script to analyze GUI rendering layers."""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"

import sys
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import math
from typing import Tuple, Optional, List, Dict

import pygame
pygame.init()
pygame.display.init()
pygame.display.set_mode((1, 1))

from game.grid import Grid, Position
from game.engine import Game
from game.levels import get_archetype_for_level, get_map_size_for_level, get_num_levels
from gui.constants import (
    TILE, PANEL_W, TIMELINE_H,
    COL_WALL, COL_FLOOR, COL_START, COL_VAULT, COL_EXIT,
    COL_PLAYER, COL_ENEMY_PATROL, COL_ENEMY_CHASE, COL_ENEMY_FLANK,
    COL_PANEL_BG, COL_PANEL_TEXT, COL_PANEL_ACCENT, COL_PANEL_DIM,
    COL_STATUS_BG, COL_STATUS_TEXT, COL_GRID_LINE, COL_PANEL_BORDER,
    COL_VIGNETTE, COL_TORCH_GLOW, COL_VAULT_GLOW, COL_EXIT_GLOW,
    _SPRITE_NAMES,
    TORCH_FLICKER_SPEED, TORCH_FRAMES, VIGNETTE_INTENSITY,
)
from gui.tiles import (
    compute_tile_size, init_sprite_cache, load_sprite, get_sprite,
    draw_tile, draw_entity, get_missing_sprites, clear_cache,
)
from gui.heatmap import draw_heatmap, draw_heatmap_legend, draw_heatmap_minimap
from gui.panel import draw_panel
from gui.enemy_overlay import draw_enemy_overlay
from gui.replay import recorder, draw_replay_overlay
from gui import make_game, window_size, draw_map, draw_entities, draw_status_bar

import numpy as np

# Create output directory
os.makedirs("docs/screens", exist_ok=True)

def analyze_surface(surface, name, map_rect):
    """Analyze a surface and print stats for the map region."""
    # Convert to numpy array for analysis
    arr = pygame.surfarray.array3d(surface)
    # arr is (width, height, 3), need to transpose to (height, width, 3)
    arr = arr.transpose(1, 0, 2)

    # Extract map region
    map_arr = arr[map_rect.y:map_rect.y+map_rect.h, map_rect.x:map_rect.x+map_rect.w]

    if map_arr.size == 0:
        print(f"{name}: Map region empty!")
        return

    mean_rgb = map_arr.mean(axis=(0, 1))
    print(f"{name}: Mean RGB = ({mean_rgb[0]:.1f}, {mean_rgb[1]:.1f}, {mean_rgb[2]:.1f})")

    # Near-white pixels (all channels > 230)
    near_white = np.all(map_arr > 230, axis=2)
    pct_near_white = near_white.mean() * 100
    print(f"{name}: Near-white pixels = {pct_near_white:.2f}%")

    # Also check for pure white
    pure_white = np.all(map_arr == 255, axis=2)
    pct_pure_white = pure_white.mean() * 100
    print(f"{name}: Pure white pixels = {pct_pure_white:.2f}%")

    return mean_rgb, pct_near_white

def check_sprite_loading(tile):
    """Check what sprites are loaded."""
    print(f"\n=== Sprite Loading Check (tile={tile}) ===")
    assets_dc = os.path.join(PROJECT_ROOT, "assets", "dc", "crawl-tiles Oct-5-2010")
    if os.path.exists(assets_dc):
        png_count = 0
        for root, dirs, files in os.walk(assets_dc):
            png_count += sum(1 for f in files if f.endswith('.png'))
        print(f"PNG files in assets/dc: {png_count}")
    else:
        print(f"Assets directory not found: {assets_dc}")

    # Check sprites
    missing = get_missing_sprites()
    print(f"Missing sprites (using fallback): {missing}")

    sprites = init_sprite_cache(tile)
    loaded = sum(1 for v in sprites.values() if v is not None)
    print(f"Sprites loaded: {loaded}/{len(sprites)}")

    return sprites

def main():
    # Create game
    game = make_game(level=3, seed=1)
    tile = compute_tile_size(1280, 720, game.grid.width, game.grid.height)
    w, h = window_size(game.grid, tile)

    print(f"Game: level 3, seed 1, grid {game.grid.width}x{game.grid.height}, tile={tile}, window={w}x{h}")

    map_rect = pygame.Rect(0, 0, game.grid.width * tile, game.grid.height * tile)
    panel_rect = pygame.Rect(map_rect.right, 0, PANEL_W, map_rect.h)

    # Check sprite loading
    sprites = check_sprite_loading(tile)

    # --- FULL FRAME ---
    screen = pygame.Surface((w, h))
    origin = (0, 0)
    player_pos = game.grid.start
    current_time = 0.0
    show_heatmap = False
    show_enemy_paths = False
    show_vision = True
    show_replay = False
    show_results = False

    # Draw everything as in the main loop
    screen.fill(COL_FLOOR)
    draw_map(screen, game, sprites, tile, origin, game.level_obj.seed)
    draw_glows(screen, game, tile, origin, current_time)
    if show_heatmap:
        draw_heatmap(screen, game, tile, origin)
    if show_enemy_paths or show_vision:
        draw_enemy_overlay(screen, game, tile, origin, show_vision=show_vision, show_paths=show_enemy_paths, time=current_time)
    draw_entities(screen, game, player_pos, sprites, tile, origin, current_time)
    draw_panel(screen, game, player_pos=player_pos, show_heatmap=show_heatmap, sprites=sprites, tile=tile, origin=origin, last_result=None)
    draw_status_bar(screen, game, player_pos, tile, origin)

    pygame.image.save(screen, "docs/screens/debug_all.png")
    print(f"\n=== FULL FRAME (debug_all.png) ===")
    analyze_surface(screen, "FULL", map_rect)

    # --- PER LAYER ANALYSIS ---
    layers = [
        ("tiles", lambda s: draw_map(s, game, sprites, tile, origin, game.level_obj.seed)),
        ("props", lambda s: None),  # Props are drawn as part of draw_map
        ("vignette", lambda s: draw_vignette(s, map_rect.w, map_rect.h, current_time)),
        ("glows", lambda s: draw_glows(s, game, tile, origin, current_time)),
        ("vision_cones", lambda s: draw_enemy_overlay(s, game, tile, origin, show_vision=True, show_paths=False, time=current_time)),
        ("enemy_paths", lambda s: draw_enemy_overlay(s, game, tile, origin, show_vision=False, show_paths=True, time=current_time)),
        ("heatmap", lambda s: draw_heatmap(s, game, tile, origin)),
        ("entities", lambda s: draw_entities(s, game, player_pos, sprites, tile, origin, current_time)),
        ("panel", lambda s: draw_panel(s, game, player_pos=player_pos, show_heatmap=show_heatmap, sprites=sprites, tile=tile, origin=origin, last_result=None)),
    ]

    for name, draw_func in layers:
        layer_screen = pygame.Surface((w, h))
        layer_screen.fill((0, 0, 0))
        draw_func(layer_screen)
        pygame.image.save(layer_screen, f"docs/screens/debug_{name}.png")
        print(f"\n=== LAYER: {name} (debug_{name}.png) ===")
        analyze_surface(layer_screen, name.upper(), map_rect)

    # Also test with heatmap ON
    print("\n=== WITH HEATMAP ON ===")
    screen_hm = pygame.Surface((w, h))
    screen_hm.fill(COL_FLOOR)
    draw_map(screen_hm, game, sprites, tile, origin, game.level_obj.seed)
    draw_glows(screen_hm, game, tile, origin, current_time)
    draw_heatmap(screen_hm, game, tile, origin)
    if show_enemy_paths or show_vision:
        draw_enemy_overlay(screen_hm, game, tile, origin, show_vision=show_vision, show_paths=show_enemy_paths, time=current_time)
    draw_entities(screen_hm, game, player_pos, sprites, tile, origin, current_time)
    draw_panel(screen_hm, game, player_pos=player_pos, show_heatmap=True, sprites=sprites, tile=tile, origin=origin, last_result=None)
    draw_status_bar(screen_hm, game, player_pos, tile, origin)
    pygame.image.save(screen_hm, "docs/screens/debug_heatmap_on.png")
    analyze_surface(screen_hm, "HEATMAP_ON", map_rect)

    pygame.quit()

# Copy the glow functions from gui.py (updated versions)
_glow_cache: Dict[Tuple, "pygame.Surface"] = {}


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

    center_x, center_y = map_w // 2, map_h // 2
    max_radius = max(map_w, map_h) // 2
    max_alpha = int(180 * VIGNETTE_INTENSITY)

    num_rings = 16
    for i in range(num_rings):
        r = max_radius - i * (max_radius // num_rings)
        if r <= 0:
            break
        t = i / (num_rings - 1) if num_rings > 1 else 0
        alpha = int(max_alpha * (t * t))
        if alpha > 0:
            pygame.draw.circle(vignette, (0, 0, 0, alpha), (center_x, center_y), r)

    screen.blit(vignette, (0, 0))  # Normal blend (darkens)


def draw_glows(screen: "pygame.Surface", game: Game, tile: int, origin: Tuple[int, int], time: float) -> None:
    """Draw subtle additive glows for torch, vault, exit - clipped to map."""
    if pygame is None:
        return

    grid = game.grid
    ox, oy = origin
    map_w = grid.width * tile
    map_h = grid.height * tile

    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(ox, oy, map_w, map_h))

    try:
        torch_frame = int((time / TORCH_FLICKER_SPEED) % TORCH_FRAMES)

        torch_radius = max(tile * 2, 24)
        torch_max_alpha = 18
        torch_glow = _get_radial_glow(torch_radius, COL_TORCH_GLOW[:3], torch_max_alpha)

        torch_positions = []
        for y in range(grid.height):
            for x in range(grid.width):
                pos = (x, y)
                if pos in grid.walls:
                    for nx, ny in grid.neighbors(pos):
                        if not grid.is_wall((nx, ny)):
                            cx = ox + x * tile + tile // 2
                            cy = oy + y * tile + tile // 2
                            torch_positions.append((cx, cy, x, y))
                            break

        import random
        random.seed(int(time * 1000) % 10000)
        max_torches = min(8, len(torch_positions))
        selected_torches = random.sample(torch_positions, max_torches) if torch_positions else []

        for cx, cy, x, y in selected_torches:
            flicker = 0.6 + 0.4 * math.sin(time * 8 + x * 5 + y * 7)
            glow_copy = torch_glow.copy()
            glow_copy.fill((255, 255, 255, int(255 * flicker)), special_flags=pygame.BLEND_RGBA_MULT)
            screen.blit(glow_copy, (cx - torch_radius, cy - torch_radius), special_flags=pygame.BLEND_ADD)

        if not game.got_key:
            vx, vy = grid.vault
            cx = ox + vx * tile + tile // 2
            cy = oy + vy * tile + tile // 2
            vault_radius = max(tile * 2, 24)
            vault_max_alpha = 25
            pulse = (math.sin(time * 2) + 1) / 2
            vault_alpha = int(vault_max_alpha * (0.4 + 0.6 * pulse))
            vault_glow = _get_radial_glow(vault_radius, COL_VAULT_GLOW[:3], vault_alpha)
            screen.blit(vault_glow, (cx - vault_radius, cy - vault_radius), special_flags=pygame.BLEND_ADD)

        ex, ey = grid.exit
        cx = ox + ex * tile + tile // 2
        cy = oy + ey * tile + tile // 2
        exit_radius = max(tile * 2, 24)
        exit_max_alpha = 20
        pulse = (math.sin(time * 1.5) + 1) / 2
        exit_alpha = int(exit_max_alpha * (0.4 + 0.6 * pulse))
        exit_glow = _get_radial_glow(exit_radius, COL_EXIT_GLOW[:3], exit_alpha)
        screen.blit(exit_glow, (cx - exit_radius, cy - exit_radius), special_flags=pygame.BLEND_ADD)

    finally:
        screen.set_clip(old_clip)


if __name__ == "__main__":
    main()