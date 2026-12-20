"""gui_enemy_overlay.py - Enemy overlay plugin.

Draws:
- Vision cones (translucent, colored by state, 90° FOV, DDA ray casting)
- Enemy markers with glow effects (chase=red pulse, flank=amber pulse)
- State letters (P/C/F)
- Path preview (dotted line for enemy.path_preview)
"""
from __future__ import annotations

from typing import Dict, List, Tuple, Optional
import math

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from game.grid import Grid, Position
from game.engine import Game
from game.enemy import Enemy, EnemyState
from gui.constants import (
    TILE,
    COL_VISION_PATROL, COL_VISION_CHASE, COL_VISION_FLANK,
    COL_STATE_PATROL, COL_STATE_CHASE, COL_STATE_FLANK,
    GLOW_PULSE_SPEED, GLOW_PULSE_AMPLITUDE,
)


# ----------------------------------------------------------------------
# Vision cone computation (DDA/Bresenham ray casting)
# ----------------------------------------------------------------------

def _get_vision_color(state: EnemyState) -> Tuple[int, int, int, int]:
    """Get vision cone color for enemy state."""
    if state == EnemyState.PATROL:
        return COL_VISION_PATROL
    elif state == EnemyState.CHASE:
        return COL_VISION_CHASE
    elif state == EnemyState.FLANK:
        return COL_VISION_FLANK
    return COL_VISION_PATROL


def _bresenham_line(x0: int, y0: int, x1: int, y1: int) -> List[Tuple[int, int]]:
    """Bresenham's line algorithm - returns all tiles on the line."""
    points = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy

    x, y = x0, y0
    while True:
        points.append((x, y))
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return points


def _cast_vision_cone(
    grid: Grid,
    origin: Position,
    facing: Position,  # Direction vector (dx, dy) - one of 4 cardinal
    radius: int,
    fov_degrees: float = 90.0,
) -> List[Position]:
    """
    Cast a vision cone using DDA/Bresenham rays.

    Args:
        grid: Grid for wall checks
        origin: Enemy position (x, y)
        facing: Direction vector (dx, dy) - must be cardinal
        radius: Vision radius in tiles
        fov_degrees: Field of view angle (default 90°)

    Returns:
        List of positions in the vision cone
    """
    ox, oy = origin
    fdx, fdy = facing

    # Determine the angular range
    # facing is one of: (1,0)=E, (-1,0)=W, (0,1)=S, (0,-1)=N
    # We'll cast rays from -fov/2 to +fov/2 relative to facing
    half_fov = math.radians(fov_degrees / 2)

    # Base angle of facing direction
    if facing == (1, 0):      # East
        base_angle = 0
    elif facing == (-1, 0):   # West
        base_angle = math.pi
    elif facing == (0, 1):    # South
        base_angle = math.pi / 2
    elif facing == (0, -1):   # North
        base_angle = -math.pi / 2
    else:
        return []  # Invalid facing

    # Cast rays at discrete angles
    num_rays = max(8, radius * 2)  # More rays for larger radius
    cone_tiles = set()

    for i in range(num_rays):
        # Angle from -half_fov to +half_fov
        t = i / max(1, num_rays - 1)
        angle = base_angle - half_fov + t * (2 * half_fov)

        # Ray direction
        rdx = math.cos(angle)
        rdy = math.sin(angle)

        # DDA ray casting
        x, y = ox, oy
        for step in range(radius):
            x += rdx
            y += rdy
            tx, ty = int(round(x)), int(round(y))

            if not grid.in_bounds((tx, ty)):
                break

            cone_tiles.add((tx, ty))

            if grid.is_wall((tx, ty)):
                break

    return list(cone_tiles)


def _get_enemy_facing(enemy: Enemy, grid: Grid, player_pos: Position) -> Position:
    """Determine which cardinal direction the enemy is facing."""
    # If chasing, face toward player
    if enemy.state == EnemyState.CHASE and enemy.target:
        dx = enemy.target[0] - enemy.position[0]
        dy = enemy.target[1] - enemy.position[1]
    # If flanking, face toward flank target
    elif enemy.state == EnemyState.FLANK and getattr(enemy, 'flank_target', None):
        dx = enemy.flank_target[0] - enemy.position[0]
        dy = enemy.flank_target[1] - enemy.position[1]
    # If patrolling, face toward next waypoint/path step
    elif enemy.path and len(enemy.path) > 1:
        dx = enemy.path[1][0] - enemy.position[0]
        dy = enemy.path[1][1] - enemy.position[1]
    elif hasattr(enemy, 'path_preview') and enemy.path_preview and len(enemy.path_preview) > 1:
        dx = enemy.path_preview[1][0] - enemy.position[0]
        dy = enemy.path_preview[1][1] - enemy.position[1]
    else:
        # Default: face player if visible, else East
        if enemy._can_see_player(grid, player_pos):
            dx = player_pos[0] - enemy.position[0]
            dy = player_pos[1] - enemy.position[1]
        else:
            return (1, 0)  # Default East

    # Snap to cardinal direction
    if abs(dx) > abs(dy):
        return (1 if dx > 0 else -1, 0)
    else:
        return (0, 1 if dy > 0 else -1)


# ----------------------------------------------------------------------
# Glow/pulse effects
# ----------------------------------------------------------------------

def _pulse_alpha(base_alpha: int, time: float, speed: float = GLOW_PULSE_SPEED,
                 amplitude: float = GLOW_PULSE_AMPLITUDE) -> int:
    """Compute pulsing alpha value."""
    pulse = (math.sin(time * speed) + 1) / 2  # 0 to 1
    return int(base_alpha * (1 - amplitude + amplitude * pulse))


# ----------------------------------------------------------------------
# Public draw function
# ----------------------------------------------------------------------

def draw_enemy_overlay(
    screen: "pygame.Surface",
    game: Game,
    tile: int = TILE,
    origin: Tuple[int, int] = (0, 0),
    show_vision: bool = True,
    show_paths: bool = True,
    time: float = 0.0,
) -> None:
    """
    Draw enemy overlays: vision cones, paths, markers, glows.

    Args:
        screen: Target surface
        game: Game instance
        tile: Current tile size
        origin: Map origin offset
        show_vision: Whether to draw vision cones
        show_paths: Whether to draw path previews
        time: Current time in seconds (for pulse animation)
    """
    if pygame is None:
        return

    grid = game.grid
    ox, oy = origin
    player_pos = getattr(game, '_last_player_pos', None) or grid.start

    # Create a surface for vision cones (drawn under enemies)
    if show_vision:
        vision_surf = pygame.Surface((grid.width * tile, grid.height * tile), pygame.SRCALPHA)

        for enemy in game.enemies:
            if enemy.state == EnemyState.PATROL:
                # Patrol: only show vision when player is actually seen
                if not enemy._can_see_player(grid, player_pos):
                    continue

            facing = _get_enemy_facing(enemy, grid, player_pos)
            cone_tiles = _cast_vision_cone(grid, enemy.position, facing, enemy.sight_radius)

            color = _get_vision_color(enemy.state)
            for cx, cy in cone_tiles:
                rect = pygame.Rect(cx * tile, cy * tile, tile, tile)
                vision_surf.fill(color, rect)

        screen.blit(vision_surf, (ox, oy))

    # Draw path previews (dotted lines)
    if show_paths:
        for enemy in game.enemies:
            path = getattr(enemy, 'path_preview', None) or getattr(enemy, 'path', None)
            if path and len(path) > 1:
                color = _get_vision_color(enemy.state)[:3]  # RGB only
                points = [(ox + px * tile + tile // 2, oy + py * tile + tile // 2) for px, py in path]

                # Draw dotted line
                for i in range(len(points) - 1):
                    if i % 4 < 2:  # Draw 2, skip 2
                        pygame.draw.line(screen, color, points[i], points[i + 1], 2)

    # Draw enemy markers with glows and state letters
    font = pygame.font.Font(None, max(12, tile - 4))

    for enemy in game.enemies:
        ex, ey = enemy.position
        center_x = ox + ex * tile + tile // 2
        center_y = oy + ey * tile + tile // 2

        # State color
        if enemy.state == EnemyState.PATROL:
            state_color = COL_STATE_PATROL
            state_letter = 'P'
            glow_base = 80
        elif enemy.state == EnemyState.CHASE:
            state_color = COL_STATE_CHASE
            state_letter = 'C'
            glow_base = 120
        elif enemy.state == EnemyState.FLANK:
            state_color = COL_STATE_FLANK
            state_letter = 'F'
            glow_base = 100
        else:
            state_color = (170, 170, 170)
            state_letter = '?'
            glow_base = 60

        # Pulsing glow behind enemy
        glow_alpha = _pulse_alpha(glow_base, time)
        glow_radius = tile // 2 + 4
        glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*state_color, glow_alpha),
                          (glow_radius, glow_radius), glow_radius)
        screen.blit(glow_surf, (center_x - glow_radius, center_y - glow_radius))

        # Enemy body circle
        body_radius = tile // 2 - 2
        pygame.draw.circle(screen, state_color, (center_x, center_y), body_radius)
        pygame.draw.circle(screen, (20, 20, 30), (center_x, center_y), body_radius, 2)

        # State letter
        text = font.render(state_letter, True, (255, 255, 255))
        text_rect = text.get_rect(center=(center_x, center_y))
        screen.blit(text, text_rect)

        # Flank target marker (for flankers)
        if enemy.state == EnemyState.FLANK and getattr(enemy, 'flank_target', None):
            fx, fy = enemy.flank_target
            ft_x = ox + fx * tile + tile // 2
            ft_y = oy + fy * tile + tile // 2
            # Draw diamond marker
            diamond_pts = [
                (ft_x, ft_y - 8),
                (ft_x + 8, ft_y),
                (ft_x, ft_y + 8),
                (ft_x - 8, ft_y),
            ]
            pygame.draw.polygon(screen, state_color, diamond_pts, 2)


def draw_enemy_overlay_data(enemies: List[Enemy], tile: int = TILE,
                            origin: Tuple[int, int] = (0, 0)) -> List[Dict]:
    """
    Extract enemy overlay data for external use (e.g., replay).

    Returns list of dicts with: id, pos, state, letter, colour, path, explored.
    """
    from game.enemy_overlay import enemy_overlay_data
    return enemy_overlay_data(enemies)


# ----------------------------------------------------------------------
# Fallback for when pygame not available
# ----------------------------------------------------------------------

if pygame is None:
    def draw_enemy_overlay(screen, game, tile=TILE, origin=(0, 0),
                          show_vision=True, show_paths=True, time=0.0):
        pass

    def draw_enemy_overlay_data(enemies, tile=TILE, origin=(0, 0)):
        return []