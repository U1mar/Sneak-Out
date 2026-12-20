"""gui_tiles.py - Sprite loading and caching for Dungeon Crawl tileset.

Provides deterministic tile variant selection via hash-based indexing.
Scales sprites to the current tile size (default 32px, min 20px).
Falls back to procedural drawing if assets are missing.
"""
from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

try:
    import pygame
except ImportError:
    pygame = None  # type: ignore


# ----------------------------------------------------------------------
# Tile size computation (dynamic, not fixed)
# ----------------------------------------------------------------------

def compute_tile_size(display_w: int, display_h: int, level_w: int, level_h: int,
                      panel_w: int = 280, timeline_h: int = 40, min_tile: int = 20,
                      max_tile: int = 32) -> int:
    """Compute the tile size that fits the map + panel + timeline in the display."""
    # Space for map: display_w - panel_w, display_h - timeline_h
    map_w = display_w - panel_w
    map_h = display_h - timeline_h

    tile_by_w = map_w // level_w if level_w > 0 else max_tile
    tile_by_h = map_h // level_h if level_h > 0 else max_tile

    tile = min(tile_by_w, tile_by_h)
    return max(min_tile, min(max_tile, tile))


# ----------------------------------------------------------------------
# Asset paths mapping (relative to assets/dc/crawl-tiles Oct-5-2010/)
# ----------------------------------------------------------------------

# Base directory for the Dungeon Crawl tileset
DC_BASE = "dc-dngn"

# Map our logical sprite names to tile categories and file patterns
# Each entry: (subdirectory, [file patterns], is_animated)
SPRITE_MAP = {
    # Map tiles - using actual files found in the Dungeon Crawl tileset
    "wall": (f"{DC_BASE}/wall", [
        "brick_brown0.png", "brick_brown1.png", "brick_brown2.png",
        "brick_brown3.png", "brick_brown4.png", "brick_brown5.png",
        "brick_brown6.png", "brick_brown7.png",
        "brick_dark0.png", "brick_dark1.png", "brick_dark2.png",
        "brick_dark3.png", "brick_dark4.png", "brick_dark5.png",
        "brick_dark6.png",
        "stone_brick1.png", "stone_brick2.png", "stone_brick3.png",
        "stone_brick4.png", "stone_brick5.png", "stone_brick6.png",
        "stone_brick7.png", "stone_brick8.png", "stone_brick9.png",
        "stone_brick10.png", "stone_brick11.png", "stone_brick12.png",
        "stone_dark0.png", "stone_dark1.png", "stone_dark2.png", "stone_dark3.png",
        "stone_gray0.png", "stone_gray1.png", "stone_gray2.png", "stone_gray3.png",
    ], False),

    "floor": (f"{DC_BASE}/floor", [
        "dirt0.png", "dirt1.png", "dirt2.png",
        "marble_floor1.png", "marble_floor2.png", "marble_floor3.png",
        "marble_floor4.png", "marble_floor5.png", "marble_floor6.png",
        "sandstone_floor0.png", "sandstone_floor1.png", "sandstone_floor2.png",
        "sandstone_floor3.png", "sandstone_floor4.png", "sandstone_floor5.png",
        "sandstone_floor6.png", "sandstone_floor7.png", "sandstone_floor8.png", "sandstone_floor9.png",
        "floor_sand_stone0.png", "floor_sand_stone1.png", "floor_sand_stone2.png",
        "floor_sand_stone3.png", "floor_sand_stone4.png", "floor_sand_stone5.png",
        "floor_sand_stone6.png", "floor_sand_stone7.png",
        "crystal_floor0.png", "crystal_floor1.png", "crystal_floor2.png",
        "crystal_floor3.png", "crystal_floor4.png", "crystal_floor5.png",
        "cobble_blood1.png", "cobble_blood2.png", "cobble_blood3.png",
        "cobble_blood4.png", "cobble_blood5.png", "cobble_blood6.png",
        "cobble_blood7.png", "cobble_blood8.png", "cobble_blood9.png",
        "cobble_blood10.png", "cobble_blood11.png", "cobble_blood12.png",
    ], False),

    "door_closed": (DC_BASE, ["dngn_closed_door.png"], False),
    "door_open": (DC_BASE, ["dngn_open_door.png"], False),

    # Special tiles
    "start": (f"{DC_BASE}/gateways", ["dngn_enter.png", "dngn_entrance.png"], False),
    "vault": (DC_BASE, ["dngn_sparkling_fountain.png", "dngn_blue_fountain.png"], False),
    "exit": (f"{DC_BASE}/gateways", ["dngn_exit_abyss.png", "dngn_portal.png"], False),

    # Decor (for deterministic variation on floor tiles)
    "torch": (f"{DC_BASE}/wall/torches", [
        "torch0.png", "torch1.png", "torch2.png", "torch3.png", "torch4.png"
    ], True),  # Animated

    "banner": (f"{DC_BASE}/wall/banners", ["banner1.png"], False),
    "statue": (DC_BASE, ["dngn_granite_statue.png", "elephant_statue.png", "dngn_orcish_idol.png"], False),
    "column": (DC_BASE, ["crumbled_column.png"], False),
    "fountain": (DC_BASE, ["dngn_sparkling_fountain.png", "dngn_blue_fountain.png", "dngn_blood_fountain.png"], False),

    # Entities (using UNUSED/monsters for player/enemy sprites)
    "player": ("UNUSED/monsters", [
        "human.png", "frances_male.png", "enchantress_human.png",
        "donald.png", "norris_with_board.png", "michael.png",
    ], False),

    "enemy_patrol": ("UNUSED/monsters", [
        "skeleton_small.png", "zombie_small.png", "giant_lizard.png",
        "giant_leech.png", "turtle.png", "centaur_paladin.png",
    ], False),

    "enemy_chase": ("UNUSED/monsters", [
        "spriggan_berserker.png", "spriggan_defender_shieldless.png",
        "spriggan_rider.png", "kenku_winged.png",
    ], False),

    "enemy_flank": ("UNUSED/monsters", [
        "shadow_imp.png", "quasit.png", "manes.png",
        "grey_snake.png", "yellow_snake.png",
    ], False),
}

# Sprite names we need for the game (from gui_constants._SPRITE_NAMES)
REQUIRED_SPRITES = [
    "wall", "floor", "start", "vault", "exit",
    "player", "enemy_patrol", "enemy_chase", "enemy_flank",
]


# ----------------------------------------------------------------------
# Cache structures
# ----------------------------------------------------------------------

# Cache: {sprite_name: {tile_size: surface}}
_sprite_cache: Dict[str, Dict[int, Optional["pygame.Surface"]]] = {}

# Track which sprites were missing (for reporting)
_missing_sprites: List[str] = []


# ----------------------------------------------------------------------
# Core loading functions
# ----------------------------------------------------------------------

def _get_assets_root() -> str:
    """Get the absolute path to the assets/dc/crawl-tiles Oct-5-2010 directory."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root
    return os.path.join(base, "assets", "dc", "crawl-tiles Oct-5-2010")


def _find_sprite_file(category: str, patterns: List[str]) -> Optional[str]:
    """Find the first existing file matching patterns in the category directory."""
    assets_root = _get_assets_root()
    cat_dir = os.path.join(assets_root, category)

    if not os.path.isdir(cat_dir):
        return None

    for pattern in patterns:
        path = os.path.join(cat_dir, pattern)
        if os.path.exists(path):
            return path

    # Fallback: return first file in directory if patterns didn't match
    try:
        files = [f for f in os.listdir(cat_dir) if f.endswith(".png")]
        if files:
            return os.path.join(cat_dir, files[0])
    except OSError:
        pass

    return None


def _load_and_scale(path: str, tile_size: int) -> Optional["pygame.Surface"]:
    """Load a PNG and scale to tile_size x tile_size (nearest neighbor)."""
    if pygame is None:
        return None

    try:
        surface = pygame.image.load(path).convert_alpha()
        if surface.get_width() != tile_size or surface.get_height() != tile_size:
            surface = pygame.transform.scale(surface, (tile_size, tile_size))
        return surface
    except pygame.error:
        return None


def _deterministic_choice(options: List[str], seed: Tuple) -> str:
    """Choose an option deterministically based on a hash of the seed."""
    if not options:
        return ""
    # Use Python's hash (salted per process) combined with seed hash
    h = hash((seed, tuple(options)))
    return options[h % len(options)]


def get_sprite(name: str, tile_size: int, grid_pos: Tuple[int, int] = (0, 0),
               seed: int = 0, frame: int = 0) -> Optional["pygame.Surface"]:
    """
    Get a sprite for the given name, scaled to tile_size.

    Args:
        name: Logical sprite name (e.g., "wall", "floor", "player")
        tile_size: Target size in pixels (e.g., 32)
        grid_pos: (x, y) grid position for deterministic variation
        seed: Level seed for variation
        frame: Animation frame for animated sprites (torch)

    Returns:
        pygame.Surface or None if not available
    """
    # Check cache first
    if name in _sprite_cache and tile_size in _sprite_cache[name]:
        cached = _sprite_cache[name][tile_size]
        if cached is not None:
            # For animated sprites, we need frame-specific versions
            if name not in ("torch",) or not _is_animated(name):
                return cached

    # Initialize cache entry
    if name not in _sprite_cache:
        _sprite_cache[name] = {}

    # Find the sprite file
    if name not in SPRITE_MAP:
        _sprite_cache[name][tile_size] = None
        if name not in _missing_sprites:
            _missing_sprites.append(name)
        return None

    category, patterns, is_animated = SPRITE_MAP[name]

    # For animated sprites (torch), select frame
    if is_animated:
        frame_idx = frame % len(patterns)
        file_path = _find_sprite_file(category, [patterns[frame_idx]])
    else:
        # Deterministic variant selection based on grid position and seed
        variant_seed = (grid_pos[0], grid_pos[1], seed, name)
        chosen_pattern = _deterministic_choice(patterns, variant_seed)
        file_path = _find_sprite_file(category, [chosen_pattern])

    if file_path is None:
        _sprite_cache[name][tile_size] = None
        if name not in _missing_sprites:
            _missing_sprites.append(name)
        return None

    # Load and scale
    surface = _load_and_scale(file_path, tile_size)
    _sprite_cache[name][tile_size] = surface

    if surface is None and name not in _missing_sprites:
        _missing_sprites.append(name)

    return surface


def _is_animated(name: str) -> bool:
    """Check if a sprite name corresponds to an animated sprite."""
    if name in SPRITE_MAP:
        return SPRITE_MAP[name][2]
    return False


def init_sprite_cache(tile_size: int = 32) -> Dict[str, Optional["pygame.Surface"]]:
    """
    Initialize the sprite cache for a specific tile size.
    Returns a flat dict compatible with existing gui.py code.
    """
    cache = {}
    for name in REQUIRED_SPRITES:
        # Pre-load at (0,0) with seed 0 for cache warming
        sprite = get_sprite(name, tile_size, (0, 0), 0)
        cache[name] = sprite

    # Report missing sprites
    if _missing_sprites:
        print(f"[gui_tiles] Missing sprites (using fallback): {_missing_sprites}")

    return cache


# For backward compatibility with tests that call init_sprite_cache() without args
def init_sprite_cache_legacy() -> Dict[str, Optional["pygame.Surface"]]:
    """Legacy init_sprite_cache with no args - uses default tile size."""
    return init_sprite_cache(32)


def load_sprite(name: str, tile_size: int, cache: Dict[str, Optional["pygame.Surface"]],
                grid_pos: Tuple[int, int] = (0, 0), seed: int = 0) -> Optional["pygame.Surface"]:
    """
    Load a sprite using the cache dict from gui.py (backward compatible).

    This function maintains the same signature as gui.py's load_sprite
    but uses the new deterministic tile system.
    """
    # Check the passed cache first (backward compat)
    if name in cache and cache[name] is not None:
        cached = cache[name]
        if cached.get_width() == tile_size and cached.get_height() == tile_size:
            return cached

    # Load via new system
    sprite = get_sprite(name, tile_size, grid_pos, seed)

    # Update the passed cache for backward compatibility
    cache[name] = sprite
    return sprite


def get_missing_sprites() -> List[str]:
    """Return list of sprite names that couldn't be loaded."""
    return _missing_sprites.copy()


def clear_cache() -> None:
    """Clear all cached sprites (useful when tile size changes)."""
    global _sprite_cache, _missing_sprites
    _sprite_cache.clear()
    _missing_sprites.clear()


# ----------------------------------------------------------------------
# Procedural fallbacks (used when sprites are missing)
# ----------------------------------------------------------------------

def draw_fallback_wall(surface: "pygame.Surface", rect: "pygame.Rect", color: Tuple[int, int, int] = (35, 38, 45)) -> None:
    """Draw a procedural wall tile."""
    if pygame is None:
        return
    pygame.draw.rect(surface, color, rect)
    # Add subtle brick pattern
    for y in range(rect.top, rect.bottom, 4):
        offset = 8 if ((y // 4) % 2 == 0) else 0
        for x in range(rect.left + offset, rect.right, 16):
            pygame.draw.line(surface, (color[0]-10, color[1]-10, color[2]-10),
                           (x, y), (x + 8, y))


def draw_fallback_floor(surface: "pygame.Surface", rect: "pygame.Rect", color: Tuple[int, int, int] = (28, 32, 40)) -> None:
    """Draw a procedural floor tile."""
    if pygame is None:
        return
    pygame.draw.rect(surface, color, rect)
    # Subtle noise
    for i in range(3):
        x = rect.left + (i * 7 + 2) % rect.width
        y = rect.top + (i * 11 + 3) % rect.height
        pygame.draw.rect(surface, (color[0]+15, color[1]+15, color[2]+15), (x, y, 1, 1))


def draw_fallback_entity(surface: "pygame.Surface", rect: "pygame.Rect",
                         color: Tuple[int, int, int], letter: str = "") -> None:
    """Draw a procedural entity (player/enemy)."""
    if pygame is None:
        return
    pygame.draw.ellipse(surface, color, rect)
    if letter:
        font = pygame.font.Font(None, max(12, rect.height // 2))
        text = font.render(letter, True, (255, 255, 255))
        text_rect = text.get_rect(center=rect.center)
        surface.blit(text, text_rect)


def draw_fallback_special(surface: "pygame.Surface", rect: "pygame.Rect",
                          color: Tuple[int, int, int], symbol: str = "") -> None:
    """Draw a procedural special tile (start, vault, exit)."""
    if pygame is None:
        return
    pygame.draw.rect(surface, color, rect)
    pygame.draw.rect(surface, (min(255, color[0]+50), min(255, color[1]+50), min(255, color[2]+50)), rect, 2)
    if symbol:
        font = pygame.font.Font(None, max(14, rect.height // 2))
        text = font.render(symbol, True, (255, 255, 255))
        text_rect = text.get_rect(center=rect.center)
        surface.blit(text, text_rect)


# ----------------------------------------------------------------------
# High-level drawing helpers (used by gui.py's draw_map/draw_entities)
# ----------------------------------------------------------------------

def draw_tile(surface: "pygame.Surface", name: str, rect: "pygame.Rect",
              tile_size: int, grid_pos: Tuple[int, int], seed: int = 0,
              fallback_color: Tuple[int, int, int] = None) -> bool:
    """
    Draw a single tile to the surface.

    Returns True if sprite was used, False if fallback was drawn.
    """
    sprite = get_sprite(name, tile_size, grid_pos, seed)
    if sprite:
        surface.blit(sprite, rect)
        return True

    # Fallback drawing
    if fallback_color is None:
        fallback_color = (28, 32, 40)

    if name == "wall":
        draw_fallback_wall(surface, rect, fallback_color)
    elif name == "floor":
        draw_fallback_floor(surface, rect, fallback_color)
    elif name in ("start", "vault", "exit"):
        symbol = {"start": "S", "vault": "V", "exit": "E"}.get(name, "?")
        draw_fallback_special(surface, rect, fallback_color, symbol)
    return False


def draw_entity(surface: "pygame.Surface", name: str, rect: "pygame.Rect",
                tile_size: int, color: Tuple[int, int, int],
                letter: str = "", state: str = "",
                sprites: Optional[Dict[str, Optional["pygame.Surface"]]] = None) -> bool:
    """
    Draw an entity (player/enemy) to the surface.

    Returns True if sprite was used, False if fallback was drawn.
    """
    # For enemies, select sprite based on state
    if name.startswith("enemy_"):
        sprite_name = f"enemy_{state}" if state in ("patrol", "chase", "flank") else name
    else:
        sprite_name = name

    # First try the passed sprites cache (backward compat)
    if sprites is not None and sprite_name in sprites:
        sprite = sprites[sprite_name]
        if sprite is not None:
            sprite_rect = sprite.get_rect(center=rect.center)
            surface.blit(sprite, sprite_rect)
            return True

    # Then try the new system
    sprite = get_sprite(sprite_name, tile_size)
    if sprite:
        sprite_rect = sprite.get_rect(center=rect.center)
        surface.blit(sprite, sprite_rect)
        return True

    # Fallback
    draw_fallback_entity(surface, rect, color, letter)
    return False