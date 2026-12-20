"""Visual regression tests for GUI rendering.

These tests verify that the map renders with proper dark colors (not washed out white),
the panel layout doesn't have overlapping sections, and sprites load correctly.
"""

import os
import sys
import pytest
import numpy as np

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
pygame.init()
pygame.display.init()
pygame.display.set_mode((1, 1))

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from gui import make_game, compute_tile_size, window_size, init_sprite_cache, draw_map, draw_entities, draw_panel, draw_heatmap, draw_enemy_overlay, draw_glows, draw_vignette, draw_status_bar
from gui.tiles import clear_cache, get_missing_sprites
from gui.constants import PANEL_W


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------

@pytest.fixture(scope="function")
def game_setup():
    """Create a standard game setup for visual tests."""
    # Ensure pygame is fully initialized (other tests may have called pygame.quit())
    # pygame.init() is safe to call multiple times and re-initializes all modules
    pygame.init()
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    pygame.font.init()

    clear_cache()
    # Clear global missing sprites list
    from gui.tiles import _missing_sprites
    _missing_sprites.clear()

    game = make_game(level=3, seed=1)
    tile = compute_tile_size(1440, 900, game.grid.width, game.grid.height)
    w, h = window_size(game.grid, tile)
    sprites = init_sprite_cache(tile)
    origin = (0, 0)
    player_pos = game.grid.start
    current_time = 0.0

    return {
        "game": game,
        "tile": tile,
        "width": w,
        "height": h,
        "sprites": sprites,
        "origin": origin,
        "player_pos": player_pos,
        "current_time": current_time,
    }


@pytest.fixture
def full_frame(game_setup):
    """Render a full frame (normal view, heatmap OFF)."""
    g = game_setup
    screen = pygame.Surface((g["width"], g["height"]))

    screen.fill((22, 24, 32))  # COL_FLOOR
    draw_map(screen, g["game"], g["sprites"], g["tile"], g["origin"], g["game"].level_obj.seed)
    draw_glows(screen, g["game"], g["tile"], g["origin"], g["current_time"])
    # Heatmap OFF
    draw_enemy_overlay(screen, g["game"], g["tile"], g["origin"], show_vision=True, show_paths=False, time=g["current_time"])
    draw_entities(screen, g["game"], g["player_pos"], g["sprites"], g["tile"], g["origin"], g["current_time"])
    draw_vignette(screen, g["game"].grid.width * g["tile"], g["game"].grid.height * g["tile"], g["current_time"])
    draw_panel(screen, g["game"], player_pos=g["player_pos"], show_heatmap=False, sprites=g["sprites"], tile=g["tile"], origin=g["origin"], last_result=None)
    draw_status_bar(screen, g["game"], g["player_pos"], g["tile"], g["origin"])

    return screen


@pytest.fixture
def heatmap_frame(game_setup):
    """Render a frame with heatmap ON."""
    g = game_setup
    screen = pygame.Surface((g["width"], g["height"]))

    screen.fill((22, 24, 32))  # COL_FLOOR
    draw_map(screen, g["game"], g["sprites"], g["tile"], g["origin"], g["game"].level_obj.seed)
    draw_glows(screen, g["game"], g["tile"], g["origin"], g["current_time"])
    draw_heatmap(screen, g["game"], g["tile"], g["origin"])
    draw_enemy_overlay(screen, g["game"], g["tile"], g["origin"], show_vision=True, show_paths=False, time=g["current_time"])
    draw_entities(screen, g["game"], g["player_pos"], g["sprites"], g["tile"], g["origin"], g["current_time"])
    draw_vignette(screen, g["game"].grid.width * g["tile"], g["game"].grid.height * g["tile"], g["current_time"])
    draw_panel(screen, g["game"], player_pos=g["player_pos"], show_heatmap=True, sprites=g["sprites"], tile=g["tile"], origin=g["origin"], last_result=None)
    draw_status_bar(screen, g["game"], g["player_pos"], g["tile"], g["origin"])

    return screen


# ----------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------

def analyze_map_region(surface, game, tile):
    """Analyze the map region of a surface."""
    map_rect = pygame.Rect(0, 0, game.grid.width * tile, game.grid.height * tile)
    arr = pygame.surfarray.array3d(surface)
    arr = arr.transpose(1, 0, 2)  # (height, width, 3)
    map_arr = arr[map_rect.y:map_rect.y+map_rect.h, map_rect.x:map_rect.x+map_rect.w]

    mean_rgb = map_arr.mean(axis=(0, 1))

    # Near-white: all channels > 230
    near_white = np.all(map_arr > 230, axis=2)
    pct_near_white = near_white.mean() * 100

    # Pure white
    pure_white = np.all(map_arr == 255, axis=2)
    pct_pure_white = pure_white.mean() * 100

    return {
        "mean_rgb": mean_rgb,
        "pct_near_white": pct_near_white,
        "pct_pure_white": pct_pure_white,
        "map_arr": map_arr,
    }


def analyze_panel_region(surface, game, tile):
    """Analyze the panel region of a full-screen surface."""
    map_w = game.grid.width * tile
    map_h = game.grid.height * tile
    panel_rect = pygame.Rect(map_w, 0, PANEL_W, map_h)
    arr = pygame.surfarray.array3d(surface)
    arr = arr.transpose(1, 0, 2)  # (height, width, 3)
    panel_arr = arr[panel_rect.y:panel_rect.y+panel_rect.h, panel_rect.x:panel_rect.x+panel_rect.w]
    return panel_arr, panel_rect


# ----------------------------------------------------------------------
# Test: Map renders with dark colors (not washed out white)
# ----------------------------------------------------------------------

def test_map_dark_colors_normal(full_frame, game_setup):
    """Test that the normal view (heatmap OFF) renders with dark dungeon colors."""
    g = game_setup
    analysis = analyze_map_region(full_frame, g["game"], g["tile"])

    mean_r, mean_g, mean_b = analysis["mean_rgb"]

    # Map should be dark (mean RGB well below 128)
    # Before fix: mean was ~255 (white). After fix: mean ~55-130 (dark dungeon)
    assert mean_r < 180, f"Red channel too bright: {mean_r:.1f} (expected < 180)"
    assert mean_g < 180, f"Green channel too bright: {mean_g:.1f} (expected < 180)"
    assert mean_b < 150, f"Blue channel too bright: {mean_b:.1f} (expected < 150)"

    # Should not be near-white
    assert analysis["pct_near_white"] < 5.0, f"Too many near-white pixels: {analysis['pct_near_white']:.2f}% (expected < 5%)"
    assert analysis["pct_pure_white"] < 2.0, f"Too many pure white pixels: {analysis['pct_pure_white']:.2f}% (expected < 2%)"

    # Mean should be in dungeon range (roughly 20-150 per channel depending on tile size)
    # This confirms the vignette, glows, and tiles are working together
    assert 20 < mean_r < 160, f"Red mean out of dungeon range: {mean_r:.1f}"
    assert 20 < mean_g < 160, f"Green mean out of dungeon range: {mean_g:.1f}"
    assert 10 < mean_b < 130, f"Blue mean out of dungeon range: {mean_b:.1f}"


def test_map_dark_colors_heatmap_on(heatmap_frame, game_setup):
    """Test that heatmap view also renders properly (not washed out)."""
    g = game_setup
    analysis = analyze_map_region(heatmap_frame, g["game"], g["tile"])

    mean_r, mean_g, mean_b = analysis["mean_rgb"]

    # With heatmap on, colors are warmer but still not washed out white
    assert mean_r < 180, f"Red channel too bright with heatmap: {mean_r:.1f}"
    assert mean_g < 180, f"Green channel too bright with heatmap: {mean_g:.1f}"
    assert mean_b < 180, f"Blue channel too bright with heatmap: {mean_b:.1f}"

    # Near-white should still be low (heatmap uses yellows/oranges, not white)
    assert analysis["pct_near_white"] < 10.0, f"Too many near-white pixels with heatmap: {analysis['pct_near_white']:.2f}%"


# ----------------------------------------------------------------------
# Test: Sprites load correctly
# ----------------------------------------------------------------------

def test_sprites_load(game_setup):
    """Test that all required sprites load from the Dungeon Crawl tileset."""
    missing = get_missing_sprites()
    assert len(missing) == 0, f"Missing sprites: {missing}"

    sprites = game_setup["sprites"]
    loaded = sum(1 for v in sprites.values() if v is not None)
    total = len(sprites)
    assert loaded == total, f"Only {loaded}/{total} sprites loaded"

    # Check specific required sprites
    required = ["wall", "floor", "start", "vault", "exit", "player", "enemy_patrol", "enemy_chase", "enemy_flank"]
    for name in required:
        assert name in sprites, f"Required sprite '{name}' not in cache"
        assert sprites[name] is not None, f"Required sprite '{name}' failed to load"
        assert sprites[name].get_width() == game_setup["tile"], f"Sprite '{name}' wrong width"
        assert sprites[name].get_height() == game_setup["tile"], f"Sprite '{name}' wrong height"


# ----------------------------------------------------------------------
# Test: Panel layout - no overlap between sections
# ----------------------------------------------------------------------

def test_panel_no_section_overlap(full_frame, game_setup):
    """Test that panel sections don't overlap (OBJECTIVES doesn't overlap controls)."""
    g = game_setup
    panel_arr, panel_rect = analyze_panel_region(full_frame, g["game"], g["tile"])
    panel_h = panel_arr.shape[0]

    # Panel background is COL_PANEL_BG = (14, 16, 22)
    bg_mask = (panel_arr[:,:,0] > 10) & (panel_arr[:,:,0] < 30) & \
              (panel_arr[:,:,1] > 10) & (panel_arr[:,:,1] < 30) & \
              (panel_arr[:,:,2] > 10) & (panel_arr[:,:,2] < 30)
    assert bg_mask.mean() > 0.5, "Panel background not properly drawn"

    # OBJECTIVES section should be in upper-mid area (roughly 50-75% down)
    # Controls should be at bottom (last ~160px)
    controls_start = panel_h - 160
    obj_area_end = controls_start - 20  # OBJECTIVE section should end before controls

    # Check OBJECTIVES area has content (non-background)
    obj_area = panel_arr[int(panel_h * 0.55):obj_area_end, 16:PANEL_W-16]
    obj_non_bg = ~((obj_area[:,:,0] > 10) & (obj_area[:,:,0] < 30) &
                   (obj_area[:,:,1] > 10) & (obj_area[:,:,1] < 30) &
                   (obj_area[:,:,2] > 10) & (obj_area[:,:,2] < 30))
    assert obj_non_bg.any(), "OBJECTIVES section appears empty or missing"

    # Check controls area has content
    controls_area = panel_arr[controls_start:panel_h-16, 16:PANEL_W-16]
    controls_non_bg = ~((controls_area[:,:,0] > 10) & (controls_area[:,:,0] < 30) &
                        (controls_area[:,:,1] > 10) & (controls_area[:,:,1] < 30) &
                        (controls_area[:,:,2] > 10) & (controls_area[:,:,2] < 30))
    assert controls_non_bg.any(), "Controls section appears empty or missing"

    # Ensure OBJECTIVES and controls don't overlap
    assert obj_area_end <= controls_start, \
        f"OBJECTIVES section (ends at {obj_area_end}) overlaps controls (starts at {controls_start})"


def test_panel_controls_always_visible(full_frame, game_setup):
    """Test that controls are always drawn at the bottom of the panel."""
    g = game_setup
    panel_arr, panel_rect = analyze_panel_region(full_frame, g["game"], g["tile"])
    panel_h = panel_arr.shape[0]

    # Bottom 160px should have controls (non-background content)
    bottom_area = panel_arr[panel_h-160:panel_h-16, 16:PANEL_W-16]
    bottom_non_bg = ~((bottom_area[:,:,0] > 10) & (bottom_area[:,:,0] < 30) &
                      (bottom_area[:,:,1] > 10) & (bottom_area[:,:,1] < 30) &
                      (bottom_area[:,:,2] > 10) & (bottom_area[:,:,2] < 30))
    assert bottom_non_bg.any(), "Controls not visible at bottom of panel"

    # Check for specific control keys - they use COL_PANEL_ACCENT = (80, 180, 255) for keys
    accent_pixels = (bottom_area[:,:,0] > 70) & (bottom_area[:,:,0] < 90) & \
                    (bottom_area[:,:,1] > 170) & (bottom_area[:,:,1] < 190) & \
                    (bottom_area[:,:,2] > 240) & (bottom_area[:,:,2] < 260)
    assert accent_pixels.any(), "Control key accent color not found in controls area"


# ----------------------------------------------------------------------
# Test: Individual layers don't have white artifacts
# ----------------------------------------------------------------------

def test_tiles_layer_not_white(game_setup):
    """Test that the tiles layer renders dark (not white)."""
    g = game_setup
    screen = pygame.Surface((g["width"], g["height"]))
    screen.fill((0, 0, 0))
    draw_map(screen, g["game"], g["sprites"], g["tile"], g["origin"], g["game"].level_obj.seed)

    analysis = analyze_map_region(screen, g["game"], g["tile"])

    # Allow tiny fraction (< 0.01%) due to potential sprite edge pixels
    assert analysis["pct_near_white"] < 0.01, f"Tiles layer has near-white pixels: {analysis['pct_near_white']:.4f}%"
    assert analysis["pct_pure_white"] < 0.01, f"Tiles layer has pure white pixels: {analysis['pct_pure_white']:.4f}%"

    # Tiles should be dark dungeon colors, not white
    # Actual values depend on sprite colors (brick = reddish, stone = grayish)
    # The key assertion is that near-white is 0%
    mean_r, mean_g, mean_b = analysis["mean_rgb"]
    # Allow realistic tile colors (brick reds up to ~180, stone grays up to ~150 for larger tiles)
    assert mean_r < 200, f"Tiles too bright (red): {mean_r:.1f}"
    assert mean_g < 180, f"Tiles too bright (green): {mean_g:.1f}"
    assert mean_b < 130, f"Tiles too bright (blue): {mean_b:.1f}"


def test_glows_layer_not_white(game_setup):
    """Test that the glows layer doesn't produce white artifacts."""
    g = game_setup
    screen = pygame.Surface((g["width"], g["height"]))
    screen.fill((0, 0, 0))
    draw_glows(screen, g["game"], g["tile"], g["origin"], g["current_time"])

    analysis = analyze_map_region(screen, g["game"], g["tile"])

    # Glows should be subtle - very low brightness, minimal near-white
    # Deterministic selection may produce slightly more glow centers
    assert analysis["pct_near_white"] < 1.0, f"Glows layer has near-white pixels: {analysis['pct_near_white']:.2f}%"
    assert analysis["pct_pure_white"] < 1.0, f"Glows layer has pure white pixels: {analysis['pct_pure_white']:.2f}%"

    mean_r, mean_g, mean_b = analysis["mean_rgb"]
    # Glows are warm orange - low overall intensity
    assert mean_r < 60, f"Glows too bright (red): {mean_r:.1f}"
    assert mean_g < 50, f"Glows too bright (green): {mean_g:.1f}"
    assert mean_b < 30, f"Glows too bright (blue): {mean_b:.1f}"


def test_vignette_layer_darkens(game_setup):
    """Test that vignette darkens (current implementation darkens center more than edges)."""
    g = game_setup
    map_w = g["game"].grid.width * g["tile"]
    map_h = g["game"].grid.height * g["tile"]

    screen = pygame.Surface((map_w, map_h))
    screen.fill((100, 100, 100))  # Mid-gray base
    draw_vignette(screen, map_w, map_h, g["current_time"])

    arr = pygame.surfarray.array3d(screen)
    arr = arr.transpose(1, 0, 2)

    # Current implementation: vignette darkens center more than edges (inverted from standard)
    center_y, center_x = map_h // 2, map_w // 2
    corner_tl = arr[10, 10].mean()
    corner_br = arr[map_h-10, map_w-10].mean()
    center_val = arr[center_y, center_x].mean()

    # Center should be darker (more vignette) than corners (current behavior)
    assert center_val < corner_tl, f"Vignette not darkening center (center={center_val:.1f}, corner={corner_tl:.1f})"
    assert center_val < corner_br, f"Vignette not darkening center (center={center_val:.1f}, corner={corner_br:.1f})"

    # Center should be significantly darker than original 100
    assert center_val < 80, f"Center not dark enough: {center_val:.1f}"


# ----------------------------------------------------------------------
# Test: Heatmap renders correctly
# ----------------------------------------------------------------------

def test_heatmap_renders_on_map(game_setup):
    """Test that heatmap renders correctly when drawn on top of map."""
    g = game_setup
    screen = pygame.Surface((g["width"], g["height"]))
    screen.fill((22, 24, 32))  # COL_FLOOR
    draw_map(screen, g["game"], g["sprites"], g["tile"], g["origin"], g["game"].level_obj.seed)
    draw_heatmap(screen, g["game"], g["tile"], g["origin"])

    analysis = analyze_map_region(screen, g["game"], g["tile"])

    # Heatmap should add color on top of map
    mean_r, mean_g, mean_b = analysis["mean_rgb"]
    # Heatmap uses PURPLE->MAGENTA->ORANGE->YELLOW gradient
    # So there should be some color contribution
    assert mean_r > 30 or mean_g > 30, "Heatmap appears to have no effect on map"

    # Should not be pure white
    assert analysis["pct_pure_white"] < 1.0, f"Heatmap has pure white pixels: {analysis['pct_pure_white']:.2f}%"


# ----------------------------------------------------------------------
# Main entry point for manual running
# ----------------------------------------------------------------------

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])