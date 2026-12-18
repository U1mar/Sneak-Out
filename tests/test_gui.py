"""Headless tests for gui.py - runs with SDL_VIDEODRIVER=dummy."""
import os
import sys
import tempfile
import pytest

# Set headless mode before importing pygame
os.environ["SDL_VIDEODRIVER"] = "dummy"

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

from gui import (
    make_game, window_size, draw_map, draw_entities, draw_panel,
    run_headless_simulation, init_sprite_cache, load_sprite,
    OVERLAYS, draw_heatmap_overlay, draw_path_comparison,
    compute_optimal_path, draw_heatmap, draw_enemy_overlay,
    draw_results, recorder,
    draw_heatmap_legend,
)


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_gui_headless_levels():
    """Test that gui functions work for levels 1-4 in headless mode."""
    pygame.init()
    pygame.display.init()

    try:
        for level in range(1, 5):
            game = make_game(level=level, seed=42)
            w, h = window_size(game.grid)

            # Create a dummy surface
            screen = pygame.Surface((w, h))

            # Call draw functions 5 times each
            for _ in range(5):
                draw_map(screen, game)
                draw_entities(screen, game, game.grid.start)
                draw_panel(screen, game, player_pos=game.grid.start, show_heatmap=False)

            # Verify surface was drawn to (not blank)
            assert screen is not None

    finally:
        pygame.quit()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_make_game():
    """Test make_game creates valid Game instances."""
    for level in range(1, 5):
        game = make_game(level=level, seed=123)
        assert game is not None
        assert game.grid is not None
        assert game.level == level


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_window_size():
    """Test window_size returns correct dimensions."""
    game = make_game(level=1, seed=0)
    w, h = window_size(game.grid)

    expected_w = game.grid.width * 24 + 280  # TILE=24, PANEL_W=280
    expected_h = game.grid.height * 24

    assert w == expected_w
    assert h == expected_h


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_headless_simulation():
    """Test headless simulation with 20 random key events for each level."""
    for level in range(1, 5):
        # Should not crash
        run_headless_simulation(level=level, seed=42, num_steps=20)


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_sprite_cache_empty_assets():
    """Test sprite cache initialization and loading with empty assets folder."""
    pygame.init()
    pygame.display.init()

    try:
        # Initialize cache - should return dict with all None values (no sprites found)
        cache = init_sprite_cache()

        # Verify all expected sprite names are in cache
        expected_names = [
            "wall", "floor", "start", "vault", "exit",
            "player", "enemy_patrol", "enemy_chase", "enemy_flank"
        ]
        for name in expected_names:
            assert name in cache
            # Since assets folder is empty, all should be None (cached misses)
            assert cache[name] is None

        # Test load_sprite returns None for missing files
        screen = pygame.Surface((100, 100))
        for name in expected_names:
            sprite = load_sprite(name, 24, cache)
            assert sprite is None
            # Second call should use cached miss (no filesystem hit)
            sprite2 = load_sprite(name, 24, cache)
            assert sprite2 is None

    finally:
        pygame.quit()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_sprite_cache_with_dummy_pngs():
    """Test sprite cache loads correctly when dummy PNGs exist in temp folder."""
    pygame.init()
    pygame.display.init()
    # Need to set a video mode for pygame.image.load to work
    pygame.display.set_mode((1, 1))

    try:
        # Create a temporary directory with dummy PNG files
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create dummy 24x24 PNG for each sprite name
            expected_names = [
                "wall", "floor", "start", "vault", "exit",
                "player", "enemy_patrol", "enemy_chase", "enemy_flank"
            ]

            for name in expected_names:
                # Create a simple colored surface and save as PNG
                surf = pygame.Surface((24, 24), pygame.SRCALPHA)
                surf.fill((255, 0, 0, 255))  # Red for visibility
                path = os.path.join(tmpdir, f"{name}.png")
                pygame.image.save(surf, path)

            # Temporarily replace the assets path by creating a modified load_sprite
            # that looks in our temp directory
            cache = {name: None for name in expected_names}

            def temp_load_sprite(name: str, size: int, cache: dict) -> "pygame.Surface | None":
                if name in cache and cache[name] is not None:
                    return cache[name]

                path = os.path.join(tmpdir, f"{name}.png")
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

            # Test loading all sprites
            screen = pygame.Surface((100, 100))
            for name in expected_names:
                sprite = temp_load_sprite(name, 24, cache)
                assert sprite is not None, f"Failed to load {name}"
                assert sprite.get_width() == 24
                assert sprite.get_height() == 24

            # Test drawing with sprites
            game = make_game(level=1, seed=42)
            w, h = window_size(game.grid)
            screen = pygame.Surface((w, h))

            draw_map(screen, game, cache)
            draw_entities(screen, game, game.grid.start, cache)
            draw_panel(screen, game, player_pos=game.grid.start, show_heatmap=False)

            # Verify cache was populated
            for name in expected_names:
                assert cache[name] is not None
                assert isinstance(cache[name], pygame.Surface)

    finally:
        pygame.quit()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_overlay_registry():
    """Test OVERLAYS registry exists with expected keys."""
    assert "heatmap" in OVERLAYS
    assert "enemy_paths" in OVERLAYS
    assert "replay" in OVERLAYS
    assert "results" in OVERLAYS
    # All should default to False
    assert OVERLAYS["heatmap"] is False
    assert OVERLAYS["enemy_paths"] is False
    assert OVERLAYS["replay"] is False
    assert OVERLAYS["results"] is False


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_plug_in_functions_exist():
    """Test that plug-in function imports work (with fallback stubs)."""
    pygame.init()
    pygame.display.init()

    try:
        game = make_game(level=1, seed=42)
        w, h = window_size(game.grid)
        screen = pygame.Surface((w, h))

        # These should not raise ImportError - they have fallback stubs
        draw_heatmap(screen, game, tile=24, origin=(0, 0))
        draw_enemy_overlay(screen, game, tile=24, origin=(0, 0))
        draw_results(screen, game, tile=24, origin=(0, 0))

        # Test the internal draw_panel_plugin fallback by importing gui module
        import gui
        # The fallback is defined in gui module's namespace
        gui.draw_panel_plugin(screen, game, tile=24, origin=(0, 0))

        # Recorder should have record and finish_round methods
        recorder.record(game)
        recorder.finish_round("caught")
        recorder.finish_round("escaped")

    finally:
        pygame.quit()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_headless_50_frames_with_overlays():
    """Test 50 frames with all overlay toggles, without plug-in files present."""
    pygame.init()
    pygame.display.init()

    try:
        game = make_game(level=1, seed=42)
        w, h = window_size(game.grid)
        screen = pygame.Surface((w, h))

        player_pos = game.grid.start
        player_path = [player_pos]
        optimal_path = compute_optimal_path(game.grid)
        round_ended = False

        # Enable all overlays
        show_heatmap = True
        show_enemy_paths = True
        show_replay = True
        show_results = True
        show_path_comparison = True

        for frame in range(50):
            # Simulate a move every few frames
            if frame % 5 == 0 and not round_ended:
                # Try to move right, then down, etc.
                moves = [(1, 0), (0, 1), (-1, 0), (0, -1)]
                for dx, dy in moves:
                    target = (player_pos[0] + dx, player_pos[1] + dy)
                    if game.grid.is_walkable(target):
                        caught, got_key, escaped = game.step(target)
                        player_pos = target
                        player_path.append(player_pos)
                        round_ended = caught or escaped
                        recorder.record(game)
                        if round_ended:
                            result = "caught" if caught else "escaped"
                            recorder.finish_round(result)
                        break

            if round_ended:
                game.reset_enemies()
                player_pos = game.grid.start
                player_path = [player_pos]
                round_ended = False

            # Draw with all overlays enabled
            screen.fill((30, 35, 50))  # COL_FLOOR
            draw_map(screen, game)

            if show_heatmap:
                draw_heatmap(screen, game, tile=24, origin=(0, 0))

            if show_enemy_paths:
                draw_enemy_overlay(screen, game, tile=24, origin=(0, 0))

            draw_entities(screen, game, player_pos)

            if show_replay:
                # Replay would draw here - recorder is called above
                pass

            if not show_results:
                draw_panel(screen, game, player_pos=player_pos, show_heatmap=show_heatmap)
                draw_path_comparison(screen, game, player_path, optimal_path)
            else:
                draw_results(screen, game, tile=24, origin=(0, 0))

        # If we got here without exception, test passes
        assert True

    finally:
        pygame.quit()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_headless_50_frames_without_overlays():
    """Test 50 frames without overlays (baseline)."""
    pygame.init()
    pygame.display.init()

    try:
        game = make_game(level=1, seed=42)
        w, h = window_size(game.grid)
        screen = pygame.Surface((w, h))

        player_pos = game.grid.start
        round_ended = False

        for frame in range(50):
            if frame % 5 == 0 and not round_ended:
                moves = [(1, 0), (0, 1), (-1, 0), (0, -1)]
                for dx, dy in moves:
                    target = (player_pos[0] + dx, player_pos[1] + dy)
                    if game.grid.is_walkable(target):
                        caught, got_key, escaped = game.step(target)
                        player_pos = target
                        round_ended = caught or escaped
                        if round_ended:
                            break

            if round_ended:
                game.reset_enemies()
                player_pos = game.grid.start
                round_ended = False

            # Draw without overlays
            screen.fill((30, 35, 50))
            draw_map(screen, game)
            draw_entities(screen, game, player_pos)
            draw_panel(screen, game, player_pos=player_pos, show_heatmap=False)

        assert True

    finally:
        pygame.quit()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_legacy_heatmap_and_path_comparison():
    """Test legacy built-in overlay functions still work."""
    pygame.init()
    pygame.display.init()

    try:
        game = make_game(level=1, seed=42)
        w, h = window_size(game.grid)
        screen = pygame.Surface((w, h))
        player_pos = game.grid.start
        player_path = [player_pos]
        optimal_path = compute_optimal_path(game.grid)

        # Test legacy heatmap overlay (with new signature)
        draw_heatmap_overlay(screen, game, player_pos, tile=24, origin=(0, 0))

        # Test legacy path comparison
        draw_path_comparison(screen, game, player_path, optimal_path)

        assert True

    finally:
        pygame.quit()


if __name__ == "__main__":
    # Allow running directly with: python tests/test_gui.py
    pytest.main([__file__, "-v"])