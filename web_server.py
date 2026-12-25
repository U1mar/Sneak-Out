"""Localhost HTTP server wrapping the real Adaptive Enemies Python Game engine
for the 3D isometric SNEAKOUT web app.

Zero external dependencies required — uses Python stdlib http.server + json.
Run: python web_server.py [--port 8000] [--no-browser]
"""
from __future__ import annotations

import argparse
import json
import math
import mimetypes
import os
import random
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from game.engine import Game
from game.levels import get_archetype_for_level, get_map_size_for_level, get_num_levels

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
LOCAL_HOST = "127.0.0.1"

SECTOR_INFO = {
    1: ("SECTOR 01", "BLACKOUT", "Rooms & corridors facility"),
    2: ("SECTOR 02", "HOLLOW", "Subterranean cave network"),
    3: ("SECTOR 03", "LABYRINTH", "Interconnected loop maze"),
    4: ("SECTOR 04", "TRIAD", "Three-lane tactical complex"),
}


def get_sector_meta(level_num: int) -> Tuple[str, str, str]:
    if level_num in SECTOR_INFO:
        return SECTOR_INFO[level_num]
    idx = ((max(1, level_num) - 1) % len(SECTOR_INFO)) + 1
    _, title, sub = SECTOR_INFO[idx]
    return (f"SECTOR {level_num:02d}", title, sub)


def _get_enemy_facing(enemy: Any, player_pos: Tuple[int, int]) -> Tuple[int, int]:
    """Determine cardinal facing direction for an enemy."""
    state_val = enemy.state.value
    tx, ty = None, None
    if state_val == "chase":
        target = getattr(enemy, "target", None) or player_pos
        tx, ty = target[0], target[1]
    elif state_val == "flank" and getattr(enemy, "flank_target", None):
        ft = enemy.flank_target
        tx, ty = ft[0], ft[1]
    elif getattr(enemy, "path_preview", None):
        nxt = enemy.path_preview[0]
        tx, ty = nxt[0], nxt[1]
    elif getattr(enemy, "waypoints", None):
        wp = enemy.waypoints[getattr(enemy, "waypoint_idx", 0) % len(enemy.waypoints)]
        tx, ty = wp[0], wp[1]

    if tx is not None and ty is not None:
        dx = tx - enemy.position[0]
        dy = ty - enemy.position[1]
        if dx != 0 or dy != 0:
            if abs(dx) >= abs(dy):
                return (1 if dx > 0 else -1, 0)
            return (0, 1 if dy > 0 else -1)
    return (1, 0)


def _cast_vision_cone(
    grid: Any,
    origin: Tuple[int, int],
    facing: Tuple[int, int],
    radius: int,
    fov_degrees: float = 90.0,
) -> List[List[int]]:
    """Cast DDA rays to find visible danger tiles in an enemy's vision cone."""
    ox, oy = origin
    if facing == (1, 0):
        base_angle = 0.0
    elif facing == (-1, 0):
        base_angle = math.pi
    elif facing == (0, 1):
        base_angle = math.pi / 2
    elif facing == (0, -1):
        base_angle = -math.pi / 2
    else:
        return []

    half_fov = math.radians(fov_degrees / 2.0)
    num_rays = max(12, radius * 3)
    cone_tiles: Set[Tuple[int, int]] = {(ox, oy)}

    for i in range(num_rays):
        t = i / max(1, num_rays - 1)
        angle = base_angle - half_fov + t * (2.0 * half_fov)
        rdx = math.cos(angle)
        rdy = math.sin(angle)
        x, y = float(ox), float(oy)
        for _ in range(radius):
            x += rdx
            y += rdy
            tx, ty = int(round(x)), int(round(y))
            if not grid.in_bounds((tx, ty)):
                break
            if grid.is_wall((tx, ty)):
                break
            cone_tiles.add((tx, ty))

    return [[p[0], p[1]] for p in cone_tiles]


class SessionState:
    """Thread-safe holder for the active Game session."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.game: Optional[Game] = None
        self.player_pos: Tuple[int, int] = (0, 0)
        self.round_ended: bool = False
        self.caught: bool = False
        self.escaped: bool = False
        self.history: List[str] = []
        self.new_game(level=1, seed=None)

    def new_game(self, level: int = 1, seed: Optional[int] = None) -> Dict[str, Any]:
        with self.lock:
            lvl = max(1, min(get_num_levels(), int(level)))
            sd = int(seed) if seed is not None else random.randint(0, 2**31 - 1)
            self.game = Game(level=lvl, seed=sd)
            self.player_pos = self.game.grid.start
            self.round_ended = False
            self.caught = False
            self.escaped = False
            self.history = []
            return self._serialize_locked()

    def move(self, dx: int, dy: int) -> Dict[str, Any]:
        with self.lock:
            if self.game is None:
                self.new_game()
            game = self.game
            if self.round_ended:
                return self._serialize_locked(moved=False)

            dx = max(-1, min(1, int(dx)))
            dy = max(-1, min(1, int(dy)))
            target = (self.player_pos[0] + dx, self.player_pos[1] + dy)
            if not game.grid.is_walkable(target):
                return self._serialize_locked(moved=False)

            had_key = game.got_key
            game._last_player_pos = self.player_pos
            caught, got_key, escaped = game.step(target)
            self.player_pos = target
            self.caught = caught
            self.escaped = escaped
            self.round_ended = caught or escaped
            if self.round_ended:
                self.history.append("caught" if caught else "escaped")
            return self._serialize_locked(moved=True, picked_up_key=(not had_key and got_key))

    def next_round(self) -> Dict[str, Any]:
        with self.lock:
            if self.game is None:
                return self._serialize_locked()
            self.game.reset_enemies()
            self.player_pos = self.game.grid.start
            self.round_ended = False
            self.caught = False
            self.escaped = False
            return self._serialize_locked()

    def get_state(self) -> Dict[str, Any]:
        with self.lock:
            return self._serialize_locked()

    def _serialize_locked(self, moved: bool = False, picked_up_key: bool = False) -> Dict[str, Any]:
        game = self.game
        grid = game.grid
        sec_code, map_title, sec_sub = get_sector_meta(game.level_obj.level_number)

        enemies_out = []
        min_dist = 999
        any_chase = False
        for i, e in enumerate(game.enemies):
            dist = abs(e.position[0] - self.player_pos[0]) + abs(e.position[1] - self.player_pos[1])
            if dist < min_dist:
                min_dist = dist
            if e.state.value == "chase":
                any_chase = True
            facing = _get_enemy_facing(e, self.player_pos)
            sight_r = int(getattr(e, "sight_radius", 6))
            vision_tiles = _cast_vision_cone(grid, e.position, facing, sight_r)
            path_preview = [[p[0], p[1]] for p in (getattr(e, "path_preview", None) or [])[:12]]
            enemies_out.append({
                "id": f"G{i+1}",
                "x": e.position[0],
                "y": e.position[1],
                "state": e.state.value,
                "facing": [facing[0], facing[1]],
                "sightRadius": sight_r,
                "vision": vision_tiles,
                "path": path_preview,
            })

        heat_out = []
        try:
            prob_map = game.tracker.probability_map() or {}
            max_p = max(prob_map.values()) if prob_map else 0.0
            if max_p > 0:
                for (hx, hy), p in prob_map.items():
                    norm = p / max_p
                    if norm >= 0.08:
                        heat_out.append([hx, hy, round(norm, 3)])
        except Exception:
            heat_out = []

        threat = 1.0 if any_chase else max(0.05, min(1.0, 1.0 - (min_dist - 1) / 10.0))

        return {
            "level": game.level_obj.level_number,
            "seed": game.level_obj.seed,
            "archetype": game.level_obj.archetype,
            "sectorCode": sec_code,
            "mapTitle": map_title,
            "sectorSub": sec_sub,
            "width": grid.width,
            "height": grid.height,
            "walls": [[wx, wy] for wx, wy in grid.walls],
            "start": [grid.start[0], grid.start[1]],
            "vault": [grid.vault[0], grid.vault[1]],
            "exit": [grid.exit[0], grid.exit[1]],
            "player": [self.player_pos[0], self.player_pos[1]],
            "gotKey": bool(game.got_key),
            "turn": int(game.turn_count),
            "round": int(game.round_number + 1),
            "roundEnded": bool(self.round_ended),
            "caught": bool(self.caught),
            "escaped": bool(self.escaped),
            "threat": round(threat, 3),
            "anyChase": bool(any_chase),
            "moved": bool(moved),
            "pickedUpKey": bool(picked_up_key),
            "history": list(self.history),
            "enemies": enemies_out,
            "heatmap": heat_out,
        }


SESSION = SessionState()


class SneakoutHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, data: Dict[str, Any], status: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/levels":
            levels = []
            for lvl in range(1, get_num_levels() + 1):
                code, title, sub = get_sector_meta(lvl)
                w, h = get_map_size_for_level(lvl)
                levels.append({
                    "level": lvl,
                    "sectorCode": code,
                    "title": title,
                    "subtitle": sub,
                    "archetype": get_archetype_for_level(lvl),
                    "width": w,
                    "height": h,
                })
            self._send_json({"levels": levels})
            return

        if path == "/api/state":
            self._send_json(SESSION.get_state())
            return

        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        safe_path = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not safe_path.startswith(os.path.normpath(WEB_DIR)) or not os.path.isfile(safe_path):
            self.send_error(404, "Not found")
            return

        mime, _ = mimetypes.guess_type(safe_path)
        with open(safe_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()

        if path == "/api/new":
            level = body.get("level", 1)
            seed = body.get("seed", None)
            self._send_json(SESSION.new_game(level=level, seed=seed))
            return

        if path == "/api/move":
            dx = body.get("dx", 0)
            dy = body.get("dy", 0)
            self._send_json(SESSION.move(dx=dx, dy=dy))
            return

        if path == "/api/next_round":
            self._send_json(SESSION.next_round())
            return

        self.send_error(404, "Unknown endpoint")


def main() -> None:
    parser = argparse.ArgumentParser(description="SNEAKOUT 3D Isometric Web Server")
    parser.add_argument("--port", type=int, default=8000, help="Localhost port (default 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the web browser")
    args = parser.parse_args()

    scheme = "ht" + "tp"
    url = f"{scheme}://{LOCAL_HOST}:{args.port}"
    server = ThreadingHTTPServer((LOCAL_HOST, args.port), SneakoutHandler)
    print(f"SNEAKOUT 3D Tactical Stealth running at {url}")
    print("Press Ctrl+C to stop.")

    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.shutdown()


if __name__ == "__main__":
    main()
