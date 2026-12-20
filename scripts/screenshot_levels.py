"""Script to render and save screenshots of all 4 levels."""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
pygame.init()
pygame.display.init()
pygame.display.set_mode((1, 1))
pygame.font.init()

from game.engine import Game
from gui import compute_tile_size, window_size, init_sprite_cache, draw_map, draw_entities, draw_panel, draw_heatmap, draw_enemy_overlay, draw_glows, draw_vignette, draw_status_bar
from gui.tiles import clear_cache

os.makedirs("docs/screens", exist_ok=True)

def render_level(level_num, seed=1, show_heatmap=False):
    """Render a single level and save screenshot."""
    clear_cache()

    game = Game(level=level_num, seed=seed)
    tile = compute_tile_size(1440, 900, game.grid.width, game.grid.height)
    w, h = window_size(game.grid, tile)
    sprites = init_sprite_cache(tile)
    origin = (0, 0)
    player_pos = game.grid.start
    current_time = 0.0

    screen = pygame.Surface((w, h))

    # Draw everything
    from gui.constants import COL_FLOOR
    screen.fill(COL_FLOOR)
    draw_map(screen, game, sprites, tile, origin, game.level_obj.seed)
    draw_glows(screen, game, tile, origin, current_time)
    if show_heatmap:
        draw_heatmap(screen, game, tile, origin)
    draw_enemy_overlay(screen, game, tile, origin, show_vision=True, show_paths=False, time=current_time)
    draw_entities(screen, game, player_pos, sprites, tile, origin, current_time)
    draw_vignette(screen, game.grid.width * tile, game.grid.height * tile, current_time)
    draw_panel(screen, game, player_pos=player_pos, show_heatmap=show_heatmap, sprites=sprites, tile=tile, origin=origin, last_result=None)
    draw_status_bar(screen, game, player_pos, tile, origin)

    # Save screenshot
    filename = f"docs/screens/level{level_num}.png"
    pygame.image.save(screen, filename)
    print(f"Saved {filename} ({w}x{h})")

    return screen

def render_panel(level_num, seed=1, num_enemies=3):
    """Render panel for a level with specific number of enemies."""
    clear_cache()

    game = Game(level=level_num, seed=seed)
    # Modify enemy count
    from game.levels import get_level_config
    config = get_level_config(level_num)
    # We can't easily change enemy count without modifying the game, so just use default

    tile = compute_tile_size(1440, 900, game.grid.width, game.grid.height)
    w, h = window_size(game.grid, tile)
    sprites = init_sprite_cache(tile)
    origin = (0, 0)
    player_pos = game.grid.start
    current_time = 0.0

    screen = pygame.Surface((w, h))

    from gui.constants import COL_FLOOR
    screen.fill(COL_FLOOR)
    draw_map(screen, game, sprites, tile, origin, game.level_obj.seed)
    draw_glows(screen, game, tile, origin, current_time)
    draw_enemy_overlay(screen, game, tile, origin, show_vision=True, show_paths=False, time=current_time)
    draw_entities(screen, game, player_pos, sprites, tile, origin, current_time)
    draw_vignette(screen, game.grid.width * tile, game.grid.height * tile, current_time)
    draw_panel(screen, game, player_pos=player_pos, show_heatmap=False, sprites=sprites, tile=tile, origin=origin, last_result=None)
    draw_status_bar(screen, game, player_pos, tile, origin)

    filename = f"docs/screens/panel_level{level_num}.png"
    pygame.image.save(screen, filename)
    print(f"Saved {filename} ({w}x{h})")

    return screen

if __name__ == "__main__":
    print("Rendering levels 1-4...")
    for level in range(1, 5):
        render_level(level, seed=1)

    print("\nRendering panels...")
    render_panel(1, seed=1)
    render_panel(4, seed=1)

    print("\nDone!")
    pygame.quit()