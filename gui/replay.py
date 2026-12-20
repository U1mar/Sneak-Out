"""gui_replay.py - Replay system plugin.

Provides recorder for capturing rounds and ReplayPlayer for playback
with timeline scrubber UI.
"""
from __future__ import annotations

from typing import Optional, Tuple, List, Dict
import time

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from game.replay import RoundRecorder, ReplayStore, ReplayPlayer, draw_timeline, Frame
from game.engine import Game
from gui.constants import (
    TIMELINE_H, TIMELINE_HANDLE_RADIUS, TIMELINE_TRACK_HEIGHT,
    COL_PANEL_BG, COL_PANEL_BORDER, COL_PANEL_TEXT, COL_PANEL_ACCENT, COL_PANEL_DIM,
    COL_CAUGHT, COL_ESCAPED, REPLAY_FPS,
)


# ----------------------------------------------------------------------
# Recorder singleton
# ----------------------------------------------------------------------

class Recorder:
    """Manages round recording and replay storage."""

    def __init__(self, keep: int = 20):
        self.store = ReplayStore(keep=keep)
        self.recorder: Optional[RoundRecorder] = None
        self.current_recording: Optional[RoundRecorder] = None

    def start_round(self, game: Game) -> None:
        """Begin recording a new round."""
        self.recorder = RoundRecorder(game.round_number, game.level_obj.seed)
        self.current_recording = self.recorder

    def record(self, game: Game) -> None:
        """Record current game state (call each turn)."""
        if self.recorder is None:
            return

        player_pos = getattr(game, '_last_player_pos', game.grid.start)
        guard_positions = [e.position for e in game.enemies]
        guard_states = [e.state.name for e in game.enemies]

        self.recorder.capture(
            game.turn_count,
            player_pos,
            guard_positions,
            guard_states,
            caught=False  # Will be updated on round end
        )

    def finish_round(self, game: Game, result: str) -> None:
        """Finish recording the current round with heatmap snapshot."""
        if self.recorder is None:
            return

        heatmap = game.tracker.probability_map()
        finished = self.recorder.finish(result, heatmap)
        self.store.add(finished)
        self.recorder = None
        self.current_recording = None

    def get_latest_replay(self) -> Optional[ReplayPlayer]:
        """Get a ReplayPlayer for the latest round."""
        rec = self.store.latest
        if rec:
            return ReplayPlayer(rec, fps=REPLAY_FPS)
        return None

    def get_replay(self, index: int) -> Optional[ReplayPlayer]:
        """Get a ReplayPlayer for a specific stored round."""
        if 0 <= index < len(self.store.rounds):
            return ReplayPlayer(self.store.rounds[index], fps=REPLAY_FPS)
        return None


# Global recorder instance
recorder = Recorder(keep=20)


# ----------------------------------------------------------------------
# Replay UI drawing
# ----------------------------------------------------------------------

def draw_replay_overlay(
    screen: "pygame.Surface",
    game: Game,
    player: ReplayPlayer,
    tile: int,
    origin: Tuple[int, int],
    font: "pygame.font.Font",
    small_font: "pygame.font.Font",
) -> None:
    """
    Draw replay overlay: ghost entities + timeline.

    Args:
        screen: Target surface
        game: Game instance (for grid info)
        player: ReplayPlayer instance
        tile: Current tile size
        origin: Map origin
        font: Main font
        small_font: Small font
    """
    if pygame is None or player.frame is None:
        return

    grid = game.grid
    ox, oy = origin
    frame = player.frame

    # Draw ghost player
    px, py = frame.player
    player_rect = pygame.Rect(ox + px * tile + 3, oy + py * tile + 3, tile - 6, tile - 6)
    player_surf = pygame.Surface((tile - 6, tile - 6), pygame.SRCALPHA)
    pygame.draw.ellipse(player_surf, (40, 230, 240, 180), player_surf.get_rect())
    screen.blit(player_surf, player_rect)

    # Draw ghost guards
    for pos, state in zip(frame.guards, frame.states):
        gx, gy = pos
        guard_rect = pygame.Rect(ox + gx * tile + 3, oy + gy * tile + 3, tile - 6, tile - 6)

        # Color by state
        if state == "PATROL":
            color = (94, 234, 212, 180)
            letter = 'P'
        elif state == "CHASE":
            color = (255, 84, 112, 180)
            letter = 'C'
        elif state == "FLANK":
            color = (255, 180, 84, 180)
            letter = 'F'
        else:
            color = (170, 170, 170, 180)
            letter = '?'

        guard_surf = pygame.Surface((tile - 6, tile - 6), pygame.SRCALPHA)
        pygame.draw.ellipse(guard_surf, color, guard_surf.get_rect())
        screen.blit(guard_surf, guard_rect)

        # State letter
        text = font.render(letter, True, (255, 255, 255))
        text_rect = text.get_rect(center=guard_rect.center)
        screen.blit(text, text_rect)

    # Draw timeline at bottom of map
    map_w = grid.width * tile
    map_h = grid.height * tile
    timeline_rect = pygame.Rect(ox, oy + map_h - TIMELINE_H, map_w, TIMELINE_H)

    # Background
    pygame.draw.rect(screen, COL_PANEL_BG, timeline_rect)
    pygame.draw.line(screen, COL_PANEL_BORDER, (ox, oy + map_h - TIMELINE_H), (ox + map_w, oy + map_h - TIMELINE_H), 2)

    # Timeline track
    track_x = timeline_rect.x + 20
    track_y = timeline_rect.centery
    track_w = timeline_rect.w - 40

    # Track background
    track_rect = pygame.Rect(track_x, track_y - TIMELINE_TRACK_HEIGHT // 2, track_w, TIMELINE_TRACK_HEIGHT)
    pygame.draw.rect(screen, (35, 38, 48), track_rect, border_radius=TIMELINE_TRACK_HEIGHT // 2)

    # Progress fill
    progress_w = int(track_w * player.progress)
    if progress_w > 0:
        prog_rect = pygame.Rect(track_x, track_y - TIMELINE_TRACK_HEIGHT // 2, progress_w, TIMELINE_TRACK_HEIGHT)
        pygame.draw.rect(screen, COL_PANEL_ACCENT, prog_rect, border_radius=TIMELINE_TRACK_HEIGHT // 2)

    # Turn ticks
    n = len(player.rec)
    for k, f in enumerate(player.rec.frames):
        tx = track_x + int(track_w * (k / player.last if player.last else 0))
        if f.caught:
            pygame.draw.line(screen, COL_CAUGHT, (tx, track_y - 8), (tx, track_y + 8), 3)
        elif n <= 60:
            pygame.draw.line(screen, COL_PANEL_BORDER, (tx, track_y + 4), (tx, track_y + 8), 1)

    # Handle
    hx = track_x + int(track_w * player.progress)
    pygame.draw.circle(screen, (255, 255, 255), (hx, track_y), TIMELINE_HANDLE_RADIUS)
    pygame.draw.circle(screen, COL_PANEL_BORDER, (hx, track_y), TIMELINE_HANDLE_RADIUS, 2)

    # Labels
    label = f"Round {player.rec.round_no}  Turn {player.index + 1}/{max(n, 1)}  {'PLAY' if player.playing else 'PAUSE'}"
    label_surf = small_font.render(label, True, COL_PANEL_TEXT)
    screen.blit(label_surf, (timeline_rect.x + 10, timeline_rect.y + 2))

    # Controls hint
    hint = "P: Play/Pause  ←/→: Step  Home/End: Jump  ESC: Exit Replay"
    hint_surf = small_font.render(hint, True, COL_PANEL_DIM)
    hint_rect = hint_surf.get_rect(midbottom=(ox + map_w // 2, oy + map_h - TIMELINE_H - 4))
    screen.blit(hint_surf, hint_rect)


def draw_replay_controls(
    screen: "pygame.Surface",
    game: Game,
    player: ReplayPlayer,
    tile: int,
    origin: Tuple[int, int],
    font: "pygame.font.Font",
) -> None:
    """Draw replay control panel (alternative to timeline)."""
    # This is kept for compatibility but draw_replay_overlay is preferred
    pass


# ----------------------------------------------------------------------
# Frame data extraction (for replay drawing without full game)
# ----------------------------------------------------------------------

def get_frame_ghost_data(frame: Frame) -> List[Dict]:
    """Convert a replay frame to ghost entity data."""
    ghosts = []
    for pos, state in zip(frame.guards, frame.states):
        if state == "PATROL":
            color = (94, 234, 212, 180)
            letter = 'P'
        elif state == "CHASE":
            color = (255, 84, 112, 180)
            letter = 'C'
        elif state == "FLANK":
            color = (255, 180, 84, 180)
            letter = 'F'
        else:
            color = (170, 170, 170, 180)
            letter = '?'
        ghosts.append({"pos": pos, "color": color, "letter": letter})
    return ghosts


# ----------------------------------------------------------------------
# Fallback for when pygame not available
# ----------------------------------------------------------------------

if pygame is None:
    def draw_replay_overlay(screen, game, player, tile, origin, font, small_font):
        pass

    def draw_replay_controls(screen, game, player, tile, origin, font):
        pass

    class Recorder:
        def __init__(self, keep=20):
            pass
        def start_round(self, game): pass
        def record(self, game): pass
        def finish_round(self, game, result): pass
        def get_latest_replay(self): return None
        def get_replay(self, index): return None

    recorder = Recorder()