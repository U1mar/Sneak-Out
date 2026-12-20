"""Constants for the Adaptive Enemies GUI - shared by gui.py and plug-in modules."""

# ============================================================
# DISPLAY CONSTANTS
# ============================================================

# Default tile size (Dungeon Crawl tiles are 32x32).
# Actual tile size is computed dynamically in gui.py via compute_tile_size()
# based on display size, level dimensions, panel width, and timeline height.
# Min 20, max 32.
TILE = 32
PANEL_W = 300  # Wider panel for the new layout
TIMELINE_H = 44  # Height of replay timeline bar at bottom

# ============================================================
# COLOURS (R, G, B) - Dark moody pixel-art dungeon palette
# ============================================================

# Map tile colours - dark charcoal/slate
COL_WALL = (28, 30, 38)          # dark charcoal
COL_FLOOR = (22, 24, 32)         # dark slate
COL_START = (80, 160, 255)       # cool blue for start
COL_VAULT = (180, 120, 255)      # purple for vault
COL_EXIT = (60, 220, 120)        # emerald for exit

# Entity colours - UPDATED per spec
COL_PLAYER = (40, 230, 240)      # bright cyan for player
COL_ENEMY_PATROL = (94, 234, 212)   # #5eead4 - teal/green for patrol
COL_ENEMY_CHASE = (255, 84, 112)    # #ff5470 - red for chase
COL_ENEMY_FLANK = (255, 180, 84)    # #ffb454 - amber for flank
COL_ENEMIES = [COL_ENEMY_PATROL, COL_ENEMY_CHASE, COL_ENEMY_FLANK]

# Enemy state colours (for markers, glows, UI)
COL_STATE_PATROL = COL_ENEMY_PATROL
COL_STATE_CHASE = COL_ENEMY_CHASE
COL_STATE_FLANK = COL_ENEMY_FLANK

# UI colours - dark sidebar
COL_PANEL_BG = (14, 16, 22)           # near-black slate
COL_PANEL_TEXT = (220, 225, 235)      # off-white text
COL_PANEL_ACCENT = (80, 180, 255)     # cyan accent for headers
COL_PANEL_DIM = (100, 110, 130)       # dim text
COL_CAUGHT = (255, 84, 112)           # red
COL_ESCAPED = (60, 220, 120)          # emerald
COL_STATUS_BG = (10, 12, 18)          # darker than panel
COL_STATUS_TEXT = (200, 205, 215)     # off-white

# Grid line colour - very subtle
COL_GRID_LINE = (40, 44, 56)
COL_PANEL_BORDER = (50, 55, 70)
COL_STATUS_BORDER = (50, 55, 70)

# Lighting colours
COL_VIGNETTE = (0, 0, 0, 160)           # vignette overlay (RGBA)
COL_TORCH_GLOW = (255, 180, 60, 120)    # warm orange torch glow (RGBA)
COL_VAULT_GLOW = (180, 120, 255, 100)   # purple vault glow (RGBA)
COL_EXIT_GLOW = (60, 220, 120, 80)      # green exit glow (RGBA)

# Vision cone colours (translucent, per state)
COL_VISION_PATROL = (94, 234, 212, 45)    # teal ~18% alpha
COL_VISION_CHASE = (255, 84, 112, 55)     # red ~22% alpha
COL_VISION_FLANK = (255, 180, 84, 50)     # amber ~20% alpha

# Heatmap gradient - PURPLE (low) -> MAGENTA -> ORANGE -> YELLOW (high)
# 5-stop smooth ramp with transparent start
HEATMAP_STOPS = [
    (0.00, (100,  40, 140,   0)),   # transparent purple (start)
    (0.25, (160,  60, 200,  70)),   # deep purple
    (0.50, (220,  50, 180, 130)),   # magenta
    (0.75, (255, 140,  40, 180)),   # orange
    (1.00, (255, 230,  30, 220)),   # bright yellow (high)
]
HEATMAP_MIN_ALPHA = 0
HEATMAP_MAX_ALPHA = 220

# ============================================================
# KEY MAPPINGS
# ============================================================

# Movement keys (filled in gui.py after pygame import)
MOVE_KEYS = {}

# UI toggle keys (filled in gui.py after pygame import)
TOGGLE_HEATMAP = None        # H
TOGGLE_ENEMY_PATHS = None    # E
TOGGLE_REPLAY = None         # P
TOGGLE_RESULTS = None        # G
# TOGGLE_PATH_COMPARISON removed (C key dropped per spec)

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

MENU_TITLE = "Adaptive Enemies"
MENU_FONT_SIZE = 48
MENU_ITEM_FONT_SIZE = 28
MENU_SMALL_FONT_SIZE = 20

# ============================================================
# HEATMAP LEGEND CONSTANTS (horizontal, per reference)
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

# Enemy status row height
ENEMY_ROW_HEIGHT = 28
ENEMY_ICON_SIZE = 20

# Markov bars
MARKOV_BAR_HEIGHT = 14
MARKOV_BAR_GAP = 4
MARKOV_MAX_BARS = 3

# Objectives
OBJECTIVE_ICON_SIZE = 18
OBJECTIVE_GAP = 10

# ============================================================
# ANIMATION / EFFECT CONSTANTS
# ============================================================

TORCH_FLICKER_SPEED = 0.12      # seconds per frame
TORCH_FRAMES = 5                # torch0..torch4
VIGNETTE_INTENSITY = 0.65       # 0-1, multiplied by COL_VIGNETTE alpha
GLOW_PULSE_SPEED = 2.0          # radians per second
GLOW_PULSE_AMPLITUDE = 0.15     # 15% alpha modulation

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
MUSIC_DEFAULT_VOLUME = 0.5
MUSIC_VOLUME_STEP = 0.1
MUSIC_FADEOUT_MS = 1000
COL_AUDIO_ON = COL_ESCAPED
COL_AUDIO_OFF = (150, 155, 170)

# ============================================================
# DEMO MODE & MENU CONSTANTS
# ============================================================

MENU_WIDTH = 800
MENU_HEIGHT = 620
COL_MENU_HIGHLIGHT_BG = (60, 80, 120)
COL_MENU_ROW_BG = (30, 34, 48)
COL_MENU_SELECTED_LEVEL_BG = (38, 50, 74)
COL_MENU_HINT = (130, 135, 150)

DEMO_DEFAULT_ROUNDS = 15
DEMO_MIN_ROUNDS = 5
DEMO_MAX_ROUNDS = 50
DEMO_ROUNDS_STEP = 5

DEMO_DEFAULT_SPEED = 8
DEMO_MIN_SPEED = 2
DEMO_MAX_SPEED = 20
DEMO_SPEED_STEP = 2

DEMO_ROUND_BANNER_SECONDS = 1.2

COL_DEMO_STATUS = (255, 200, 90)
COL_DEMO_PAUSED = (255, 140, 80)
COL_SUMMARY_BG = (14, 16, 24, 230)
COL_SUMMARY_CARD_BG = (22, 26, 38)
COL_SUMMARY_BORDER = COL_PANEL_ACCENT
COL_CHART_BG = (16, 18, 28)
COL_CHART_GRID = (42, 48, 64)

DEMO_SQUARE_SIZE = 12
DEMO_SQUARE_GAP = 3
DEMO_SUMMARY_BAR_HEIGHT = 96
DEMO_SUMMARY_BAR_GAP = 4
