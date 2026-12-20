"""Allow launching the Pygame GUI via `python -m gui [level] [seed]`."""
import sys
from gui.app import run

if __name__ == "__main__":
    lvl = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sd = int(sys.argv[2]) if len(sys.argv) > 2 else None
    run(lvl, sd)
