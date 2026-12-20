"""gui_heatmap.py - Heatmap overlay plugin.

Draws the tracker probability map as a smooth gradient overlay on the map.
Uses 5-stop purple->magenta->orange->yellow ramp with 3x3 box blur for smoothness.
"""
from __future__ import annotations

from typing import Dict, Tuple, Optional

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from game.grid import Grid, Position
from game.engine import Game
from gui.constants import (
    HEATMAP_STOPS, HEATMAP_MIN_ALPHA, HEATMAP_MAX_ALPHA,
    TILE,
)


# ----------------------------------------------------------------------
# Color interpolation
# ----------------------------------------------------------------------

def _lerp_color(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int], t: float) -> Tuple[int, int, int, int]:
    """Linear interpolate between two RGBA colors."""
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
        int(a[3] + (b[3] - a[3]) * t),
    )


def _prob_to_color(prob: float) -> Tuple[int, int, int, int]:
    """Map probability [0,1] to heatmap color using 5-stop gradient."""
    if prob <= 0.0:
        return (0, 0, 0, 0)

    # Find the segment
    for i in range(len(HEATMAP_STOPS) - 1):
        p1, c1 = HEATMAP_STOPS[i]
        p2, c2 = HEATMAP_STOPS[i + 1]
        if p1 <= prob <= p2:
            t = (prob - p1) / (p2 - p1) if p2 > p1 else 0
            return _lerp_color(c1, c2, t)

    # Beyond last stop
    return HEATMAP_STOPS[-1][1]


# ----------------------------------------------------------------------
# Box blur for smooth heatmap
# ----------------------------------------------------------------------

def _box_blur_3x3(grid_w: int, grid_h: int, prob_map: Dict[Position, float]) -> Dict[Position, float]:
    """Apply 3x3 box blur to probability map for smooth gradients."""
    blurred = {}

    for y in range(grid_h):
        for x in range(grid_w):
            pos = (x, y)
            if pos not in prob_map:
                continue

            # 3x3 neighborhood
            total = 0.0
            count = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < grid_w and 0 <= ny < grid_h:
                        npos = (nx, ny)
                        if npos in prob_map:
                            total += prob_map[npos]
                            count += 1

            if count > 0:
                blurred[pos] = total / count
            else:
                blurred[pos] = prob_map[pos]

    return blurred


# ----------------------------------------------------------------------
# Public draw function
# ----------------------------------------------------------------------

def draw_heatmap(
    screen: "pygame.Surface",
    game: Game,
    tile: int = TILE,
    origin: Tuple[int, int] = (0, 0),
) -> None:
    """
    Draw the heatmap overlay on the map.

    Args:
        screen: Target surface
        game: Game instance (provides tracker.probability_map())
        tile: Current tile size in pixels
        origin: (x, y) offset for map origin
    """
    if pygame is None:
        return

    grid = game.grid
    tracker = game.tracker

    prob_map = tracker.probability_map()
    if not prob_map:
        return

    ox, oy = origin

    # Apply 3x3 box blur for smooth interpolation
    blurred = _box_blur_3x3(grid.width, grid.height, prob_map)

    # Find max probability for normalization (so highest prob = full yellow)
    max_prob = max(blurred.values()) if blurred else 1.0
    if max_prob <= 0:
        return

    # Create a single surface for the entire heatmap for efficiency
    heat_w = grid.width * tile
    heat_h = grid.height * tile
    heat_surf = pygame.Surface((heat_w, heat_h), pygame.SRCALPHA)

    # Draw each tile
    for pos, prob in blurred.items():
        if prob <= 0.0:
            continue

        # Normalize by max so the hottest tile reaches the yellow stop
        norm_prob = min(1.0, prob / max_prob)
        color = _prob_to_color(norm_prob)

        x, y = pos
        rect = pygame.Rect(x * tile, y * tile, tile, tile)
        heat_surf.fill(color, rect)

    # Blit to screen at origin
    screen.blit(heat_surf, (ox, oy))


def draw_heatmap_legend(
    screen: "pygame.Surface",
    x: int,
    y: int,
    font: "pygame.font.Font",
    small_font: "pygame.font.Font",
) -> None:
    """
    Draw horizontal heatmap legend with gradient bar and LOW/HIGH labels.

    Args:
        screen: Target surface
        x, y: Top-left position
        font: Header font
        small_font: Label font
    """
    from gui.constants import (
        HEATMAP_LEGEND_WIDTH, HEATMAP_LEGEND_HEIGHT, HEATMAP_LEGEND_PADDING,
        COL_PANEL_BG, COL_PANEL_BORDER, COL_PANEL_TEXT, COL_PANEL_DIM, HEATMAP_STOPS,
    )

    # Background
    legend_rect = pygame.Rect(x, y, HEATMAP_LEGEND_WIDTH, HEATMAP_LEGEND_HEIGHT)
    pygame.draw.rect(screen, COL_PANEL_BG, legend_rect, border_radius=4)
    pygame.draw.rect(screen, COL_PANEL_BORDER, legend_rect, 1, border_radius=4)

    # Title
    title = small_font.render("HEATMAP", True, COL_PANEL_DIM)
    screen.blit(title, (x + HEATMAP_LEGEND_PADDING, y + 2))

    # Gradient bar
    bar_x = x + HEATMAP_LEGEND_PADDING
    bar_y = y + HEATMAP_LEGEND_HEIGHT - 14
    bar_w = HEATMAP_LEGEND_WIDTH - 2 * HEATMAP_LEGEND_PADDING
    bar_h = 10

    # Draw gradient using the 5 stops
    segments = 60
    seg_w = max(1, bar_w // segments)
    for i in range(segments):
        t = i / (segments - 1) if segments > 1 else 0
        # Find color at this position
        color = (0, 0, 0, 0)
        for j in range(len(HEATMAP_STOPS) - 1):
            p1, c1 = HEATMAP_STOPS[j]
            p2, c2 = HEATMAP_STOPS[j + 1]
            if p1 <= t <= p2:
                seg_t = (t - p1) / (p2 - p1) if p2 > p1 else 0
                color = _lerp_color(c1, c2, seg_t)
                break
        if color[3] == 0 and t > HEATMAP_STOPS[-1][0]:
            color = HEATMAP_STOPS[-1][1]

        rx = bar_x + i * seg_w
        pygame.draw.rect(screen, color[:3], (rx, bar_y, seg_w + 1, bar_h))

    # Border around gradient
    pygame.draw.rect(screen, COL_PANEL_BORDER, (bar_x, bar_y, bar_w, bar_h), 1)

    # Labels
    low_label = small_font.render("LOW", True, COL_PANEL_DIM)
    high_label = small_font.render("HIGH", True, COL_PANEL_DIM)
    screen.blit(low_label, (bar_x, bar_y - 16))
    screen.blit(high_label, (bar_x + bar_w - high_label.get_width(), bar_y - 16))


# ----------------------------------------------------------------------
# Mini-map heatmap (for panel)
# ----------------------------------------------------------------------

def draw_heatmap_minimap(
    screen: "pygame.Surface",
    game: Game,
    x: int,
    y: int,
    w: int,
    h: int,
    tile: int = TILE,
) -> None:
    """
    Draw a small heatmap mini-map in the panel.

    Args:
        screen: Target surface
        game: Game instance
        x, y: Top-left position
        w, h: Width and height in pixels
        tile: Current tile size (for coordinate scaling)
    """
    if pygame is None:
        return

    grid = game.grid
    tracker = game.tracker

    prob_map = tracker.probability_map()
    if not prob_map:
        return

    # Background
    bg_rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(screen, (10, 12, 18), bg_rect, border_radius=3)
    pygame.draw.rect(screen, (50, 55, 70), bg_rect, 1, border_radius=3)

    # Scale factor from grid coords to mini-map coords
    scale_x = w / grid.width
    scale_y = h / grid.height

    # Apply blur
    blurred = _box_blur_3x3(grid.width, grid.height, prob_map)
    max_prob = max(blurred.values()) if blurred else 1.0
    if max_prob <= 0:
        return

    # Draw each cell as a small rect
    for pos, prob in blurred.items():
        if prob <= 0.0:
            continue

        norm_prob = min(1.0, prob / max_prob)
        color = _prob_to_color(norm_prob)

        gx, gy = pos
        rx = x + int(gx * scale_x)
        ry = y + int(gy * scale_y)
        rw = max(1, int(scale_x))
        rh = max(1, int(scale_y))

        # Only draw if visible
        if rx < x + w and ry < y + h:
            pygame.draw.rect(screen, color[:3], (rx, ry, rw, rh))


# ----------------------------------------------------------------------
# Fallback for when module is imported but pygame not available
# ----------------------------------------------------------------------

if pygame is None:
    def draw_heatmap(screen, game, tile=TILE, origin=(0, 0)):
        pass

    def draw_heatmap_legend(screen, x, y, font, small_font):
        pass

    def draw_heatmap_minimap(screen, game, x, y, w, h, tile=TILE):
        pass