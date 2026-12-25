"""Constants for the Adaptive Enemies GUI - shared by gui.py and plug-in modules."""

# ============================================================
# DISPLAY CONSTANTS
# ============================================================

# Default tile size (computed dynamically via compute_tile_size()).
TILE = 32
PANEL_W = 288   # Left tactical mission sidebar width
TIMELINE_H = 44  # Height of replay timeline / status bar

# New tactical chrome dimensions
NAV_BAR_H = 50
BOTTOM_CARDS_H = 72
MINIMAP_W = 168
MINIMAP_H = 112

# ============================================================
# TACTICAL STEALTH PALETTE (SNEAKOUT-inspired)
# ============================================================

COL_VOID = (11, 14, 17)             # #0B0E11 deep charcoal background
COL_SURFACE = (16, 20, 24)          # #101418 dark card/panel surface
COL_SURFACE_ALT = (22, 27, 33)      # #161B21 raised row / button surface
COL_BORDER = (36, 43, 51)           # #242B33 crisp subtle border
COL_BORDER_BRIGHT = (56, 66, 78)    # #38424E active border

COL_ACCENT_LIME = (216, 245, 43)    # #D8F52B signature electric lime
COL_ACCENT_MINT = (42, 245, 152)    # #2AF598 extraction / online mint
COL_ACCENT_RED = (242, 56, 90)      # #F2385A danger / guard / alert
COL_ACCENT_AMBER = (255, 180, 84)   # #FFB454 flank / warning amber

COL_TEXT_PRIMARY = (242, 244, 247)  # #F2F4F7 crisp white
COL_TEXT_SECONDARY = (138, 148, 160)# #8A94A0 cool slate gray
COL_TEXT_DIM = (92, 102, 114)       # #5C6672 muted label text

# Sector names mapped to the actual 4 game levels
SECTOR_INFO = {
    1: ("SECTOR 01", "BLACKOUT", "Rooms & corridors facility"),
    2: ("SECTOR 02", "HOLLOW", "Subterranean cave network"),
    3: ("SECTOR 03", "LABYRINTH", "Interconnected loop maze"),
    4: ("SECTOR 04", "TRIAD", "Three-lane tactical complex"),
}

# ============================================================
# COLOURS (R, G, B) - Backward-compatible constants
# ============================================================

# Map tile colours - dark tactical charcoal/slate
COL_WALL = (30, 37, 45)             # #1E252D server block wall
COL_FLOOR = (19, 24, 30)            # #13181E tactical floor
COL_START = (90, 175, 255)          # subtle cool blue spawn
COL_VAULT = COL_ACCENT_LIME         # electric lime vault/key tile
COL_EXIT = COL_ACCENT_MINT          # mint extraction exit

# Entity colours
COL_PLAYER = COL_ACCENT_LIME        # electric lime stealth operative
COL_ENEMY_PATROL = (242, 92, 118)   # alert crimson-rose patrol guard
COL_ENEMY_CHASE = (255, 56, 86)     # intense crimson chase guard
COL_ENEMY_FLANK = (255, 180, 84)    # amber flank guard
COL_ENEMIES = [COL_ENEMY_PATROL, COL_ENEMY_CHASE, COL_ENEMY_FLANK]

# Enemy state colours (for markers, glows, UI)
COL_STATE_PATROL = COL_ENEMY_PATROL
COL_STATE_CHASE = COL_ENEMY_CHASE
COL_STATE_FLANK = COL_ENEMY_FLANK

# UI colours - dark sidebar
COL_PANEL_BG = COL_SURFACE
COL_PANEL_TEXT = COL_TEXT_PRIMARY
COL_PANEL_ACCENT = COL_ACCENT_LIME
COL_PANEL_DIM = COL_TEXT_DIM
COL_CAUGHT = COL_ACCENT_RED
COL_ESCAPED = COL_ACCENT_MINT
COL_STATUS_BG = COL_SURFACE
COL_STATUS_TEXT = COL_TEXT_SECONDARY

# Grid line & border colours
COL_GRID_LINE = (29, 36, 44)
COL_PANEL_BORDER = COL_BORDER
COL_STATUS_BORDER = COL_BORDER

# Lighting colours
COL_VIGNETTE = (0, 0, 0, 140)
COL_TORCH_GLOW = (216, 245, 43, 90)
COL_VAULT_GLOW = (216, 245, 43, 120)
COL_EXIT_GLOW = (42, 245, 152, 110)

# Vision cone colours (translucent crimson/amber matching reference video)
COL_VISION_PATROL = (242, 56, 90, 42)
COL_VISION_CHASE = (255, 56, 86, 68)
COL_VISION_FLANK = (255, 180, 84, 52)

# Heatmap gradient - cool cyan -> lime -> amber -> crimson
HEATMAP_STOPS = [
    (0.00, (100,  40, 140,   0)),   # transparent start
    (0.25, (140,  45, 155,  68)),   # deep purple
    (0.50, (220,  56, 125, 122)),   # magenta-crimson
    (0.75, (255, 130,  50, 170)),   # warm orange
    (1.00, (216, 245,  43, 210)),   # electric lime peak
]
HEATMAP_MIN_ALPHA = 0
HEATMAP_MAX_ALPHA = 210

# ============================================================
# KEY MAPPINGS
# ============================================================

MOVE_KEYS = {}
TOGGLE_HEATMAP = None        # H
TOGGLE_ENEMY_PATHS = None    # E
TOGGLE_REPLAY = None         # P
TOGGLE_RESULTS = None        # G

# ============================================================
# SPRITE NAMES
# ============================================================

_SPRITE_NAMES = [
    "wall", "floor", "start", "vault", "exit",
    "player", "enemy_patrol", "enemy_chase", "enemy_flank"
]

# ============================================================
# MENU CONSTANTS
# ============================================================

MENU_TITLE = "SNEAK OUT."
MENU_FONT_SIZE = 64
MENU_ITEM_FONT_SIZE = 22
MENU_SMALL_FONT_SIZE = 16

# ============================================================
# HEATMAP LEGEND CONSTANTS
# ============================================================

HEATMAP_LEGEND_WIDTH = 240
HEATMAP_LEGEND_HEIGHT = 28
HEATMAP_LEGEND_PADDING = 12

# ============================================================
# PANEL LAYOUT CONSTANTS
# ============================================================

PANEL_PADDING = 16
PANEL_SECTION_GAP = 12
PANEL_HEADER_SIZE = 22
PANEL_BODY_SIZE = 15
PANEL_SMALL_SIZE = 13

ENEMY_ROW_HEIGHT = 28
ENEMY_ICON_SIZE = 20

MARKOV_BAR_HEIGHT = 12
MARKOV_BAR_GAP = 4
MARKOV_MAX_BARS = 3

OBJECTIVE_ICON_SIZE = 18
OBJECTIVE_GAP = 10

# ============================================================
# ANIMATION / EFFECT CONSTANTS
# ============================================================

TORCH_FLICKER_SPEED = 0.12
TORCH_FRAMES = 5
VIGNETTE_INTENSITY = 0.50
GLOW_PULSE_SPEED = 2.0
GLOW_PULSE_AMPLITUDE = 0.15

# ============================================================
# REPLAY CONSTANTS
# ============================================================

REPLAY_FPS = 4.0
TIMELINE_HANDLE_RADIUS = 10
TIMELINE_TRACK_HEIGHT = 8

# ============================================================
# AUDIO CONSTANTS
# ============================================================

DEFAULT_MUSIC_PATH = "assets/audio/dungeon_theme.ogg"
MUSIC_DEFAULT_VOLUME = 0.45
MUSIC_VOLUME_STEP = 0.1
MUSIC_FADEOUT_MS = 1000
COL_AUDIO_ON = COL_ACCENT_MINT
COL_AUDIO_OFF = COL_TEXT_DIM

# ============================================================
# DEMO MODE & MENU CONSTANTS
# ============================================================

MENU_WIDTH = 1180
MENU_HEIGHT = 720
COL_MENU_HIGHLIGHT_BG = (32, 39, 46)
COL_MENU_ROW_BG = COL_SURFACE_ALT
COL_MENU_SELECTED_LEVEL_BG = (26, 33, 38)
COL_MENU_HINT = COL_TEXT_DIM

DEMO_DEFAULT_ROUNDS = 15
DEMO_MIN_ROUNDS = 5
DEMO_MAX_ROUNDS = 50
DEMO_ROUNDS_STEP = 5

DEMO_DEFAULT_SPEED = 8
DEMO_MIN_SPEED = 2
DEMO_MAX_SPEED = 20
DEMO_SPEED_STEP = 2

DEMO_ROUND_BANNER_SECONDS = 1.2

COL_DEMO_STATUS = COL_ACCENT_AMBER
COL_DEMO_PAUSED = (255, 140, 80)
COL_SUMMARY_BG = (11, 14, 17, 236)
COL_SUMMARY_CARD_BG = COL_SURFACE_ALT
COL_SUMMARY_BORDER = COL_ACCENT_LIME
COL_CHART_BG = COL_VOID
COL_CHART_GRID = COL_BORDER

DEMO_SQUARE_SIZE = 12
DEMO_SQUARE_GAP = 3
DEMO_SUMMARY_BAR_HEIGHT = 96
DEMO_SUMMARY_BAR_GAP = 4
