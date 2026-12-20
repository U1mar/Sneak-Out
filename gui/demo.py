"""Demo mode driver and overlays for the Adaptive Enemies Pygame GUI.

Reuses existing bot classes from bots.py (FixedRouteBot, RotatingBot) and drives
them through the exact same Game.step() calls used by human play so heatmap,
side panel, replay recorder, and enemy learning all work identically.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from sim.bots import FixedRouteBot, RotatingBot, find_path_to
from game.engine import Game
from game.grid import Position
from gui.constants import (
    TILE,
    COL_PANEL_TEXT,
    COL_PANEL_ACCENT,
    COL_PANEL_DIM,
    COL_CAUGHT,
    COL_ESCAPED,
    COL_DEMO_STATUS,
    COL_SUMMARY_BG,
    COL_SUMMARY_CARD_BG,
    COL_SUMMARY_BORDER,
    COL_CHART_BG,
    COL_CHART_GRID,
    DEMO_DEFAULT_ROUNDS,
    DEMO_DEFAULT_SPEED,
    DEMO_MIN_SPEED,
    DEMO_MAX_SPEED,
    DEMO_ROUND_BANNER_SECONDS,
    DEMO_SUMMARY_BAR_HEIGHT,
    DEMO_SUMMARY_BAR_GAP,
)

# ============================================================
# MODE DEFINITIONS
# ============================================================

MODE_HUMAN = "human"
MODE_FIXED = "fixed"
MODE_ROTATING = "rotating"


@dataclass(frozen=True)
class ModeSpec:
    """Display metadata for a start-menu play mode."""
    key: str
    label: str
    short_name: str
    description: str


MENU_MODES: List[ModeSpec] = [
    ModeSpec(
        key=MODE_HUMAN,
        label="I play",
        short_name="Human",
        description="Human control: move with WASD / Arrow keys to steal the key and escape.",
    ),
    ModeSpec(
        key=MODE_FIXED,
        label="Bot: same route every round",
        short_name="FixedRouteBot",
        description="FixedRouteBot: follows the same corridor every round so enemies adapt fast.",
    ),
    ModeSpec(
        key=MODE_ROTATING,
        label="Bot: new route every 3 rounds",
        short_name="RotatingBot",
        description="RotatingBot: switches to a new level route every 3 rounds to challenge enemies.",
    ),
]

DEMO_BOT_MODES: List[str] = [MODE_FIXED, MODE_ROTATING]

_MODE_LOOKUP: Dict[str, ModeSpec] = {m.key: m for m in MENU_MODES}


def get_mode_spec(mode: str) -> ModeSpec:
    """Return ModeSpec for a mode key."""
    if mode not in _MODE_LOOKUP:
        raise ValueError(f"Unknown mode: {mode!r}")
    return _MODE_LOOKUP[mode]


def next_demo_bot_mode(mode: str) -> str:
    """Cycle between demo bot modes."""
    if mode not in DEMO_BOT_MODES:
        return DEMO_BOT_MODES[0]
    idx = DEMO_BOT_MODES.index(mode)
    return DEMO_BOT_MODES[(idx + 1) % len(DEMO_BOT_MODES)]


def create_bot(mode: str, seed: int = 0):
    """Instantiate the reused bot from bots.py for the given demo mode."""
    if mode == MODE_FIXED:
        return FixedRouteBot(seed=seed)
    if mode == MODE_ROTATING:
        return RotatingBot(seed=seed)
    raise ValueError(f"Unsupported demo bot mode: {mode!r}")


# ============================================================
# BOT DRIVER
# ============================================================

class BotDriver:
    """Drives a bot from bots.py through Game.step() at a configurable tick rate."""

    def __init__(
        self,
        game: Game,
        mode: str = MODE_FIXED,
        total_rounds: int = DEMO_DEFAULT_ROUNDS,
        seed: int = 0,
        speed: int = DEMO_DEFAULT_SPEED,
    ) -> None:
        if mode not in DEMO_BOT_MODES:
            raise ValueError(f"BotDriver requires a bot mode ({DEMO_BOT_MODES}), got {mode!r}")

        self.game = game
        self.mode = mode
        self.seed = seed
        self.total_rounds = max(0, int(total_rounds))
        self._speed = self._clamp_speed(speed)
        self.paused = False

        # Ensure level routes are attached to grid for route-based bots
        if (
            not getattr(self.game.grid, "routes", None)
            and getattr(self.game, "level_obj", None) is not None
            and self.game.level_obj.routes
        ):
            self.game.grid.routes = self.game.level_obj.routes

        self.bot = create_bot(mode, seed=seed)
        self.max_turns = int(self.game.config.get("max_turns", 500))

        self.player_pos: Position = self.game.grid.start
        self.player_path: List[Position] = [self.player_pos]

        self.results: List[str] = []
        self.round_turns: List[int] = []
        self.round_routes: List[Optional[int]] = []
        self._round_route_captured = False
        self._active_route: Optional[List[Position]] = None
        self._active_route_idx: Optional[int] = None
        self._route_step_idx: int = 0

        self.round_ended = False
        self.last_caught = False
        self.last_escaped = False
        self.last_result: Optional[str] = None
        self.banner_timer = 0.0
        self._tick_accum = 0.0

        if self.total_rounds <= 0:
            self.current_round = 0
            self.finished = True
            self.show_summary = True
        else:
            self.current_round = 1
            self.finished = False
            self.show_summary = False
            if hasattr(self.bot, "new_round"):
                self.bot.new_round()
            self._prepare_round_route()

    @staticmethod
    def _clamp_speed(value: int) -> int:
        return max(DEMO_MIN_SPEED, min(DEMO_MAX_SPEED, int(value)))

    @property
    def speed(self) -> int:
        """Bot tick rate in turns per second, clamped between 2 and 20."""
        return self._speed

    @speed.setter
    def speed(self, value: int) -> None:
        self._speed = self._clamp_speed(value)

    def adjust_speed(self, delta: int) -> int:
        """Adjust bot speed by delta (clamped 2..20) and return new speed."""
        self.speed = self._speed + delta
        return self._speed

    def toggle_pause(self) -> bool:
        """Toggle pause state and return new paused flag."""
        self.paused = not self.paused
        return self.paused

    @property
    def bot_name(self) -> str:
        return get_mode_spec(self.mode).short_name

    @property
    def rounds_remaining(self) -> int:
        return max(0, self.total_rounds - len(self.results))

    @property
    def status_text(self) -> str:
        shown_round = min(self.current_round, self.total_rounds) if self.total_rounds > 0 else 0
        base = f"DEMO: {self.bot_name}, round {shown_round}/{self.total_rounds}, speed {self._speed}x"
        if self.paused:
            base += " [PAUSED]"
        return base

    def _prepare_round_route(self) -> None:
        """Select this round's validated S->V->E route via the reused bot from bots.py.

        FixedRouteBot's legacy corridor waypoints can land on wall tiles on procedural
        maps, and RotatingBot's sampled waypoints stop before the vault/exit and can
        reset to start on enemy proximity. Querying the bot's route schedule and
        stepping cleanly along game.grid.routes[idx] preserves each bot's exact
        strategy while guaranteeing smooth, non-stuck S->V->E movement.
        """
        routes = getattr(self.game.grid, "routes", None) or []
        self._active_route = None
        self._active_route_idx = None
        self._route_step_idx = 0

        if not routes:
            return

        if self.mode == MODE_ROTATING:
            # Let RotatingBot initialize its seeded route_order and 3-round cycle index
            enemy_positions = [e.position for e in self.game.enemies]
            self.bot._get_next_step(self.game.grid, self.player_pos, enemy_positions)
            route_idx = int(getattr(self.bot, "current_route_idx", 0)) % len(routes)
        else:
            # FixedRouteBot: always takes the same route every round
            route_idx = 0

        self._active_route_idx = route_idx
        self._active_route = routes[route_idx]
        # Align starting index with player_pos (routes[idx][0] == grid.start)
        if self._active_route and self._active_route[0] == self.player_pos:
            self._route_step_idx = 0
        else:
            self._route_step_idx = 0

    def _choose_next_move(self) -> Position:
        """Compute the next walkable move for the current turn."""
        grid = self.game.grid

        # Primary path: walk step-by-step along the validated S->V->E route
        if self._active_route:
            route = self._active_route
            # Advance if we are already on the current route tile
            if self._route_step_idx < len(route) and route[self._route_step_idx] == self.player_pos:
                self._route_step_idx += 1

            if self._route_step_idx < len(route):
                candidate = route[self._route_step_idx]
                manhattan = abs(candidate[0] - self.player_pos[0]) + abs(candidate[1] - self.player_pos[1])
                if manhattan == 1 and grid.is_walkable(candidate):
                    return candidate
                return find_path_to(grid, self.player_pos, candidate)

            # Fallback once past route end (should already have escaped)
            goal = grid.exit if self.game.got_key else grid.vault
            return find_path_to(grid, self.player_pos, goal)

        # Legacy grids without grid.routes: delegate directly to bot with anti-stall fallback
        enemy_positions = [e.position for e in self.game.enemies]
        next_pos = self.bot(
            grid,
            self.player_pos,
            self.game.got_key,
            enemy_positions,
        )
        if not grid.is_walkable(next_pos) or next_pos == self.player_pos:
            goal = grid.exit if self.game.got_key else grid.vault
            next_pos = find_path_to(grid, self.player_pos, goal)
        return next_pos

    def step_once(self, recorder=None) -> Optional[Tuple[bool, bool, bool]]:
        """Ask the bot for one move and execute it via game.step(move).

        Returns (caught, got_key, escaped), or None if no step was taken
        (e.g., 0 rounds left, finished, or waiting on between-round banner).
        """
        if self.total_rounds <= 0 or self.finished or self.round_ended:
            return None

        next_pos = self._choose_next_move()
        if not self.game.grid.is_walkable(next_pos):
            next_pos = self.player_pos

        # Capture the route selected for this round on the first step
        if not self._round_route_captured:
            self._round_route_captured = True
            route_id = (
                self._active_route_idx
                if self._active_route_idx is not None
                else getattr(self.bot, "current_route_idx", None)
            )
            self.round_routes.append(route_id)

        # Mirror human gameplay in gui.py
        self.game._last_player_pos = self.player_pos
        caught, got_key, escaped = self.game.step(next_pos)
        self.player_pos = next_pos
        self.player_path.append(self.player_pos)

        if recorder is not None:
            recorder.record(self.game)

        timed_out = (not caught and not escaped and self.game.turn_count >= self.max_turns)
        if caught or escaped or timed_out:
            result = "escaped" if escaped else "caught"
            self.last_caught = not escaped
            self.last_escaped = escaped
            self.last_result = result
            self.round_ended = True
            self.banner_timer = DEMO_ROUND_BANNER_SECONDS
            self.results.append(result)
            self.round_turns.append(self.game.turn_count)

            if recorder is not None:
                recorder.finish_round(self.game, result)

            if len(self.results) >= self.total_rounds:
                self.finished = True

        return caught, got_key, escaped

    def start_next_round(self, recorder=None) -> bool:
        """Reset enemies (keeping learning) and start the next round.

        Returns True if a new round started, False if all rounds are done.
        """
        if self.total_rounds <= 0 or len(self.results) >= self.total_rounds:
            self.finished = True
            self.round_ended = False
            self.show_summary = True
            return False

        self.game.reset_enemies()
        self.player_pos = self.game.grid.start
        self.player_path = [self.player_pos]
        self.current_round += 1
        self.round_ended = False
        self.last_caught = False
        self.last_escaped = False
        self.banner_timer = 0.0
        self._tick_accum = 0.0
        self._round_route_captured = False

        if hasattr(self.bot, "new_round"):
            self.bot.new_round()
        self._prepare_round_route()

        if recorder is not None:
            recorder.start_round(self.game)

        return True

    def update(self, dt: float, recorder=None) -> bool:
        """Advance demo timing by dt seconds. Returns True if state changed."""
        if self.total_rounds <= 0 or self.paused or self.show_summary:
            return False

        if self.round_ended:
            self.banner_timer -= dt
            if self.banner_timer <= 0.0:
                if self.finished:
                    self.round_ended = False
                    self.show_summary = True
                else:
                    self.start_next_round(recorder=recorder)
            return True

        if self.finished:
            self.show_summary = True
            return False

        # Cap dt spike (e.g. after level/sprite loading) so the bot steps smoothly
        self._tick_accum += min(max(0.0, dt), 0.25)
        interval = 1.0 / float(self._speed)
        stepped = False
        while self._tick_accum >= interval and not self.round_ended and not self.finished:
            self._tick_accum -= interval
            self.step_once(recorder=recorder)
            stepped = True
        return stepped

    def get_summary(self) -> Dict[str, object]:
        """Compute summary statistics matching the recorded round results."""
        completed = len(self.results)
        escaped_count = sum(1 for r in self.results if r == "escaped")
        caught_count = sum(1 for r in self.results if r == "caught")
        capture_rate = (caught_count / completed) if completed > 0 else 0.0
        escape_rate = (escaped_count / completed) if completed > 0 else 0.0
        return {
            "mode": self.mode,
            "bot_name": self.bot_name,
            "total_rounds": self.total_rounds,
            "completed_rounds": completed,
            "escaped": escaped_count,
            "caught": caught_count,
            "capture_rate": capture_rate,
            "escape_rate": escape_rate,
            "results": list(self.results),
            "round_turns": list(self.round_turns),
        }


# ============================================================
# DEMO OVERLAY RENDERING
# ============================================================

def draw_demo_banner(
    screen: "pygame.Surface",
    driver: BotDriver,
    tile: int = TILE,
    origin: Tuple[int, int] = (0, 0),
) -> None:
    """Draw the brief (~1.2s) between-round banner over the map during demo mode."""
    if pygame is None:
        return

    grid = driver.game.grid
    ox, oy = origin
    map_w = grid.width * tile
    map_h = grid.height * tile

    overlay = pygame.Surface((map_w, map_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 165))
    screen.blit(overlay, (ox, oy))

    title_font = pygame.font.Font(None, 56)
    sub_font = pygame.font.Font(None, 26)
    small_font = pygame.font.Font(None, 22)

    if driver.last_escaped:
        color = COL_ESCAPED
        main_text = "ESCAPED"
        detail = f"{driver.bot_name} escaped in {driver.game.turn_count} turns"
    else:
        color = COL_CAUGHT
        main_text = "CAUGHT"
        detail = f"{driver.bot_name} caught on turn {driver.game.turn_count}"

    cx = ox + map_w // 2
    cy = oy + map_h // 2

    main_surf = title_font.render(main_text, True, color)
    screen.blit(main_surf, main_surf.get_rect(center=(cx, cy - 32)))

    detail_surf = sub_font.render(detail, True, COL_PANEL_TEXT)
    screen.blit(detail_surf, detail_surf.get_rect(center=(cx, cy + 12)))

    if driver.finished:
        next_msg = "Preparing demo summary..."
    else:
        next_msg = f"Round {len(driver.results)}/{driver.total_rounds} complete — starting next round..."
    next_surf = small_font.render(next_msg, True, COL_DEMO_STATUS)
    screen.blit(next_surf, next_surf.get_rect(center=(cx, cy + 46)))


def draw_demo_summary(
    screen: "pygame.Surface",
    driver: BotDriver,
    tile: int = TILE,
    origin: Tuple[int, int] = (0, 0),
) -> None:
    """Draw the end-of-demo summary overlay with stats and per-round bar chart."""
    if pygame is None:
        return

    grid = driver.game.grid
    ox, oy = origin
    map_w = grid.width * tile
    map_h = grid.height * tile

    # Dim map area
    overlay = pygame.Surface((map_w, map_h), pygame.SRCALPHA)
    overlay.fill(COL_SUMMARY_BG)
    screen.blit(overlay, (ox, oy))

    summary = driver.get_summary()
    completed = int(summary["completed_rounds"])
    escaped_count = int(summary["escaped"])
    caught_count = int(summary["caught"])
    capture_rate = float(summary["capture_rate"])
    results: List[str] = list(summary["results"])
    turns: List[int] = list(summary["round_turns"])

    # Card bounds centered in map area
    card_w = min(max(440, int(map_w * 0.78)), map_w - 32)
    card_h = min(max(340, int(map_h * 0.78)), map_h - 32)
    card_x = ox + (map_w - card_w) // 2
    card_y = oy + (map_h - card_h) // 2
    card_rect = pygame.Rect(card_x, card_y, card_w, card_h)

    pygame.draw.rect(screen, COL_SUMMARY_CARD_BG, card_rect, border_radius=8)
    pygame.draw.rect(screen, COL_SUMMARY_BORDER, card_rect, 2, border_radius=8)

    title_font = pygame.font.Font(None, 40)
    sub_font = pygame.font.Font(None, 24)
    stat_font = pygame.font.Font(None, 28)
    small_font = pygame.font.Font(None, 20)
    tiny_font = pygame.font.Font(None, 16)

    cx = card_rect.centerx
    y = card_rect.y + 20

    # Header
    title_surf = title_font.render("DEMO SUMMARY", True, COL_PANEL_ACCENT)
    screen.blit(title_surf, title_surf.get_rect(centerx=cx, top=y))
    y += title_surf.get_height() + 4

    subtitle = f"{driver.bot_name}  |  Level {driver.game.level}  |  {completed}/{driver.total_rounds} Rounds"
    sub_surf = sub_font.render(subtitle, True, COL_PANEL_DIM)
    screen.blit(sub_surf, sub_surf.get_rect(centerx=cx, top=y))
    y += sub_surf.get_height() + 18

    # Stats row (3 columns: Escaped, Caught, Capture Rate)
    col_w = (card_w - 40) // 3
    stats = [
        ("ESCAPED", f"{escaped_count}", COL_ESCAPED),
        ("CAUGHT", f"{caught_count}", COL_CAUGHT),
        ("CAPTURE RATE", f"{capture_rate * 100:.1f}%", COL_DEMO_STATUS),
    ]
    for idx, (label, val, color) in enumerate(stats):
        col_cx = card_rect.x + 20 + col_w * idx + col_w // 2
        val_surf = stat_font.render(val, True, color)
        lbl_surf = tiny_font.render(label, True, COL_PANEL_DIM)
        screen.blit(val_surf, val_surf.get_rect(centerx=col_cx, top=y))
        screen.blit(lbl_surf, lbl_surf.get_rect(centerx=col_cx, top=y + val_surf.get_height() + 2))
    y += stat_font.get_linesize() + tiny_font.get_linesize() + 18

    # Per-round bar chart
    chart_title = small_font.render("Per-Round Outcomes (Red = Caught, Green = Escaped)", True, COL_PANEL_TEXT)
    screen.blit(chart_title, chart_title.get_rect(centerx=cx, top=y))
    y += chart_title.get_height() + 8

    chart_pad_x = 24
    chart_w = card_w - chart_pad_x * 2
    footer_reserve = 50
    avail_chart_h = max(60, min(DEMO_SUMMARY_BAR_HEIGHT + 24, card_rect.bottom - footer_reserve - y))
    chart_rect = pygame.Rect(card_rect.x + chart_pad_x, y, chart_w, avail_chart_h)

    pygame.draw.rect(screen, COL_CHART_BG, chart_rect, border_radius=4)
    pygame.draw.rect(screen, COL_CHART_GRID, chart_rect, 1, border_radius=4)

    if results:
        inner_pad = 10
        plot_x = chart_rect.x + inner_pad
        plot_y = chart_rect.y + inner_pad
        plot_w = chart_rect.width - inner_pad * 2
        plot_h = chart_rect.height - inner_pad * 2 - 14

        # Baseline
        base_y = plot_y + plot_h
        pygame.draw.line(screen, COL_CHART_GRID, (plot_x, base_y), (plot_x + plot_w, base_y), 1)

        n = len(results)
        gap = DEMO_SUMMARY_BAR_GAP if n <= 25 else 2
        bar_w = max(4, (plot_w - gap * (n - 1)) // n)
        total_bars_w = bar_w * n + gap * (n - 1)
        start_x = plot_x + max(0, (plot_w - total_bars_w) // 2)

        max_turns = max(turns) if turns and max(turns) > 0 else 1

        for i, res in enumerate(results):
            bx = start_x + i * (bar_w + gap)
            bar_color = COL_ESCAPED if res == "escaped" else COL_CAUGHT
            # Scale height by turns survived (minimum 35% of plot height so every bar is prominent)
            t_val = turns[i] if i < len(turns) else max_turns
            ratio = 0.35 + 0.65 * (t_val / max_turns)
            bh = max(10, int(plot_h * ratio))
            bar_rect = pygame.Rect(bx, base_y - bh, bar_w, bh)
            pygame.draw.rect(screen, bar_color, bar_rect, border_radius=2)

            # Label round number when bars are wide enough (or every 5th round)
            if bar_w >= 14 or i == 0 or i == n - 1 or (i + 1) % 5 == 0:
                lbl = tiny_font.render(str(i + 1), True, COL_PANEL_DIM)
                screen.blit(lbl, lbl.get_rect(centerx=bar_rect.centerx, top=base_y + 2))
    else:
        empty_surf = small_font.render("No rounds completed", True, COL_PANEL_DIM)
        screen.blit(empty_surf, empty_surf.get_rect(center=chart_rect.center))

    # Footer prompt
    footer_surf = sub_font.render(
        "Press Enter for the menu, R to run again", True, COL_PANEL_TEXT
    )
    screen.blit(
        footer_surf,
        footer_surf.get_rect(centerx=cx, bottom=card_rect.bottom - 16),
    )
