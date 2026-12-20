"""gui_panel.py - Side panel plugin with layout engine.

Draws the right-side panel with:
- Large TURN counter
- HEATMAP section with mini-map and horizontal gradient legend
- ZONE display
- MARKOV prediction bars (top 3 transitions)
- ENEMY STATUS rows with sprite icons
- OBJECTIVES (Key, Exit)
- CONTROLS
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple, Optional, List

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from game.grid import Grid, Position
from game.engine import Game
from game.enemy import EnemyState
from gui.constants import (
    TILE, PANEL_W, PANEL_PADDING, PANEL_SECTION_GAP,
    PANEL_HEADER_SIZE, PANEL_BODY_SIZE, PANEL_SMALL_SIZE,
    ENEMY_ROW_HEIGHT, ENEMY_ICON_SIZE,
    MARKOV_BAR_HEIGHT, MARKOV_BAR_GAP, MARKOV_MAX_BARS,
    OBJECTIVE_ICON_SIZE, OBJECTIVE_GAP,
    COL_PANEL_BG, COL_PANEL_TEXT, COL_PANEL_ACCENT, COL_PANEL_DIM,
    COL_PANEL_BORDER, COL_CAUGHT, COL_ESCAPED,
    COL_STATE_PATROL, COL_STATE_CHASE, COL_STATE_FLANK,
    HEATMAP_LEGEND_WIDTH, HEATMAP_LEGEND_HEIGHT, HEATMAP_LEGEND_PADDING,
    DEMO_SQUARE_SIZE, DEMO_SQUARE_GAP,
)
from gui.heatmap import draw_heatmap_minimap, draw_heatmap_legend


# ----------------------------------------------------------------------
# Layout engine
# ----------------------------------------------------------------------

@dataclass
class Section:
    """A panel section with its computed rectangle."""
    name: str
    rect: "pygame.Rect"
    content_height: int


def _measure_text_height(text: str, font: "pygame.font.Font", max_width: int) -> int:
    """Measure height of text, wrapping if needed."""
    if not text:
        return 0
    words = text.split(' ')
    lines = []
    current_line = []
    current_width = 0
    for word in words:
        word_surf = font.render(word + ' ', True, (0, 0, 0))
        word_w = word_surf.get_width()
        if current_width + word_w > max_width and current_line:
            lines.append(current_line)
            current_line = [word]
            current_width = word_w
        else:
            current_line.append(word)
            current_width += word_w
    if current_line:
        lines.append(current_line)
    return len(lines) * font.get_linesize()


def _measure_section_turn(game: Game, content_w: int, fonts: Dict) -> int:
    """Measure TURN section height."""
    h = 0
    # Large TURN number
    h += fonts['header'].get_linesize()
    h += 4
    # Round indicator
    h += fonts['small'].get_linesize()
    h += PANEL_SECTION_GAP
    # Heatmap hint
    h += fonts['small'].get_linesize()
    h += PANEL_SECTION_GAP
    return h


def _measure_section_heatmap(game: Game, content_w: int, fonts: Dict, show_heatmap: bool) -> int:
    """Measure HEATMAP section height."""
    if not show_heatmap:
        return fonts['small'].get_linesize() + PANEL_SECTION_GAP
    h = fonts['small'].get_linesize() + 6  # header + gap
    h += 80  # minimap height
    h += 6
    h += HEATMAP_LEGEND_HEIGHT + HEATMAP_LEGEND_PADDING * 2  # legend with padding
    h += PANEL_SECTION_GAP
    return h


def _measure_section_zone(game: Game, content_w: int, fonts: Dict, player_pos) -> int:
    """Measure ZONE section height."""
    h = fonts['small'].get_linesize() + 6  # header + gap
    if player_pos:
        zone_name = game.grid.zone_of(player_pos)
        if zone_name.startswith("route_"):
            zone_display = f"Route {zone_name.split('_')[1]}"
        else:
            zone_display = zone_name.replace("_", " ").title()
        h += fonts['body'].get_linesize()
    else:
        h += fonts['body'].get_linesize()
    h += PANEL_SECTION_GAP
    return h


def _measure_section_markov(game: Game, content_w: int, fonts: Dict, player_pos) -> int:
    """Measure MARKOV section height."""
    h = fonts['small'].get_linesize() + 6  # header + gap
    if player_pos and game.zone_model.last_zone is not None:
        current_zone = game.grid.zone_of(player_pos)
        trans_matrix = game.zone_model.get_transition_matrix()
        if current_zone in trans_matrix:
            probs = trans_matrix[current_zone]
            sorted_probs = sorted(probs.items(), key=lambda kv: -kv[1])[:MARKOV_MAX_BARS]
            visible = sum(1 for _, p in sorted_probs if p > 0.01)
            h += visible * (MARKOV_BAR_HEIGHT + MARKOV_BAR_GAP)
        else:
            h += fonts['tiny'].get_linesize()
    else:
        h += fonts['tiny'].get_linesize()
    h += PANEL_SECTION_GAP // 2
    return h


def _measure_section_enemies(game: Game, content_w: int, fonts: Dict) -> int:
    """Measure ENEMY STATUS section height."""
    h = fonts['small'].get_linesize() + 6  # header + gap
    row_h = ENEMY_ROW_HEIGHT if len(game.enemies) <= 5 else 30
    h += len(game.enemies) * row_h + max(0, len(game.enemies) - 1) * 2
    h += PANEL_SECTION_GAP // 2
    return h


def _measure_section_objectives(game: Game, content_w: int, fonts: Dict) -> int:
    """Measure OBJECTIVES section height."""
    h = fonts['small'].get_linesize() + 6  # header + gap
    h += 2 * (OBJECTIVE_ICON_SIZE + OBJECTIVE_GAP)
    h += PANEL_SECTION_GAP
    return h


def _measure_section_controls(content_w: int, fonts: Dict) -> int:
    """Measure CONTROLS section height (two-column)."""
    controls = [
        ("WASD/Arrows", "Move"),
        ("SPACE", "Wait"),
        ("R", "Restart"),
        ("H", "Heatmap"),
        ("E", "Paths"),
        ("P", "Replay"),
        ("G", "Results"),
        ("ESC/Q", "Quit"),
    ]
    col_h = ((len(controls) + 1) // 2) * 16 + 8
    return col_h


def _measure_section_last_result(game: Game, content_w: int, fonts: Dict, last_result) -> int:
    """Measure LAST ROUND section height."""
    if not last_result:
        return 0
    h = fonts['small'].get_linesize() + 6  # header + gap
    h += fonts['body'].get_linesize() + 4
    h += fonts['small'].get_linesize()
    h += PANEL_SECTION_GAP
    return h


def _measure_section_demo_results(
    content_w: int,
    fonts: Dict,
    demo_results: Optional[List[str]],
    demo_total_rounds: Optional[int] = None,
) -> int:
    """Measure DEMO RESULTS strip height (coloured squares + 'N/M escaped')."""
    if demo_results is None:
        return 0
    step = DEMO_SQUARE_SIZE + DEMO_SQUARE_GAP
    per_row = max(1, (content_w + DEMO_SQUARE_GAP) // step)
    total_slots = max(len(demo_results), demo_total_rounds or 0)
    rows = max(1, (total_slots + per_row - 1) // per_row) if total_slots > 0 else 1
    rows = min(rows, 3)  # Cap height so controls never get crowded
    h = fonts['small'].get_linesize() + 4  # header + gap
    h += rows * DEMO_SQUARE_SIZE + max(0, rows - 1) * DEMO_SQUARE_GAP + 6
    h += fonts['small'].get_linesize()
    h += PANEL_SECTION_GAP // 2
    return h


def _measure_section_controls_collapsed(content_w: int, fonts: Dict) -> int:
    """Measure collapsed CONTROLS section height (single line)."""
    tiny_font = fonts['tiny']
    return tiny_font.get_linesize() + 8  # Single line with padding


def layout_panel(game: Game, panel_rect: "pygame.Rect", show_heatmap: bool,
                 player_pos, last_result,
                 demo_results: Optional[List[str]] = None,
                 demo_total_rounds: Optional[int] = None) -> List[Section]:
    """
    Compute panel section layout top-to-bottom with running y.
    Reserves space for bottom-anchored CONTROLS section.
    If content doesn't fit, shrinks minimap first, then collapses CONTROLS.
    Returns list of Section(name, rect) with measured content heights.
    """
    if pygame is None:
        return []

    content_x = panel_rect.x + PANEL_PADDING
    content_w = PANEL_W - 2 * PANEL_PADDING
    panel_h = panel_rect.height

    # Fonts
    fonts = {
        'header': pygame.font.Font(None, PANEL_HEADER_SIZE),
        'body': pygame.font.Font(None, PANEL_BODY_SIZE),
        'small': pygame.font.Font(None, PANEL_SMALL_SIZE),
        'tiny': pygame.font.Font(None, 11),
    }

    # Measure CONTROLS (full and collapsed)
    controls_h_full = _measure_section_controls(content_w, fonts)
    controls_h_collapsed = _measure_section_controls_collapsed(content_w, fonts)

    # Measure all top sections (excluding CONTROLS)
    top_section_funcs = [
        ('TURN', lambda: _measure_section_turn(game, content_w, fonts)),
    ]
    if demo_results is not None:
        top_section_funcs.append(
            ('DEMO RESULTS', lambda: _measure_section_demo_results(content_w, fonts, demo_results, demo_total_rounds))
        )
    top_section_funcs.extend([
        ('HEATMAP', lambda: _measure_section_heatmap(game, content_w, fonts, show_heatmap)),
        ('ZONE', lambda: _measure_section_zone(game, content_w, fonts, player_pos)),
        ('MARKOV', lambda: _measure_section_markov(game, content_w, fonts, player_pos)),
        ('ENEMY STATUS', lambda: _measure_section_enemies(game, content_w, fonts)),
        ('OBJECTIVES', lambda: _measure_section_objectives(game, content_w, fonts)),
    ])
    if demo_results is None:
        top_section_funcs.append(
            ('LAST ROUND', lambda: _measure_section_last_result(game, content_w, fonts, last_result))
        )

    # Try with full controls first
    controls_h = controls_h_full
    max_top_height = panel_h - controls_h - 2 * PANEL_PADDING - PANEL_SECTION_GAP

    def measure_top_sections(minimap_h_override=None):
        """Measure top sections, optionally overriding minimap height."""
        total = 0
        heights = []
        for name, measure_func in top_section_funcs:
            if name == 'HEATMAP' and minimap_h_override is not None and show_heatmap:
                # Custom measure with reduced minimap
                h = fonts['small'].get_linesize() + 6  # header + gap
                h += minimap_h_override
                h += 6
                h += HEATMAP_LEGEND_HEIGHT + HEATMAP_LEGEND_PADDING * 2
                h += PANEL_SECTION_GAP
            else:
                h = measure_func()
            if h > 0:
                heights.append((name, h))
                total += h + PANEL_SECTION_GAP
        return total - PANEL_SECTION_GAP if heights else 0, heights  # Subtract last gap

    # First try: full controls, full minimap
    top_height, top_heights = measure_top_sections()

    if top_height <= max_top_height:
        # Fits with full controls and full minimap
        controls_h = controls_h_full
    else:
        # Try shrinking minimap (min 40px)
        for minimap_h in [60, 50, 40]:
            max_top_height = panel_h - controls_h_full - 2 * PANEL_PADDING - PANEL_SECTION_GAP
            top_height, top_heights = measure_top_sections(minimap_h_override=minimap_h)
            if top_height <= max_top_height:
                controls_h = controls_h_full
                break
        else:
            # Still doesn't fit - collapse controls
            controls_h = controls_h_collapsed
            max_top_height = panel_h - controls_h - 2 * PANEL_PADDING - PANEL_SECTION_GAP
            top_height, top_heights = measure_top_sections(minimap_h_override=40)
            if top_height > max_top_height:
                # Even with collapsed controls and minimal minimap, still doesn't fit
                # Just use what we have (will be clipped by panel bounds)
                pass

    # Now layout with determined controls_h and minimap height
    # Find the minimap height used
    used_minimap_h = 80
    if controls_h == controls_h_collapsed:
        used_minimap_h = 40
    elif top_height > panel_h - controls_h_full - 2 * PANEL_PADDING - PANEL_SECTION_GAP:
        # We shrunk minimap
        for mh in [60, 50, 40]:
            th, _ = measure_top_sections(minimap_h_override=mh)
            if th <= panel_h - controls_h_full - 2 * PANEL_PADDING - PANEL_SECTION_GAP:
                used_minimap_h = mh
                break

    # Controls section - anchored at bottom
    controls_y = panel_rect.bottom - controls_h - PANEL_PADDING
    controls_rect = pygame.Rect(content_x, controls_y, content_w, controls_h)

    # Layout top sections (in demo mode, stop before colliding with controls)
    sections = []
    y = PANEL_PADDING
    max_y = controls_y - 6 if demo_results is not None else panel_rect.bottom

    for name, h in top_heights:
        if demo_results is not None and y + h > max_y and name not in ('TURN', 'DEMO RESULTS'):
            continue
        rect = pygame.Rect(content_x, y, content_w, h)
        sections.append(Section(name, rect, h))
        y += h + PANEL_SECTION_GAP

    sections.append(Section('CONTROLS', controls_rect, controls_h))

    # Store minimap height for drawing
    for s in sections:
        if s.name == 'HEATMAP':
            s.used_minimap_h = used_minimap_h
            break

    return sections


# ----------------------------------------------------------------------
# Color helpers
# ----------------------------------------------------------------------

def _state_color(state: EnemyState) -> Tuple[int, int, int]:
    """Get color for enemy state."""
    if state == EnemyState.PATROL:
        return COL_STATE_PATROL
    elif state == EnemyState.CHASE:
        return COL_STATE_CHASE
    elif state == EnemyState.FLANK:
        return COL_STATE_FLANK
    return COL_PANEL_DIM


def _state_label(state: EnemyState) -> str:
    """Get short label for enemy state."""
    return state.value.upper()[:3]  # PAT, CHA, FLA


# ----------------------------------------------------------------------
# Enemy icon drawing
# ----------------------------------------------------------------------

def _draw_enemy_icon(
    screen: "pygame.Surface",
    x: int,
    y: int,
    size: int,
    state: EnemyState,
    sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None,
    tile_size: int = TILE,
) -> None:
    """Draw enemy state icon (sprite or fallback circle)."""
    if pygame is None:
        return

    color = _state_color(state)

    sprite_name = f"enemy_{state.value}"
    sprite = None
    if sprites:
        sprite = sprites.get(sprite_name)

    if sprite and sprite.get_width() > 0:
        if sprite.get_width() != size or sprite.get_height() != size:
            sprite = pygame.transform.scale(sprite, (size, size))
        screen.blit(sprite, (x, y))
    else:
        center = (x + size // 2, y + size // 2)
        radius = size // 2 - 1
        pygame.draw.circle(screen, color, center, radius)
        pygame.draw.circle(screen, (20, 20, 30), center, radius, 2)

        font = pygame.font.Font(None, max(10, size // 2))
        letter = _state_label(state)[0]
        text = font.render(letter, True, (255, 255, 255))
        text_rect = text.get_rect(center=center)
        screen.blit(text, text_rect)


# ----------------------------------------------------------------------
# Section drawing functions
# ----------------------------------------------------------------------

def _draw_section_turn(screen: "pygame.Surface", game: Game, section: Section, fonts: Dict) -> None:
    """Draw TURN section."""
    panel_x = section.rect.left - PANEL_PADDING
    turn_text = f"TURN {game.turn_count}"
    turn_surf = fonts['header'].render(turn_text, True, COL_PANEL_ACCENT)
    turn_rect = turn_surf.get_rect(midtop=(panel_x + PANEL_W // 2, section.rect.y))
    screen.blit(turn_surf, turn_rect)

    round_text = f"Round {game.round_number + 1}"
    round_surf = fonts['small'].render(round_text, True, COL_PANEL_DIM)
    round_rect = round_surf.get_rect(midtop=(panel_x + PANEL_W // 2, turn_rect.bottom + 4))
    screen.blit(round_surf, round_rect)

    hint = fonts['small'].render("Press H for heatmap", True, COL_PANEL_DIM)
    hint_rect = hint.get_rect(midtop=(panel_x + PANEL_W // 2, round_rect.bottom + PANEL_SECTION_GAP))
    screen.blit(hint, hint_rect)


def _draw_section_heatmap(screen: "pygame.Surface", game: Game, section: Section,
                          fonts: Dict, show_heatmap: bool, tile: int) -> None:
    """Draw HEATMAP section."""
    x = section.rect.x
    y = section.rect.y

    # Get dynamic minimap height from layout
    mm_h = getattr(section, 'used_minimap_h', 80)

    if show_heatmap:
        hm_header = fonts['small'].render("HEATMAP", True, COL_PANEL_DIM)
        screen.blit(hm_header, (x, y))
        y += hm_header.get_height() + 6

        mm_w = section.rect.width
        draw_heatmap_minimap(screen, game, x, y, mm_w, mm_h, tile)
        y += mm_h + 6

        # Legend bar below minimap with LOW/HIGH labels
        legend_x = x
        legend_y = y
        legend_w = HEATMAP_LEGEND_WIDTH
        legend_h = HEATMAP_LEGEND_HEIGHT
        # Center legend horizontally if wider than panel
        if legend_w > section.rect.width:
            legend_w = section.rect.width
            legend_x = x + (section.rect.width - legend_w) // 2

        # Draw gradient bar
        draw_heatmap_legend(screen, legend_x, legend_y, fonts['body'], fonts['small'])

        # LOW/HIGH labels under bar ends
        low_surf = fonts['small'].render("LOW", True, COL_PANEL_DIM)
        high_surf = fonts['small'].render("HIGH", True, COL_PANEL_DIM)
        screen.blit(low_surf, (legend_x, legend_y + legend_h + 4))
        screen.blit(high_surf, (legend_x + legend_w - high_surf.get_width(), legend_y + legend_h + 4))
    else:
        hint = fonts['small'].render("Press H for heatmap", True, COL_PANEL_DIM)
        hint_rect = hint.get_rect(midtop=(section.rect.centerx, section.rect.y))
        screen.blit(hint, hint_rect)


def _draw_section_zone(screen: "pygame.Surface", game: Game, section: Section,
                       fonts: Dict, player_pos) -> None:
    """Draw ZONE section."""
    x = section.rect.x
    y = section.rect.y

    zone_header = fonts['small'].render("ZONE", True, COL_PANEL_DIM)
    screen.blit(zone_header, (x, y))
    y += zone_header.get_height() + 6

    if player_pos:
        zone_name = game.grid.zone_of(player_pos)
        if zone_name.startswith("route_"):
            zone_display = f"Route {zone_name.split('_')[1]}"
        else:
            zone_display = zone_name.replace("_", " ").title()
    else:
        zone_display = "—"

    zone_surf = fonts['body'].render(zone_display, True, COL_PANEL_TEXT)
    screen.blit(zone_surf, (x, y))


def _draw_section_markov(screen: "pygame.Surface", game: Game, section: Section,
                         fonts: Dict, player_pos) -> None:
    """Draw MARKOV section with fixed label column, bar, and percentage column."""
    x = section.rect.x
    y = section.rect.y

    markov_header = fonts['small'].render("MARKOV", True, COL_PANEL_DIM)
    screen.blit(markov_header, (x, y))
    y += markov_header.get_height() + 6

    if player_pos and game.zone_model.last_zone is not None:
        current_zone = game.grid.zone_of(player_pos)
        trans_matrix = game.zone_model.get_transition_matrix()

        if current_zone in trans_matrix:
            probs = trans_matrix[current_zone]
            sorted_probs = sorted(probs.items(), key=lambda kv: -kv[1])[:MARKOV_MAX_BARS]

            label_col_w = 56  # Fixed width for "Route 0" label
            pct_col_w = 40    # Fixed width for percentage
            bar_x = x + label_col_w + 8
            bar_w = section.rect.width - label_col_w - pct_col_w - 16

            for zone, prob in sorted_probs:
                if prob <= 0.01:
                    continue

                if zone.startswith("route_"):
                    zone_disp = f"Route {zone.split('_')[1]}"
                else:
                    zone_disp = zone.replace("_", " ").title()

                bar_y = y

                # Label column (left)
                label = fonts['tiny'].render(zone_disp, True, COL_PANEL_TEXT)
                screen.blit(label, (x, bar_y + 1))

                # Bar background
                pygame.draw.rect(screen, (25, 28, 38), (bar_x, bar_y, bar_w, MARKOV_BAR_HEIGHT), border_radius=2)

                # Bar fill
                fill_w = int(bar_w * prob)
                if fill_w > 0:
                    r = int(80 + 175 * prob)
                    g = int(180 * prob)
                    b = int(255 * (1 - prob * 0.5))
                    pygame.draw.rect(screen, (r, g, b), (bar_x, bar_y, fill_w, MARKOV_BAR_HEIGHT), border_radius=2)

                # Percentage column (right)
                pct_x = bar_x + bar_w + 8
                prob_label = fonts['tiny'].render(f"{prob:.0%}", True, COL_PANEL_DIM)
                prob_rect = prob_label.get_rect(topright=(pct_x + pct_col_w, bar_y + 1))
                screen.blit(prob_label, prob_rect)

                y += MARKOV_BAR_HEIGHT + MARKOV_BAR_GAP
        else:
            no_data = fonts['tiny'].render("No transition data", True, COL_PANEL_DIM)
            screen.blit(no_data, (x, y))
    else:
        no_data = fonts['tiny'].render("Insufficient data", True, COL_PANEL_DIM)
        screen.blit(no_data, (x, y))


def _draw_section_enemies(screen: "pygame.Surface", game: Game, section: Section,
                          fonts: Dict, sprites: Optional[Dict], tile: int) -> None:
    """Draw ENEMY STATUS section with fixed row height."""
    x = section.rect.x
    y = section.rect.y

    enemy_header = fonts['small'].render("ENEMY STATUS", True, COL_PANEL_DIM)
    screen.blit(enemy_header, (x, y))
    y += enemy_header.get_height() + 6

    row_h = ENEMY_ROW_HEIGHT if len(game.enemies) <= 5 else 30
    icon_size = 24
    badge_w = 44
    badge_h = 14
    tiny_font = fonts['tiny']

    for i, enemy in enumerate(game.enemies):
        # Row background
        row_rect = pygame.Rect(x, y, section.rect.width, row_h)
        if i % 2 == 0:
            pygame.draw.rect(screen, (20, 22, 30), row_rect, border_radius=3)
        else:
            pygame.draw.rect(screen, (18, 20, 26), row_rect, border_radius=3)

        # Enemy icon (left)
        icon_x = x + 4
        icon_y = y + (row_h - icon_size) // 2
        _draw_enemy_icon(screen, icon_x, icon_y, icon_size, enemy.state, sprites, tile)

        # Enemy name (two lines: name, then distance)
        label_x = icon_x + icon_size + 8
        enemy_type = type(enemy).__name__
        label = fonts['body'].render(enemy_type, True, COL_PANEL_TEXT)
        screen.blit(label, (label_x, y + 2))

        if hasattr(game, 'grid') and game.grid:
            player_pos = getattr(game, '_last_player_pos', game.grid.start)
            if player_pos:
                dist = abs(enemy.position[0] - player_pos[0]) + abs(enemy.position[1] - player_pos[1])
                dist_text = tiny_font.render(f"d={dist}", True, COL_PANEL_DIM)
                screen.blit(dist_text, (label_x, y + row_h - 16))

        # State badge (right, fixed width, vertically centered)
        state_color = _state_color(enemy.state)
        state_label = _state_label(enemy.state)
        badge_x = x + section.rect.width - badge_w - 4
        badge_y = y + (row_h - badge_h) // 2
        pygame.draw.rect(screen, state_color, (badge_x, badge_y, badge_w, badge_h), border_radius=3)
        state_text = tiny_font.render(state_label, True, (20, 20, 20))
        state_rect = state_text.get_rect(center=(badge_x + badge_w // 2, badge_y + badge_h // 2))
        screen.blit(state_text, state_rect)

        y += row_h + 2


def _draw_section_objectives(screen: "pygame.Surface", game: Game, section: Section,
                             fonts: Dict, player_pos) -> None:
    """Draw OBJECTIVES section with checkbox icons."""
    x = section.rect.x
    y = section.rect.y

    obj_header = fonts['small'].render("OBJECTIVES", True, COL_PANEL_DIM)
    screen.blit(obj_header, (x, y))
    y += obj_header.get_height() + 6

    # Key objective
    key_rect = pygame.Rect(x, y, OBJECTIVE_ICON_SIZE, OBJECTIVE_ICON_SIZE)
    pygame.draw.rect(screen, (30, 35, 45), key_rect, border_radius=3)
    pygame.draw.rect(screen, COL_PANEL_BORDER, key_rect, 1, border_radius=3)

    key_status = "☑" if game.got_key else "☐"
    key_color = COL_ESCAPED if game.got_key else COL_PANEL_DIM
    key_text = fonts['body'].render(f"  {key_status}  Key", True, key_color)
    screen.blit(key_text, (x + OBJECTIVE_ICON_SIZE + OBJECTIVE_GAP, y))

    y += OBJECTIVE_ICON_SIZE + OBJECTIVE_GAP

    # Exit objective
    exit_rect = pygame.Rect(x, y, OBJECTIVE_ICON_SIZE, OBJECTIVE_ICON_SIZE)
    pygame.draw.rect(screen, (30, 35, 45), exit_rect, border_radius=3)
    pygame.draw.rect(screen, COL_PANEL_BORDER, exit_rect, 1, border_radius=3)

    at_exit = (player_pos == game.grid.exit) if player_pos else False
    can_exit = game.got_key and at_exit
    exit_status = "☑" if can_exit else ("◐" if at_exit else "☐")
    exit_color = COL_ESCAPED if can_exit else (COL_PANEL_ACCENT if at_exit else COL_PANEL_DIM)
    exit_text = fonts['body'].render(f"  {exit_status}  Exit", True, exit_color)
    screen.blit(exit_text, (x + OBJECTIVE_ICON_SIZE + OBJECTIVE_GAP, y))


def _draw_section_controls(screen: "pygame.Surface", game: Game, section: Section,
                           fonts: Dict, demo_mode: bool = False) -> None:
    """Draw CONTROLS section - two columns anchored at bottom (or single line when collapsed)."""
    tiny_font = fonts['tiny']

    if demo_mode and section.rect.height < 36:
        line = "SPACE:Pause  [/]:Spd  B:Bot  H:Map  P:Replay  M:Mute  ESC:Menu"
        surf = tiny_font.render(line, True, COL_PANEL_ACCENT)
        screen.blit(surf, (section.rect.x, section.rect.y + 4))
        return

    if demo_mode:
        controls = [
            ("SPACE", "Pause"),
            ("[ / ]", "Speed"),
            ("B", "Bot Mode"),
            ("H", "Heatmap"),
            ("P", "Replay"),
            ("M", "Mute"),
            ("- / +", "Volume"),
            ("ESC", "Menu"),
        ]
    else:
        controls = [
            ("WASD/Arrows", "Move"),
            ("SPACE", "Wait"),
            ("R", "Restart"),
            ("H", "Heatmap"),
            ("E", "Paths"),
            ("P", "Replay"),
            ("G", "Results"),
            ("ESC/Q", "Quit"),
        ]

    col_w = section.rect.width // 2
    control_line_h = 16

    for i, (key, desc) in enumerate(controls):
        col = i % 2
        row = i // 2
        cx = section.rect.x + col * col_w
        cy = section.rect.y + row * control_line_h
        key_surf = tiny_font.render(key, True, COL_PANEL_ACCENT)
        desc_surf = tiny_font.render(desc, True, COL_PANEL_DIM)
        screen.blit(key_surf, (cx, cy))
        screen.blit(desc_surf, (cx + key_surf.get_width() + 6, cy))


def _draw_section_last_result(screen: "pygame.Surface", game: Game, section: Section,
                              fonts: Dict, last_result) -> None:
    """Draw LAST ROUND section."""
    if not last_result:
        return

    x = section.rect.x
    y = section.rect.y

    result_header = fonts['small'].render("LAST ROUND", True, COL_PANEL_DIM)
    screen.blit(result_header, (x, y))
    y += result_header.get_height() + 6

    if last_result == "caught":
        result_color = COL_CAUGHT
        result_text = "CAUGHT"
    else:
        result_color = COL_ESCAPED
        result_text = "ESCAPED"

    result_surf = fonts['body'].render(result_text, True, result_color)
    screen.blit(result_surf, (x, y))
    y += result_surf.get_height() + 4

    turns_text = fonts['small'].render(f"Turns: {game.turn_count}", True, COL_PANEL_DIM)
    screen.blit(turns_text, (x, y))


def _draw_section_demo_results(
    screen: "pygame.Surface",
    section: Section,
    fonts: Dict,
    demo_results: List[str],
    demo_total_rounds: Optional[int] = None,
) -> None:
    """Draw DEMO RESULTS strip: one coloured square per round + 'N/M escaped'."""
    x = section.rect.x
    y = section.rect.y
    w = section.rect.width

    header = fonts['small'].render("DEMO RESULTS", True, COL_PANEL_DIM)
    screen.blit(header, (x, y))
    y += header.get_height() + 4

    step = DEMO_SQUARE_SIZE + DEMO_SQUARE_GAP
    per_row = max(1, (w + DEMO_SQUARE_GAP) // step)
    max_squares = per_row * 3
    total_slots = max(len(demo_results), demo_total_rounds or 0)
    visible_slots = min(total_slots, max_squares)

    # If more completed results than fit in 3 rows, show the most recent window
    start_idx = max(0, len(demo_results) - max_squares)
    visible_results = demo_results[start_idx:]

    rows_drawn = 1
    for i in range(visible_slots):
        row = i // per_row
        col = i % per_row
        rows_drawn = max(rows_drawn, row + 1)
        sx = x + col * step
        sy = y + row * step
        sq_rect = pygame.Rect(sx, sy, DEMO_SQUARE_SIZE, DEMO_SQUARE_SIZE)
        if i < len(visible_results):
            color = COL_ESCAPED if visible_results[i] == "escaped" else COL_CAUGHT
            pygame.draw.rect(screen, color, sq_rect, border_radius=2)
        else:
            pygame.draw.rect(screen, COL_PANEL_BORDER, sq_rect, 1, border_radius=2)

    y += rows_drawn * DEMO_SQUARE_SIZE + max(0, rows_drawn - 1) * DEMO_SQUARE_GAP + 6

    escaped_count = sum(1 for r in demo_results if r == "escaped")
    completed_count = len(demo_results)
    summary_text = f"{escaped_count}/{completed_count} escaped"
    summary_surf = fonts['small'].render(summary_text, True, COL_PANEL_TEXT)
    screen.blit(summary_surf, (x, y))


# ----------------------------------------------------------------------
# Public draw function
# ----------------------------------------------------------------------

def draw_panel(
    screen: "pygame.Surface",
    game: Game,
    player_pos: Optional[Position] = None,
    show_heatmap: bool = False,
    sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None,
    tile: int = TILE,
    origin: Tuple[int, int] = (0, 0),
    last_result: Optional[str] = None,
    demo_results: Optional[List[str]] = None,
    demo_total_rounds: Optional[int] = None,
) -> None:
    """Draw the side panel using layout engine with clipping."""
    if pygame is None:
        return

    grid = game.grid
    panel_x = grid.width * tile
    panel_h = grid.height * tile
    panel_rect = pygame.Rect(panel_x, 0, PANEL_W, panel_h)

    # Panel background
    pygame.draw.rect(screen, COL_PANEL_BG, panel_rect)
    pygame.draw.line(screen, COL_PANEL_BORDER, (panel_x, 0), (panel_x, panel_h), 2)

    # Fonts
    fonts = {
        'header': pygame.font.Font(None, PANEL_HEADER_SIZE),
        'body': pygame.font.Font(None, PANEL_BODY_SIZE),
        'small': pygame.font.Font(None, PANEL_SMALL_SIZE),
        'tiny': pygame.font.Font(None, 11),
    }

    # Compute layout
    sections = layout_panel(
        game, panel_rect, show_heatmap, player_pos, last_result,
        demo_results=demo_results, demo_total_rounds=demo_total_rounds,
    )

    is_demo = demo_results is not None

    # Draw each section with clipping
    for section in sections:
        old_clip = screen.get_clip()
        screen.set_clip(section.rect)
        try:
            if section.name == 'TURN':
                _draw_section_turn(screen, game, section, fonts)
            elif section.name == 'HEATMAP':
                _draw_section_heatmap(screen, game, section, fonts, show_heatmap, tile)
            elif section.name == 'ZONE':
                _draw_section_zone(screen, game, section, fonts, player_pos)
            elif section.name == 'MARKOV':
                _draw_section_markov(screen, game, section, fonts, player_pos)
            elif section.name == 'ENEMY STATUS':
                _draw_section_enemies(screen, game, section, fonts, sprites, tile)
            elif section.name == 'OBJECTIVES':
                _draw_section_objectives(screen, game, section, fonts, player_pos)
            elif section.name == 'CONTROLS':
                _draw_section_controls(screen, game, section, fonts, demo_mode=is_demo)
            elif section.name == 'LAST ROUND':
                _draw_section_last_result(screen, game, section, fonts, last_result)
            elif section.name == 'DEMO RESULTS' and demo_results is not None:
                _draw_section_demo_results(screen, section, fonts, demo_results, demo_total_rounds)
        finally:
            screen.set_clip(old_clip)


# ----------------------------------------------------------------------
# Fallback for when pygame not available
# ----------------------------------------------------------------------

if pygame is None:
    def draw_panel(screen, game, player_pos=None, show_heatmap=False,
                   sprites=None, tile=TILE, origin=(0, 0), last_result=None,
                   demo_results=None, demo_total_rounds=None):
        pass

    def layout_panel(game, panel_rect, show_heatmap, player_pos, last_result,
                     demo_results=None, demo_total_rounds=None):
        return []