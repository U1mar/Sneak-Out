"""Background music player for the Adaptive Enemies Pygame GUI."""
from __future__ import annotations

import os
from typing import Optional

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from gui.constants import (
    DEFAULT_MUSIC_PATH,
    MUSIC_DEFAULT_VOLUME,
    MUSIC_VOLUME_STEP,
    MUSIC_FADEOUT_MS,
)


class MusicPlayer:
    """Safe wrapper around pygame.mixer.music for looping background music.

    If pygame.mixer fails to initialize or the audio file is missing,
    this player degrades gracefully to silent mode and prints one warning.
    """

    def __init__(
        self,
        music_path: Optional[str] = None,
        volume: float = MUSIC_DEFAULT_VOLUME,
    ) -> None:
        self._explicit_path = music_path is not None
        self._music_path = music_path if music_path is not None else DEFAULT_MUSIC_PATH
        self._volume = self._clamp_volume(volume)
        self._muted = False
        self._available = False
        self._playing = False
        self._warned = False

        self._init_and_load()

    @staticmethod
    def _clamp_volume(value: float) -> float:
        return max(0.0, min(1.0, float(value)))

    def _warn_once(self, message: str) -> None:
        if not self._warned:
            self._warned = True
            print(f"[gui_audio] Warning: {message}")

    def _resolve_path(self) -> Optional[str]:
        if os.path.isfile(self._music_path):
            return self._music_path
        # Only fall back to repo-relative lookup for the default path
        if not self._explicit_path:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            candidate = os.path.join(base_dir, self._music_path)
            if os.path.isfile(candidate):
                return candidate
        return None

    def _init_and_load(self) -> None:
        if pygame is None:
            self._warn_once("pygame is not available; background music disabled.")
            return

        resolved = self._resolve_path()
        if resolved is None:
            self._warn_once(
                f"music file not found at '{self._music_path}'; running silently."
            )
            return

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(resolved)
            pygame.mixer.music.set_volume(0.0 if self._muted else self._volume)
            self._available = True
        except Exception as exc:
            self._available = False
            self._warn_once(f"failed to initialize audio ({exc}); running silently.")

    @property
    def available(self) -> bool:
        """Whether mixer initialized and the track loaded successfully."""
        return self._available

    @property
    def muted(self) -> bool:
        """Whether music playback is currently muted."""
        return self._muted

    @property
    def is_playing(self) -> bool:
        """Whether playback has been started and not stopped."""
        return self._playing

    @property
    def volume(self) -> float:
        """Music volume clamped to [0.0, 1.0]."""
        return self._volume

    @volume.setter
    def volume(self, value: float) -> None:
        self._volume = self._clamp_volume(value)
        if self._available and not self._muted:
            try:
                pygame.mixer.music.set_volume(self._volume)
            except Exception:
                pass

    def adjust_volume(self, delta: float = MUSIC_VOLUME_STEP) -> float:
        """Change volume by delta (clamped 0..1) and return the new volume."""
        self.volume = round(self._volume + delta, 4)
        return self._volume

    def play(self, loops: int = -1) -> None:
        """Start playing the loaded music track (loops=-1 loops indefinitely)."""
        if not self._available:
            return
        try:
            pygame.mixer.music.set_volume(0.0 if self._muted else self._volume)
            pygame.mixer.music.play(loops=loops)
            self._playing = True
        except Exception as exc:
            self._available = False
            self._playing = False
            self._warn_once(f"failed to play music ({exc}); running silently.")

    def stop(self, fadeout_ms: int = MUSIC_FADEOUT_MS) -> None:
        """Stop playback with a 1-second fade-out by default."""
        self._playing = False
        if not self._available:
            return
        try:
            if fadeout_ms > 0:
                pygame.mixer.music.fadeout(int(fadeout_ms))
            else:
                pygame.mixer.music.stop()
        except Exception:
            pass

    def shutdown(self) -> None:
        """Immediately stop music playback on application exit."""
        self._playing = False
        if pygame is None:
            return
        try:
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
        except Exception:
            pass

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new muted flag."""
        self._muted = not self._muted
        if self._available:
            try:
                pygame.mixer.music.set_volume(0.0 if self._muted else self._volume)
            except Exception:
                pass
        return self._muted

    @property
    def status_text(self) -> str:
        """Human-readable speaker indicator text for status bar / menu."""
        if self._muted or not self._available:
            return "MUSIC OFF"
        pct = int(round(self._volume * 100))
        return f"MUSIC ON {pct}%"
