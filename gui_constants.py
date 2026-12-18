"""Constants for the Adaptive Enemies GUI - shared by gui.py and plug-in modules."""

# ============================================================
# DISPLAY CONSTANTS
# ============================================================

TILE = 24
PANEL_W = 260

# ============================================================
# COLOURS (R, G, B)
# ============================================================

# Map tile colours
COL_WALL = (40, 40, 50)       # dark grey
COL_FLOOR = (30, 35, 50)      # dark blue-grey
COL_START = (100, 150, 255)   # blue (distinct from exit/vault)
COL_VAULT = (180, 100, 220)   # purple
COL_EXIT = (80, 220, 80)      # green (bright)

# Entity colours
COL_PLAYER = (50, 200, 220)   # cyan
COL_ENEMY_1 = (220, 60, 60)   # red
COL_ENEMY_2 = (230, 140, 40)  # orange
COL_ENEMY_3 = (220, 200, 50)  # yellow
COL_ENEMIES = [COL_ENEMY_1, COL_ENEMY_2, COL_ENEMY_3]

# UI colours
COL_PANEL_BG = (20, 22, 30)
COL_PANEL_TEXT = (200, 200, 210)
COL_PANEL_ACCENT = (120, 180, 255)
COL_CAUGHT = (220, 60, 60)     # red
COL_ESCAPED = (80, 220, 80)    # green
COL_STATUS_BG = (15, 15, 20)
COL_STATUS_TEXT = (200, 200, 210)

# Grid line colour
COL_GRID_LINE = (25, 28, 38)
COL_PANEL_BORDER = (50, 55, 70)
COL_STATUS_BORDER = (50, 55, 70)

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
