"""Headless tests for demo mode (BotDriver, overlays, menu, panel strip)."""
from __future__ import annotations

import os
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

from sim.bots import FixedRouteBot, RotatingBot
from game.engine import Game
from gui.demo import (
    BotDriver,
    DEMO_BOT_MODES,
    MODE_FIXED,
    MODE_ROTATING,
    draw_demo_banner,
    draw_demo_summary,
)
from gui import (
    MenuState,
    build_menu_level_entries,
    compute_tile_size,
    draw_entities,
    draw_glows,
    draw_map,
    draw_menu,
    draw_panel,
    draw_status_bar,
    handle_menu_state_event,
    init_sprite_cache,
    window_size,
)
from gui.replay import Recorder


def _play_n_rounds(driver: BotDriver, n_rounds: int, recorder=None) -> None:
    """Helper: drive BotDriver synchronously through n_rounds using step_once()."""
    for round_idx in range(n_rounds):
        safety = 0
        while not driver.round_ended and not driver.finished and safety < 1000:
            driver.step_once(recorder=recorder)
            safety += 1
        assert driver.round_ended or driver.finished, f"Round {round_idx + 1} did not terminate"
        if round_idx < n_rounds - 1:
            started = driver.start_next_round(recorder=recorder)
            assert started is True


@pytest.mark.parametrize("mode,expected_cls", [
    (MODE_FIXED, FixedRouteBot),
    (MODE_ROTATING, RotatingBot),
])
def test_bot_driver_plays_3_rounds_level_1(mode, expected_cls):
    """BotDriver for each bot mode reuses bots.py and plays 3 rounds on level 1 without error."""
    game = Game(level=1, seed=42)
    rec = Recorder()
    rec.start_round(game)

    driver = BotDriver(game=game, mode=mode, total_rounds=3, seed=42, speed=8)
    assert isinstance(driver.bot, expected_cls)

    _play_n_rounds(driver, 3, recorder=rec)

    assert len(driver.results) == 3
    assert all(r in ("caught", "escaped") for r in driver.results)
    assert driver.finished is True
    assert driver.rounds_remaining == 0
    # Learning persists across rounds (tracker recorded visits)
    assert len(game.tracker.probability_map()) > 0
    # Replay recorded all 3 rounds
    assert rec.store.latest is not None


def test_rotating_bot_uses_different_route_after_3_rounds():
    """RotatingBot via BotDriver stays on one route for rounds 1-3 and switches on round 4."""
    game = Game(level=1, seed=0)
    driver = BotDriver(game=game, mode=MODE_ROTATING, total_rounds=6, seed=42, speed=10)

    _play_n_rounds(driver, 4)

    assert len(driver.round_routes) == 4
    r1, r2, r3, r4 = driver.round_routes
    assert r1 is not None
    assert r1 == r2 == r3, f"First 3 rounds should share a route, got {driver.round_routes}"
    assert r4 != r1, f"Round 4 should switch to a different route, got {driver.round_routes}"


def test_speed_clamps_between_2_and_20():
    """BotDriver speed clamps strictly between 2 and 20."""
    game = Game(level=1, seed=42)
    driver = BotDriver(game=game, mode=MODE_FIXED, total_rounds=5, seed=42, speed=8)

    assert driver.speed == 8

    driver.speed = 1
    assert driver.speed == 2

    driver.speed = -10
    assert driver.speed == 2

    driver.speed = 50
    assert driver.speed == 20

    driver.speed = 12
    assert driver.speed == 12

    for _ in range(30):
        driver.adjust_speed(-2)
    assert driver.speed == 2

    for _ in range(30):
        driver.adjust_speed(2)
    assert driver.speed == 20

    # Constructor speed also clamps
    low = BotDriver(game=Game(level=1, seed=42), mode=MODE_FIXED, total_rounds=3, speed=0)
    high = BotDriver(game=Game(level=1, seed=42), mode=MODE_FIXED, total_rounds=3, speed=99)
    assert low.speed == 2
    assert high.speed == 20


def test_summary_counts_match_recorded_results():
    """Summary escaped/caught counts and capture rate match recorded round results."""
    game = Game(level=1, seed=42)
    driver = BotDriver(game=game, mode=MODE_FIXED, total_rounds=5, seed=42, speed=10)

    _play_n_rounds(driver, 5)
    summary = driver.get_summary()

    expected_escaped = sum(1 for r in driver.results if r == "escaped")
    expected_caught = sum(1 for r in driver.results if r == "caught")

    assert summary["total_rounds"] == 5
    assert summary["completed_rounds"] == len(driver.results) == 5
    assert summary["escaped"] == expected_escaped
    assert summary["caught"] == expected_caught
    assert summary["escaped"] + summary["caught"] == summary["completed_rounds"]
    assert summary["capture_rate"] == pytest.approx(expected_caught / 5.0)
    assert summary["escape_rate"] == pytest.approx(expected_escaped / 5.0)
    assert summary["results"] == driver.results


@pytest.mark.parametrize("mode", [MODE_FIXED, MODE_ROTATING])
def test_bot_moves_every_step_and_completes_route_all_levels(mode):
    """Both bot modes move smoothly every turn without stalling or oscillating and escape when unobstructed."""
    for level in range(1, 5):
        game = Game(level=level, seed=42)
        game.enemies.clear()
        driver = BotDriver(game=game, mode=mode, total_rounds=1, seed=42, speed=8)

        prev_pos = driver.player_pos
        steps = 0
        while not driver.round_ended and not driver.finished and steps < 500:
            driver.step_once()
            assert driver.player_pos != prev_pos, f"{mode} stalled at {prev_pos} on level {level}"
            prev_pos = driver.player_pos
            steps += 1

        assert driver.last_escaped is True, f"{mode} failed to escape unobstructed level {level}"
        assert game.got_key is True


def test_demo_mode_with_zero_rounds_does_nothing():
    """Demo mode with 0 rounds left does nothing on step_once and update."""
    game = Game(level=1, seed=42)
    start_pos = game.grid.start
    driver = BotDriver(game=game, mode=MODE_FIXED, total_rounds=0, seed=42, speed=8)

    assert driver.finished is True
    assert driver.show_summary is True
    assert driver.rounds_remaining == 0

    assert driver.step_once() is None
    assert driver.update(1.0) is False
    assert driver.start_next_round() is False
    assert driver.results == []
    assert game.turn_count == 0
    assert driver.player_pos == start_pos

    summary = driver.get_summary()
    assert summary["completed_rounds"] == 0
    assert summary["escaped"] == 0
    assert summary["caught"] == 0
    assert summary["capture_rate"] == 0.0


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_demo_overlays_panel_and_menu_render_headless():
    """Headless render test for updated menu, demo status bar, panel results strip, banner, and summary."""
    pygame.init()
    pygame.display.init()
    pygame.display.set_mode((1, 1))

    try:
        # Menu navigation and drawing
        entries = build_menu_level_entries()
        state = MenuState()
        menu_surf = pygame.Surface((800, 620))
        draw_menu(
            menu_surf,
            state.level_idx,
            entries,
            mode_idx=state.mode_idx,
            demo_rounds=state.demo_rounds,
            focus_row=state.focus_row,
            music_text="MUSIC ON 50%",
            music_on=True,
        )

        # TAB cycles mode
        handle_menu_state_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB), state, entries)
        assert state.mode_key == MODE_FIXED
        handle_menu_state_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB), state, entries)
        assert state.mode_key == MODE_ROTATING

        # Navigate to Rounds row and clamp 5..50
        state.focus_row = len(entries) + 1
        for _ in range(20):
            handle_menu_state_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT), state, entries)
        assert state.demo_rounds == 5
        for _ in range(20):
            handle_menu_state_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT), state, entries)
        assert state.demo_rounds == 50

        # Render full demo frame + banner + summary
        game = Game(level=1, seed=42)
        driver = BotDriver(game=game, mode=MODE_FIXED, total_rounds=3, seed=42, speed=8)
        _play_n_rounds(driver, 3)

        tile = compute_tile_size(1440, 900, game.grid.width, game.grid.height)
        w, h = window_size(game.grid, tile)
        screen = pygame.Surface((w, h))
        sprites = init_sprite_cache(tile)

        draw_map(screen, game, sprites, tile, (0, 0), game.level_obj.seed)
        draw_glows(screen, game, tile, (0, 0), 0.5)
        draw_entities(screen, game, driver.player_pos, sprites, tile, (0, 0), 0.5)
        draw_panel(
            screen,
            game,
            player_pos=driver.player_pos,
            show_heatmap=True,
            sprites=sprites,
            tile=tile,
            origin=(0, 0),
            last_result=driver.last_result,
            demo_results=driver.results,
            demo_total_rounds=driver.total_rounds,
        )
        draw_status_bar(
            screen,
            game,
            driver.player_pos,
            tile,
            (0, 0),
            demo_text=driver.status_text,
            music_text="MUSIC ON 50%",
            music_on=True,
        )
        draw_demo_banner(screen, driver, tile=tile, origin=(0, 0))
        draw_demo_summary(screen, driver, tile=tile, origin=(0, 0))
    finally:
        pygame.quit()
