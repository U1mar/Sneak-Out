"""Tactical stealth UI theme helpers inspired by the SNEAKOUT design.

Provides:
- Font caching (clean geometric sans + monospace fallbacks)
- Procedural SFX synthesis (subtle footsteps, key chime, alert, extraction, UI click)
- Reusable vector UI components (top nav bar, bottom info cards, modals,
  visible key icon, glowing exit portal, isometric preview, 2D mini-map radar)
"""
from __future__ import annotations

import io
import math
import struct
import wave
from typing import Dict, List, Optional, Tuple

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore

from game.engine import Game
from game.grid import Position
from gui.constants import (
    COL_VOID,
    COL_SURFACE,
    COL_SURFACE_ALT,
    COL_BORDER,
    COL_BORDER_BRIGHT,
    COL_ACCENT_LIME,
    COL_ACCENT_MINT,
    COL_ACCENT_RED,
    COL_ACCENT_AMBER,
    COL_TEXT_PRIMARY,
    COL_TEXT_SECONDARY,
    COL_TEXT_DIM,
    COL_ENEMY_PATROL,
    COL_ENEMY_CHASE,
    COL_ENEMY_FLANK,
    COL_FLOOR,
    COL_WALL,
    SECTOR_INFO,
)

# ============================================================
# FONT CACHE
# ============================================================

_font_cache: Dict[Tuple[int, bool, bool], "pygame.font.Font"] = {}


def get_font(size: int, bold: bool = False, mono: bool = False) -> "pygame.font.Font":
    """Return a cached font matching the tactical UI aesthetic."""
    key = (int(size), bool(bold), bool(mono))
    if key in _font_cache:
        return _font_cache[key]

    font = None
    if pygame is not None and pygame.font.get_init():
        candidates = (
            ["consolas", "dejavusansmono", "lucidaconsole", "couriernew"]
            if mono
            else ["segoeui", "bahnschrift", "arial", "dejavusans"]
        )
        try:
            for name in candidates:
                matched = pygame.font.match_font(name, bold=bold)
                if matched:
                    font = pygame.font.Font(matched, int(size))
                    break
        except Exception:
            font = None
        if font is None:
            font = pygame.font.Font(None, int(size))

    _font_cache[key] = font
    return font


def clear_font_cache() -> None:
    _font_cache.clear()


# ============================================================
# SECTOR METADATA
# ============================================================

def get_sector_meta(level_number: int) -> Tuple[str, str, str]:
    """Return (sector_code, map_title, subtitle) for a level number (1-indexed)."""
    if level_number in SECTOR_INFO:
        return SECTOR_INFO[level_number]
    idx = ((max(1, level_number) - 1) % len(SECTOR_INFO)) + 1
    code, title, sub = SECTOR_INFO[idx]
    return (f"SECTOR {level_number:02d}", title, sub)


# ============================================================
# PROCEDURAL SOUND EFFECTS (SFX)
# ============================================================

class SoundFX:
    """Lightweight procedural SFX engine using in-memory WAV buffers.

    Degrades silently when pygame.mixer is unavailable (e.g. headless mode).
    """

    def __init__(self, enabled: bool = True, volume: float = 0.35) -> None:
        self.enabled = enabled
        self.volume = max(0.0, min(1.0, volume))
        self._sounds: Dict[str, Optional["pygame.mixer.Sound"]] = {}
        self._ready = False
        self._init()

    def _init(self) -> None:
        if pygame is None:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._sounds["step"] = self._make_tone(freq=190, duration=0.045, wave_type="triangle", decay=10.0, vol=0.22)
            self._sounds["click"] = self._make_tone(freq=660, duration=0.035, wave_type="sine", decay=14.0, vol=0.25)
            self._sounds["key"] = self._make_sequence([(587, 0.07), (880, 0.12), (1175, 0.18)], vol=0.45)
            self._sounds["caught"] = self._make_sequence([(260, 0.12), (195, 0.16), (130, 0.28)], wave_type="saw", vol=0.42)
            self._sounds["escaped"] = self._make_sequence([(523, 0.09), (659, 0.09), (784, 0.12), (1047, 0.26)], vol=0.45)
            self._ready = True
        except Exception:
            self._ready = False

    def _pcm_to_sound(self, samples: List[int], sample_rate: int = 22050) -> Optional["pygame.mixer.Sound"]:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        buf.seek(0)
        return pygame.mixer.Sound(file=buf)

    def _make_tone(
        self,
        freq: float,
        duration: float,
        wave_type: str = "sine",
        decay: float = 6.0,
        vol: float = 0.35,
        sample_rate: int = 22050,
    ) -> Optional["pygame.mixer.Sound"]:
        n = int(sample_rate * duration)
        samples: List[int] = []
        for i in range(n):
            t = i / sample_rate
            phase = 2.0 * math.pi * freq * t
            if wave_type == "triangle":
                val = 2.0 / math.pi * math.asin(math.sin(phase))
            elif wave_type == "saw":
                val = 2.0 * ((freq * t) % 1.0) - 1.0
            else:
                val = math.sin(phase)
            env = math.exp(-decay * (i / max(1, n)))
            amp = max(-1.0, min(1.0, val * env * vol))
            samples.append(int(amp * 32767))
        return self._pcm_to_sound(samples, sample_rate)

    def _make_sequence(
        self,
        notes: List[Tuple[float, float]],
        wave_type: str = "sine",
        vol: float = 0.4,
        sample_rate: int = 22050,
    ) -> Optional["pygame.mixer.Sound"]:
        samples: List[int] = []
        for freq, dur in notes:
            n = int(sample_rate * dur)
            for i in range(n):
                t = i / sample_rate
                if wave_type == "saw":
                    val = 2.0 * ((freq * t) % 1.0) - 1.0
                else:
                    val = math.sin(2.0 * math.pi * freq * t)
                env = math.exp(-4.5 * (i / max(1, n)))
                amp = max(-1.0, min(1.0, val * env * vol))
                samples.append(int(amp * 32767))
        return self._pcm_to_sound(samples, sample_rate)

    def play(self, name: str) -> None:
        if not self.enabled or not self._ready:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            try:
                snd.set_volume(self.volume)
                snd.play()
            except Exception:
                pass

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled


# ============================================================
# BACKGROUND & CHROME
# ============================================================

def draw_tactical_grid_bg(screen: "pygame.Surface") -> None:
    """Fill screen with dark charcoal background and subtle tactical grid."""
    screen.fill(COL_VOID)
    w, h = screen.get_size()
    step = 48
    grid_col = (18, 22, 27)
    for x in range(0, w, step):
        pygame.draw.line(screen, grid_col, (x, 0), (x, h), 1)
    for y in range(0, h, step):
        pygame.draw.line(screen, grid_col, (0, y), (w, y), 1)


def draw_triangle_logo(screen: "pygame.Surface", x: int, y: int, size: int = 28) -> None:
    """Draw the electric-lime triangle stealth badge + SNEAKOUT brand wordmark."""
    badge = pygame.Rect(x, y, size, size)
    pygame.draw.rect(screen, COL_ACCENT_LIME, badge, border_radius=4)
    cx = badge.centerx
    cy = badge.centery
    tri = [
        (cx, cy - size // 4 - 1),
        (cx + size // 4 + 1, cy + size // 4),
        (cx - size // 4 - 1, cy + size // 4),
    ]
    pygame.draw.polygon(screen, COL_VOID, tri)

    brand_font = get_font(15, bold=True)
    sub_font = get_font(10, mono=True)
    screen.blit(brand_font.render("SNEAKOUT", True, COL_TEXT_PRIMARY), (x + size + 10, y - 1))
    screen.blit(sub_font.render("ADAPTIVE ENEMIES", True, COL_TEXT_DIM), (x + size + 10, y + 16))


def draw_top_nav_bar(
    screen: "pygame.Surface",
    active_tab: str = "OPERATIONS",
    music_on: bool = True,
    music_text: str = "MUSIC ON",
    height: int = 50,
) -> Dict[str, "pygame.Rect"]:
    """Draw the top navigation bar and return clickable rects by action key."""
    w, _ = screen.get_size()
    bar_rect = pygame.Rect(0, 0, w, height)
    pygame.draw.rect(screen, COL_SURFACE, bar_rect)
    pygame.draw.line(screen, COL_BORDER, (0, height - 1), (w, height - 1), 1)

    draw_triangle_logo(screen, 22, (height - 28) // 2, 28)

    rects: Dict[str, pygame.Rect] = {}
    nav_font = get_font(12, bold=True, mono=True)
    tabs = [("OPERATIONS", "operations"), ("FIELD GUIDE", "field_guide"), ("SETTINGS", "settings")]
    spacing = 28
    total_w = sum(nav_font.size(label)[0] for label, _ in tabs) + spacing * (len(tabs) - 1)
    cx = w // 2 - total_w // 2

    for label, key in tabs:
        is_active = (label == active_tab)
        col = COL_TEXT_PRIMARY if is_active else COL_TEXT_SECONDARY
        surf = nav_font.render(label, True, col)
        r = surf.get_rect(topleft=(cx, (height - surf.get_height()) // 2))
        screen.blit(surf, r)
        if is_active:
            pygame.draw.line(screen, COL_ACCENT_LIME, (r.left, height - 2), (r.right, height - 2), 2)
        hit = r.inflate(14, 18)
        rects[key] = hit
        cx += surf.get_width() + spacing

    # Right cluster: music toggle pill + SYSTEM ONLINE indicator
    status_font = get_font(11, mono=True)
    online_surf = status_font.render("SYSTEM ONLINE", True, COL_TEXT_SECONDARY)
    online_x = w - 24 - online_surf.get_width()
    online_y = (height - online_surf.get_height()) // 2
    screen.blit(online_surf, (online_x, online_y))
    pygame.draw.circle(screen, COL_ACCENT_MINT, (online_x - 10, height // 2), 3)

    m_col = COL_ACCENT_MINT if music_on else COL_TEXT_DIM
    m_surf = status_font.render(music_text, True, m_col)
    m_rect = pygame.Rect(online_x - 28 - m_surf.get_width() - 20, (height - 24) // 2, m_surf.get_width() + 20, 24)
    pygame.draw.rect(screen, COL_SURFACE_ALT, m_rect, border_radius=3)
    pygame.draw.rect(screen, COL_BORDER if not music_on else (38, 88, 66), m_rect, 1, border_radius=3)
    screen.blit(m_surf, m_surf.get_rect(center=m_rect.center))
    rects["music"] = m_rect

    return rects


def draw_bottom_info_cards(
    screen: "pygame.Surface",
    level_num: int,
    archetype: str,
    size_str: str,
    height: int = 72,
    controls_hint: str = "WASD / Arrows / Click to move",
    threat_hint: str = "Guards learn your routes",
) -> None:
    """Draw the 3 bottom tactical summary cards matching the reference video."""
    w, h = screen.get_size()
    top = h - height
    pygame.draw.rect(screen, COL_SURFACE, (0, top, w, height))
    pygame.draw.line(screen, COL_BORDER, (0, top), (w, top), 1)

    sector_code, map_title, _ = get_sector_meta(level_num)
    cards = [
        ("01", "CURRENT OPERATION", f"{sector_code} · {map_title}", f"{archetype.replace('_', ' ').title()} ({size_str})"),
        ("02", "THREAT PROFILE", "Adaptive patrols", threat_hint),
        ("03", "FIELD CONTROLS", "Keyboard & mouse", controls_hint),
    ]

    pad_x = 24
    col_w = (w - pad_x * 2) // 3
    idx_font = get_font(10, mono=True)
    eyebrow_font = get_font(10, mono=True)
    title_font = get_font(14, bold=True)
    sub_font = get_font(10, mono=True)

    for i, (num, eyebrow, title, sub) in enumerate(cards):
        x = pad_x + i * col_w
        if i > 0:
            pygame.draw.line(screen, COL_BORDER, (x - 14, top + 12), (x - 14, h - 12), 1)
        screen.blit(eyebrow_font.render(eyebrow, True, COL_TEXT_DIM), (x, top + 12))
        screen.blit(idx_font.render(num, True, COL_TEXT_DIM), (x + col_w - 40, top + 12))
        screen.blit(title_font.render(title, True, COL_TEXT_PRIMARY), (x, top + 28))
        screen.blit(sub_font.render(sub, True, COL_TEXT_SECONDARY), (x, top + 48))


# ============================================================
# VECTOR GAME ICONS (VISIBLE KEY, EXIT PORTAL)
# ============================================================

def draw_key_icon(
    screen: "pygame.Surface",
    cx: int,
    cy: int,
    size: int = 20,
    color: Tuple[int, int, int] = COL_ACCENT_LIME,
    pulse_t: float = 0.0,
) -> None:
    """Draw a high-visibility glowing vault key icon centered at (cx, cy)."""
    bob = int(math.sin(pulse_t * 3.5) * max(1, size * 0.1))
    cy = cy + bob

    # Soft glow ring behind key
    glow_r = max(8, int(size * 0.85))
    glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
    pulse = 0.6 + 0.4 * ((math.sin(pulse_t * 4.0) + 1) / 2)
    pygame.draw.circle(glow, (*color, int(85 * pulse)), (glow_r, glow_r), glow_r)
    screen.blit(glow, (cx - glow_r, cy - glow_r))

    # Key bow (ring on left)
    bow_r = max(3, int(size * 0.24))
    bow_cx = cx - int(size * 0.22)
    pygame.draw.circle(screen, color, (bow_cx, cy), bow_r, max(2, size // 10))

    # Key shaft (horizontal bar extending right)
    shaft_x1 = bow_cx + bow_r - 1
    shaft_x2 = cx + int(size * 0.42)
    thick = max(2, size // 9)
    pygame.draw.line(screen, color, (shaft_x1, cy), (shaft_x2, cy), thick)

    # Key teeth
    t1_x = cx + int(size * 0.20)
    t2_x = cx + int(size * 0.36)
    pygame.draw.line(screen, color, (t1_x, cy), (t1_x, cy + int(size * 0.22)), thick)
    pygame.draw.line(screen, color, (t2_x, cy), (t2_x, cy + int(size * 0.16)), thick)


def draw_exit_door_icon(
    screen: "pygame.Surface",
    rect: "pygame.Rect",
    unlocked: bool = False,
    pulse_t: float = 0.0,
) -> None:
    """Draw a glowing extraction portal frame on the exit tile."""
    col = COL_ACCENT_MINT if unlocked else (48, 128, 92)
    inner = rect.inflate(-max(2, rect.w // 6), -max(2, rect.h // 6))
    if unlocked:
        pulse = 0.55 + 0.45 * ((math.sin(pulse_t * 3.8) + 1) / 2)
        glow_surf = pygame.Surface((rect.w + 8, rect.h + 8), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, (*COL_ACCENT_MINT, int(75 * pulse)), glow_surf.get_rect(), border_radius=4)
        screen.blit(glow_surf, (rect.x - 4, rect.y - 4))
    pygame.draw.rect(screen, (14, 34, 28) if unlocked else (16, 26, 24), inner, border_radius=2)
    pygame.draw.rect(screen, col, inner, 2, border_radius=2)
    # Center vertical door slit
    pygame.draw.line(screen, col, (inner.centerx, inner.top + 3), (inner.centerx, inner.bottom - 3), 1)


# ============================================================
# ISOMETRIC START-MENU PREVIEW DIORAMA
# ============================================================

def draw_isometric_preview(
    screen: "pygame.Surface",
    rect: "pygame.Rect",
    t: float,
    sector_label: str = "SECTOR 01 / BLACKOUT FACILITY",
) -> None:
    """Draw an animated isometric tactical stealth facility diorama."""
    # Container card
    pygame.draw.rect(screen, (11, 14, 18), rect, border_radius=4)
    pygame.draw.rect(screen, COL_BORDER, rect, 1, border_radius=4)

    old_clip = screen.get_clip()
    screen.set_clip(rect.inflate(-2, -2))

    # Mini 9x9 tactical layout: 1 = server block wall, 0 = floor
    layout = [
        [1, 1, 1, 0, 0, 1, 0, 0, 0],
        [0, 0, 0, 0, 1, 1, 0, 1, 0],
        [0, 1, 0, 0, 0, 0, 0, 1, 0],
        [0, 1, 1, 0, 1, 0, 0, 0, 0],
        [0, 0, 0, 0, 1, 1, 0, 1, 0],
        [1, 0, 1, 0, 0, 0, 0, 1, 0],
        [0, 0, 1, 1, 0, 1, 0, 0, 0],
        [0, 1, 0, 0, 0, 1, 1, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0],
    ]
    rows = len(layout)
    cols = len(layout[0])
    tw = max(24, min(rect.w // 10, rect.h // 6))
    th = tw // 2
    bh = int(tw * 0.72)

    origin_x = rect.centerx
    origin_y = rect.centery - (rows * th) // 2 + bh // 2 + 8

    def iso(gx: float, gy: float, z: float = 0.0) -> Tuple[int, int]:
        sx = int(origin_x + (gx - gy) * (tw / 2))
        sy = int(origin_y + (gx + gy) * (th / 2) - z)
        return sx, sy

    # Floor tiles + guard danger zone
    guard_pos = (4, 2)
    danger_tiles = {(3, 2), (4, 2), (5, 2), (4, 1), (4, 3), (5, 1), (3, 1)}
    pulse = 0.55 + 0.45 * ((math.sin(t * 2.8) + 1) / 2)

    for gy in range(rows):
        for gx in range(cols):
            pts = [iso(gx, gy), iso(gx + 1, gy), iso(gx + 1, gy + 1), iso(gx, gy + 1)]
            base = (22, 27, 34) if (gx + gy) % 2 == 0 else (18, 22, 28)
            pygame.draw.polygon(screen, base, pts)
            if (gx, gy) in danger_tiles:
                ov = pygame.Surface(rect.size, pygame.SRCALPHA)
                local_pts = [(px - rect.x, py - rect.y) for px, py in pts]
                pygame.draw.polygon(ov, (*COL_ACCENT_RED, int(48 * pulse)), local_pts)
                screen.blit(ov, rect.topleft)
            pygame.draw.polygon(screen, (30, 37, 46), pts, 1)

    # Exit tile glowing mint
    ex, ey = 7, 8
    epts = [iso(ex, ey), iso(ex + 1, ey), iso(ex + 1, ey + 1), iso(ex, ey + 1)]
    pygame.draw.polygon(screen, (20, 68, 52), epts)
    pygame.draw.polygon(screen, COL_ACCENT_MINT, epts, 2)

    # Depth-sorted walls and entities
    player_pos = (2, 7)
    key_pos = (1, 1)
    for gy in range(rows):
        for gx in range(cols):
            if layout[gy][gx] == 1:
                top = [iso(gx, gy, bh), iso(gx + 1, gy, bh), iso(gx + 1, gy + 1, bh), iso(gx, gy + 1, bh)]
                left = [iso(gx, gy + 1, bh), iso(gx + 1, gy + 1, bh), iso(gx + 1, gy + 1, 0), iso(gx, gy + 1, 0)]
                right = [iso(gx + 1, gy, bh), iso(gx + 1, gy + 1, bh), iso(gx + 1, gy + 1, 0), iso(gx + 1, gy, 0)]
                pygame.draw.polygon(screen, (26, 32, 40), left)
                pygame.draw.polygon(screen, (18, 23, 29), right)
                pygame.draw.polygon(screen, (42, 50, 61), top)
                pygame.draw.polygon(screen, (58, 69, 82), top, 1)
                # Subtle server vent line
                v1 = iso(gx + 0.15, gy + 1, bh * 0.45)
                v2 = iso(gx + 0.85, gy + 1, bh * 0.45)
                pygame.draw.line(screen, (46, 56, 68), v1, v2, 1)
            if (gx, gy) == key_pos:
                kx, ky = iso(gx + 0.5, gy + 0.5, 10)
                draw_key_icon(screen, kx, ky, size=18, color=COL_ACCENT_LIME, pulse_t=t)
            if (gx, gy) == guard_pos:
                gx_px, gy_px = iso(gx + 0.5, gy + 0.5, 0)
                pygame.draw.ellipse(screen, COL_ACCENT_RED, (gx_px - 10, gy_px - 5, 20, 10), 2)
                pygame.draw.circle(screen, COL_ACCENT_RED, (gx_px, gy_px - 18), 5)
                pygame.draw.line(screen, COL_ACCENT_RED, (gx_px, gy_px - 12), (gx_px, gy_px - 2), 4)
            if (gx, gy) == player_pos:
                px_px, py_px = iso(gx + 0.5, gy + 0.5, 0)
                pygame.draw.ellipse(screen, COL_ACCENT_LIME, (px_px - 11, py_px - 5, 22, 10), 2)
                pygame.draw.circle(screen, COL_ACCENT_LIME, (px_px, py_px - 18), 5)
                pygame.draw.line(screen, COL_ACCENT_LIME, (px_px, py_px - 12), (px_px, py_px - 2), 4)

    # Corner label
    tag_font = get_font(10, mono=True)
    tag_surf = tag_font.render(sector_label, True, COL_TEXT_DIM)
    screen.blit(tag_surf, (rect.right - tag_surf.get_width() - 14, rect.bottom - 22))

    # Top-right live cam badge inside preview
    cam_surf = tag_font.render("CAM / LIVE", True, COL_TEXT_SECONDARY)
    cam_rect = pygame.Rect(rect.right - cam_surf.get_width() - 32, rect.top + 12, cam_surf.get_width() + 20, 20)
    pygame.draw.rect(screen, COL_SURFACE, cam_rect, border_radius=3)
    pygame.draw.rect(screen, COL_BORDER, cam_rect, 1, border_radius=3)
    pygame.draw.circle(screen, COL_ACCENT_LIME, (cam_rect.left + 8, cam_rect.centery), 2)
    screen.blit(cam_surf, (cam_rect.left + 14, cam_rect.top + 4))

    screen.set_clip(old_clip)


# ============================================================
# 2D MINI-MAP RADAR CARD
# ============================================================

def draw_minimap(
    screen: "pygame.Surface",
    rect: "pygame.Rect",
    game: Game,
    player_pos: Position,
    show_heatmap: bool = False,
) -> None:
    """Draw a compact top-down 2D tactical radar mini-map."""
    pygame.draw.rect(screen, (11, 14, 18), rect, border_radius=4)
    pygame.draw.rect(screen, COL_BORDER_BRIGHT, rect, 1, border_radius=4)

    header_font = get_font(10, mono=True)
    screen.blit(header_font.render("MAP", True, COL_TEXT_SECONDARY), (rect.left + 8, rect.top + 6))
    turn_surf = header_font.render(f"T {game.turn_count:02d}", True, COL_ACCENT_LIME)
    screen.blit(turn_surf, (rect.right - turn_surf.get_width() - 8, rect.top + 6))

    grid = game.grid
    inner = pygame.Rect(rect.left + 8, rect.top + 22, rect.w - 16, rect.h - 30)
    cw = max(1, inner.w / max(1, grid.width))
    ch = max(1, inner.h / max(1, grid.height))
    cell = max(2, min(cw, ch))
    ox = inner.left + (inner.w - grid.width * cell) / 2
    oy = inner.top + (inner.h - grid.height * cell) / 2

    # Optional heatmap tint
    prob_map = {}
    max_prob = 1.0
    if show_heatmap and hasattr(game, "tracker"):
        try:
            prob_map = game.tracker.probability_map() or {}
            max_prob = max(prob_map.values()) if prob_map else 1.0
        except Exception:
            prob_map = {}

    for y in range(grid.height):
        for x in range(grid.width):
            pos = (x, y)
            r = pygame.Rect(int(ox + x * cell), int(oy + y * cell), max(1, int(cell) + 1), max(1, int(cell) + 1))
            if pos in grid.walls:
                pygame.draw.rect(screen, (42, 49, 58), r)
            else:
                col = (18, 22, 27)
                if prob_map and pos in prob_map and max_prob > 0:
                    p = min(1.0, prob_map[pos] / max_prob)
                    if p > 0.12:
                        col = (int(40 + 180 * p), int(25 + 60 * p), int(45 + 15 * p))
                pygame.draw.rect(screen, col, r)

    # Key (vault)
    if not game.got_key:
        vx, vy = grid.vault
        pygame.draw.circle(screen, COL_ACCENT_LIME, (int(ox + (vx + 0.5) * cell), int(oy + (vy + 0.5) * cell)), max(2, int(cell * 0.7)))
    # Exit
    ex, ey = grid.exit
    pygame.draw.rect(
        screen,
        COL_ACCENT_MINT,
        (int(ox + ex * cell), int(oy + ey * cell), max(3, int(cell)), max(3, int(cell))),
    )
    # Enemies
    for enemy in game.enemies:
        nx, ny = enemy.position
        ec = COL_ENEMY_CHASE if enemy.state.value == "chase" else (COL_ENEMY_FLANK if enemy.state.value == "flank" else COL_ACCENT_RED)
        pygame.draw.circle(screen, ec, (int(ox + (nx + 0.5) * cell), int(oy + (ny + 0.5) * cell)), max(2, int(cell * 0.65)))
    # Player
    px, py = player_pos
    pygame.draw.circle(screen, COL_ACCENT_LIME, (int(ox + (px + 0.5) * cell), int(oy + (py + 0.5) * cell)), max(3, int(cell * 0.85)))


# ============================================================
# MODALS (FIELD GUIDE, SETTINGS, ROUND END)
# ============================================================

def draw_modal_frame(
    screen: "pygame.Surface",
    eyebrow: str,
    title: str,
    width: int = 500,
    height: int = 380,
) -> Tuple["pygame.Rect", "pygame.Rect"]:
    """Draw dimmed backdrop + crisp tactical modal card. Returns (modal_rect, close_btn_rect)."""
    w, h = screen.get_size()
    dim = pygame.Surface((w, h), pygame.SRCALPHA)
    dim.fill((6, 8, 10, 200))
    screen.blit(dim, (0, 0))

    mrect = pygame.Rect((w - width) // 2, (h - height) // 2, width, height)
    pygame.draw.rect(screen, COL_SURFACE, mrect, border_radius=5)
    pygame.draw.rect(screen, COL_BORDER_BRIGHT, mrect, 1, border_radius=5)

    eyebrow_font = get_font(11, mono=True)
    title_font = get_font(30, bold=True)
    screen.blit(eyebrow_font.render(eyebrow, True, COL_TEXT_DIM), (mrect.left + 26, mrect.top + 22))
    screen.blit(title_font.render(title, True, COL_TEXT_PRIMARY), (mrect.left + 26, mrect.top + 40))

    close_rect = pygame.Rect(mrect.right - 46, mrect.top + 20, 26, 26)
    pygame.draw.rect(screen, COL_SURFACE_ALT, close_rect, border_radius=3)
    pygame.draw.rect(screen, COL_BORDER, close_rect, 1, border_radius=3)
    x_font = get_font(14, bold=True, mono=True)
    x_surf = x_font.render("X", True, COL_TEXT_SECONDARY)
    screen.blit(x_surf, x_surf.get_rect(center=close_rect.center))

    pygame.draw.line(screen, COL_BORDER, (mrect.left + 26, mrect.top + 82), (mrect.right - 26, mrect.top + 82), 1)
    return mrect, close_rect


def draw_field_guide_modal(screen: "pygame.Surface", eyebrow: str) -> Dict[str, "pygame.Rect"]:
    """Draw the Field Guide modal matching the video."""
    mrect, close_rect = draw_modal_frame(screen, eyebrow, "FIELD GUIDE", width=520, height=390)
    body_font = get_font(13)
    mono_font = get_font(12, bold=True, mono=True)
    dim_font = get_font(12)

    y = mrect.top + 100
    intro_lines = [
        "Retrieve the glowing vault key, then reach the green extraction door.",
        "Every move teaches the adaptive guards where you prefer to travel.",
    ]
    for line in intro_lines:
        screen.blit(body_font.render(line, True, COL_TEXT_SECONDARY), (mrect.left + 26, y))
        y += 20

    y += 14
    rows = [
        ("W A S D / ARROWS", "Move one tile"),
        ("SPACE", "Wait one turn"),
        ("V", "Toggle guard vision zones"),
        ("H", "Toggle learned route heatmap"),
        ("E", "Toggle enemy path preview"),
        ("M  /  -  +", "Mute / adjust background music"),
        ("R  /  P  /  G", "Restart round / Replay / Results"),
        ("ESC / Q", "Return to menu / Quit"),
    ]
    for key_lbl, desc in rows:
        screen.blit(mono_font.render(key_lbl, True, COL_ACCENT_LIME), (mrect.left + 26, y))
        screen.blit(dim_font.render(desc, True, COL_TEXT_PRIMARY), (mrect.left + 205, y))
        y += 26

    return {"close": close_rect}


def draw_settings_modal(
    screen: "pygame.Surface",
    eyebrow: str,
    sfx_on: bool,
    music_on: bool,
    music_volume: float,
    show_vision: bool,
    show_heatmap: bool,
    show_enemy_paths: bool,
) -> Dict[str, "pygame.Rect"]:
    """Draw the Settings modal with clickable toggles and volume buttons."""
    mrect, close_rect = draw_modal_frame(screen, eyebrow, "SETTINGS", width=480, height=380)
    rects: Dict[str, pygame.Rect] = {"close": close_rect}

    label_font = get_font(14, bold=True)
    state_font = get_font(12, bold=True, mono=True)

    rows = [
        ("Sound effects", "toggle_sfx", sfx_on),
        ("Background music", "toggle_music", music_on),
        ("Guard vision zones", "toggle_vision", show_vision),
        ("Learned route heatmap", "toggle_heatmap", show_heatmap),
        ("Enemy path previews", "toggle_paths", show_enemy_paths),
    ]

    y = mrect.top + 102
    for label, key, is_on in rows:
        row_rect = pygame.Rect(mrect.left + 26, y, mrect.w - 52, 38)
        pygame.draw.rect(screen, COL_SURFACE_ALT, row_rect, border_radius=4)
        pygame.draw.rect(screen, COL_BORDER_BRIGHT if is_on else COL_BORDER, row_rect, 1, border_radius=4)
        screen.blit(label_font.render(label, True, COL_TEXT_PRIMARY), (row_rect.left + 14, row_rect.top + 10))
        val_text = "ON" if is_on else "OFF"
        val_col = COL_ACCENT_LIME if is_on else COL_TEXT_DIM
        val_surf = state_font.render(val_text, True, val_col)
        screen.blit(val_surf, (row_rect.right - val_surf.get_width() - 16, row_rect.top + 12))
        rects[key] = row_rect
        y += 44

    # Music volume adjuster row
    vol_rect = pygame.Rect(mrect.left + 26, y + 4, mrect.w - 52, 34)
    screen.blit(state_font.render(f"MUSIC VOLUME: {int(round(music_volume * 100))}%", True, COL_TEXT_SECONDARY), (vol_rect.left, vol_rect.top + 9))
    minus_r = pygame.Rect(vol_rect.right - 84, vol_rect.top + 3, 36, 26)
    plus_r = pygame.Rect(vol_rect.right - 40, vol_rect.top + 3, 36, 26)
    for r, sym in ((minus_r, "-"), (plus_r, "+")):
        pygame.draw.rect(screen, COL_SURFACE_ALT, r, border_radius=3)
        pygame.draw.rect(screen, COL_BORDER_BRIGHT, r, 1, border_radius=3)
        s = state_font.render(sym, True, COL_TEXT_PRIMARY)
        screen.blit(s, s.get_rect(center=r.center))
    rects["vol_down"] = minus_r
    rects["vol_up"] = plus_r

    return rects


def draw_round_end_modal(
    screen: "pygame.Surface",
    eyebrow: str,
    caught: bool,
    turns: int,
    round_num: int,
    got_key: bool,
) -> Dict[str, "pygame.Rect"]:
    """Draw the sleek SIGNAL LOST / EXTRACTION COMPLETE modal."""
    title = "SIGNAL LOST" if caught else "EXTRACTED"
    accent = COL_ACCENT_RED if caught else COL_ACCENT_MINT
    mrect, close_rect = draw_modal_frame(screen, eyebrow, title, width=480, height=250)

    body_font = get_font(13)
    btn_font = get_font(12, bold=True, mono=True)
    if caught:
        msg = f"Signal lost. Your route has been learned. Round {round_num} ended after {turns} turns."
    else:
        msg = f"Extraction complete in {turns} turns! Guards have adapted to your route."
    # Word wrap simple
    words = msg.split()
    lines, cur = [], ""
    for w_tok in words:
        test = (cur + " " + w_tok).strip()
        if body_font.size(test)[0] <= mrect.w - 52:
            cur = test
        else:
            lines.append(cur)
            cur = w_tok
    if cur:
        lines.append(cur)

    y = mrect.top + 102
    for line in lines:
        screen.blit(body_font.render(line, True, COL_TEXT_SECONDARY), (mrect.left + 26, y))
        y += 20

    # Primary button: NEXT ROUND ->
    next_rect = pygame.Rect(mrect.left + 26, mrect.bottom - 66, 190, 40)
    pygame.draw.rect(screen, accent if not caught else COL_ACCENT_LIME, next_rect, border_radius=4)
    n_surf = btn_font.render("NEXT ROUND  >", True, COL_VOID)
    screen.blit(n_surf, n_surf.get_rect(center=next_rect.center))

    # Secondary button: MAIN MENU
    menu_rect = pygame.Rect(next_rect.right + 14, mrect.bottom - 66, 150, 40)
    pygame.draw.rect(screen, COL_SURFACE_ALT, menu_rect, border_radius=4)
    pygame.draw.rect(screen, COL_BORDER_BRIGHT, menu_rect, 1, border_radius=4)
    m_surf = btn_font.render("MAIN MENU", True, COL_TEXT_PRIMARY)
    screen.blit(m_surf, m_surf.get_rect(center=menu_rect.center))

    return {"next_round": next_rect, "main_menu": menu_rect, "close": next_rect}
