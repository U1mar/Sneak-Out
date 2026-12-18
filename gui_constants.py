"""Constants for the Adaptive Enemies GUI - shared by gui.py and plug-in modules."""

# ============================================================
# DISPLAY CONSTANTS
# ============================================================

TILE = 24
PANEL_W = 280  # Slightly wider panel for better readability

# ============================================================
# COLOURS (R, G, B) - Muted charcoal/slate palette
# ============================================================

# Map tile colours - muted charcoal/slate
COL_WALL = (35, 38, 45)        # dark charcoal
COL_FLOOR = (28, 32, 40)       # dark slate
COL_START = (90, 140, 240)     # muted blue for start
COL_VAULT = (160, 100, 200)    # muted purple for vault
COL_EXIT = (70, 200, 90)       # muted green for exit

# Entity colours
COL_PLAYER = (50, 220, 230)    # bright cyan for player/action
COL_ENEMY_1 = (200, 50, 50)    # restrained red for threats
COL_ENEMY_2 = (200, 90, 50)    # red-orange variant
COL_ENEMY_3 = (200, 120, 50)   # red-amber variant
COL_ENEMIES = [COL_ENEMY_1, COL_ENEMY_2, COL_ENEMY_3]

# UI colours - dark sidebar
COL_PANEL_BG = (18, 20, 26)       # near-black slate
COL_PANEL_TEXT = (210, 215, 225)  # off-white text
COL_PANEL_ACCENT = (80, 180, 255) # cyan accent for headers
COL_CAUGHT = (200, 50, 50)        # restrained red
COL_ESCAPED = (70, 200, 90)       # muted green
COL_STATUS_BG = (15, 17, 22)      # darker than panel
COL_STATUS_TEXT = (200, 205, 215) # off-white

# Grid line colour - very subtle
COL_GRID_LINE = (45, 48, 58)
COL_PANEL_BORDER = (60, 65, 80)
COL_STATUS_BORDER = (60, 65, 80)

# Heatmap gradient - amber/gold for predictions (not blue->red)
# Goes from transparent -> amber -> gold -> orange -> red
HEATMAP_MIN_ALPHA = 60
HEATMAP_MAX_ALPHA = 200

# ============================================================
# KEY MAPPINGS
# ============================================================

# Movement keys (filled in gui.py after pygame import)
MOVE_KEYS = {}

# UI toggle keys (filled in gui.py after pygame import)
TOGGLE_HEATMAP = None
TOGGLE_ENEMY_PATHS = None
TOGGLE_REPLAY = None
TOGGLE_RESULTS = None
TOGGLE_PATH_COMPARISON = None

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
# HEATMAP LEGEND CONSTANTS
# ============================================================

HEATMAP_LEGEND_WIDTH = 160
HEATMAP_LEGEND_HEIGHT = 100
HEATMAP_LEGEND_PADDING = 10