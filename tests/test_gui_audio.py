"""Headless tests for gui_audio.MusicPlayer using SDL_AUDIODRIVER=dummy."""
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

from gui.audio import MusicPlayer


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_music_player_play_stop_without_crashing():
    """MusicPlayer loads assets/audio/dungeon_theme.ogg and plays/stops cleanly under dummy driver."""
    player = MusicPlayer()
    try:
        assert player.volume == pytest.approx(0.5)
        assert player.muted is False
        player.play(loops=-1)
        player.stop()
    finally:
        player.shutdown()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_music_player_volume_clamps():
    """Volume property and adjust_volume clamp strictly to [0.0, 1.0]."""
    player = MusicPlayer()
    try:
        assert player.volume == pytest.approx(0.5)

        player.volume = -0.5
        assert player.volume == pytest.approx(0.0)

        player.volume = 1.75
        assert player.volume == pytest.approx(1.0)

        player.volume = 0.3
        assert player.volume == pytest.approx(0.3)

        player.adjust_volume(0.1)
        assert player.volume == pytest.approx(0.4)

        for _ in range(20):
            player.adjust_volume(0.1)
        assert player.volume == pytest.approx(1.0)

        for _ in range(20):
            player.adjust_volume(-0.1)
        assert player.volume == pytest.approx(0.0)
    finally:
        player.shutdown()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_music_player_toggle_mute_flips_state():
    """toggle_mute flips muted state and updates status_text."""
    player = MusicPlayer()
    try:
        assert player.muted is False
        if player.available:
            assert player.status_text == "MUSIC ON 50%"

        new_state = player.toggle_mute()
        assert new_state is True
        assert player.muted is True
        assert player.status_text == "MUSIC OFF"

        new_state = player.toggle_mute()
        assert new_state is False
        assert player.muted is False
        if player.available:
            assert player.status_text == "MUSIC ON 50%"
    finally:
        player.shutdown()


@pytest.mark.skipif(not PYGAME_AVAILABLE, reason="pygame not installed")
def test_music_player_missing_file_does_not_raise(capsys):
    """Missing audio file runs silently, prints one warning, and never raises."""
    player = MusicPlayer(music_path="assets/audio/definitely_missing_track.ogg")
    captured = capsys.readouterr()

    assert player.available is False
    assert "Warning" in captured.out
    assert player.status_text == "MUSIC OFF"

    # All operations must remain safe no-ops without raising
    player.play(loops=-1)
    player.volume = 0.8
    assert player.volume == pytest.approx(0.8)
    assert player.toggle_mute() is True
    assert player.toggle_mute() is False
    player.stop()
    player.shutdown()
