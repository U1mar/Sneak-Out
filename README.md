<div align="center">

# 🔺 SNEAKOUT · Adaptive Enemies

### *The route you repeat becomes the route they guard.*

A turn-based tactical stealth roguelike where adaptive enemies **observe your movement habits**, **model your corridor transitions with Markov chains**, and **reweight A\* pathfinding costs in real time** to intercept you across rounds—playable in **3D Isometric Web**, **Tactical Pygame GUI**, or **ANSI Terminal**.

<p>
  <a href="https://github.com/U1mar/Adaptive_Enemies"><img src="https://img.shields.io/badge/GitHub-U1mar%2FAdaptive__Enemies-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Repository"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/3D%20Web%20App-Zero%20Dependencies-D8F52B?style=for-the-badge" alt="3D Isometric Web App">
  <img src="https://img.shields.io/badge/Pygame-2.6%2B-00C853?style=for-the-badge&logo=python&logoColor=white" alt="Pygame">
  <img src="https://img.shields.io/badge/DSA-BFS%20%C2%B7%20Dijkstra%20%C2%B7%20A*-FF6F00?style=for-the-badge" alt="Hand-Written Pathfinding">
  <img src="https://img.shields.io/badge/AI-Markov%20Chain%20%2B%20Heatmap-9C27B0?style=for-the-badge" alt="Adaptive AI">
  <img src="https://img.shields.io/badge/Sectors-4%20Procedural%20Maps-00ACC1?style=for-the-badge" alt="4 Procedural Sectors">
</p>

<p>
  <a href="#-how-to-play">How to Play</a> •
  <a href="#-three-ways-to-play">Play Modes</a> •
  <a href="#-3d-isometric-web-app">3D Web App</a> •
  <a href="#-tactical-pygame-gui">Pygame GUI</a> •
  <a href="#-gameplay-gallery">Gallery</a> •
  <a href="#-how-the-adaptive-ai-works">Adaptive AI</a> •
  <a href="#-procedural-sectors--difficulty-scaling">Sectors</a> •
  <a href="#-controls--overlays">Controls</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-benchmarks--evaluation">Benchmarks</a> •
  <a href="#-project-architecture">Architecture</a> •
  <a href="#-team">Team</a>
</p>

<br>

<img src="docs/screens/web_gameplay.png" alt="SNEAKOUT 3D Isometric Web App Live Gameplay" width="95%">

*Live SNEAKOUT 3D Isometric Web App (`Sector 01 · BLACKOUT`) showing depth-sorted server-rack walls, glowing vault key, crimson guard vision cone, live detection telemetry, sidebar D-pad, and 2D radar mini-map.*

</div>

---

## 🎯 Overview

Static stealth AI is predictable: once you memorize a guard's patrol loop, you can exploit it forever. **SNEAKOUT · Adaptive Enemies** flips the script.

Your mission in every round is simple:
1. Spawn at the **Sector Entry (`Start`)** and infiltrate the facility unseen.
2. Locate and grab the glowing lime **Vault Key (`V`)**.
3. Reach the mint **Extraction Portal / Doorway (`E`)** without getting caught.

The twist? **Enemy memory survives round resets.** Every tile you step on heats up a decaying visit-probability map, and every route switch updates a first-order Markov chain. Repeat your favorite lane and **Patrollers** bias their waypoints toward it while **Flankers** lock down chokepoints ahead of your escape path.

> [!TIP]
> **Master the Bait & Switch:** Commit to one corridor in early rounds to pull enemy probability heat and Flankers toward that side of the facility—then pivot to an alternate route to slip past their ambush!

---

## 📖 How to Play

Every turn is simultaneous and tactical: **you move 1 tile (or wait in place), then all guards observe, update their AI memory, and take 1 step.**

### Mission Flow (All Play Modes)
1. **Pick a Sector:** Choose from 4 procedurally generated facilities — **01 BLACKOUT**, **02 HOLLOW**, **03 LABYRINTH**, or **04 TRIAD**.
2. **Read the Telemetry:** Watch the **DETECTION** bar (`LOW` → `ELEVATED` → `HIGH` → `HUNTED`), guard state indicators (`PATROL`, `FLANK`, `CHASE`), and crimson/amber **vision cones**.
3. **Steal the Key:** Step onto the glowing **lime Vault Key** to check off `Grab the vault key`. Your operative gains a mint key badge and the **Extraction Doorway** illuminates.
4. **Extract Alive:** Reach the mint **Extraction Portal** before a guard intercepts you (stepping onto a guard, being stepped on, or swapping tiles with a guard triggers `SIGNAL LOST`).
5. **Adapt Across Rounds:** On the `EXTRACTED` or `SIGNAL LOST` screen, select **NEXT ROUND →** (or press `Enter` / `R`). Positions reset, but **the guards keep everything they learned about your route**—toggle **`MAP` (`H`)** and **`PATHS` (`E`)** to see their heatmap and A\* interception routes live!

---

## 🕹️ Three Ways to Play

| Interface | Launch Command | Extra Installs? | Best For & Key Highlights |
| :--- | :--- | :---: | :--- |
| **🧊 3D Isometric Web App** | `python web_server.py` | **None** *(Python stdlib)* | **Recommended visual experience.** Depth-sorted 3D server racks, floating key & standing extraction portal, pulsing crimson vision cones, click-to-move, drag/zoom camera, Web Audio synth, and 2D radar mini-map. |
| **🎮 Tactical Pygame GUI** | `python main.py --gui` | `pygame` | **Full desktop app + Bot Demo & Replay.** Redesigned SNEAKOUT dark UI, beveled server-rack walls, procedural SFX + `.ogg` soundtrack, Bot Demo Mode (`--demo`), Replay Scrubber (`P`), Field Guide (`F1`), and Settings (`O`). |
| **⌨️ ANSI Terminal Mode** | `python main.py` | `readchar` | **Lightweight CLI play & debugging.** Single-keypress `W/A/S/D` movement, live ASCII/ANSI map, side HUD, and heatmaps straight in your terminal. |

---

## 🧊 3D Isometric Web App

Powered by **`web_server.py`** (Python stdlib HTTP server — **no npm, no bundler, no `pip install` needed**) and **`web/index.html`**, the localhost web app talks directly to the real Python `Game` engine while rendering every sector as a live **3D isometric tactical diorama**:

### Step-by-Step Instructions
1. **Start the server:** Run `python web_server.py` (automatically opens `http://127.0.0.1:8000` in your default browser; pass `--port 8080` to change ports or `--no-browser` to keep it headless).
2. **Choose a Sector:** On the **OPERATIONS** menu, click any of the 4 sector chips (`01 BLACKOUT`–`04 TRIAD`) to inspect the live `CAM / LIVE` 3D preview, then click **START MISSION →** (or press `Enter`).
3. **Move Your Operative:**
   - Press **`W A S D`** or **Arrow Keys** to move 1 tile, or **`Space`** to wait 1 turn.
   - **Click any adjacent floor tile** directly on the 3D floor (valid neighbors highlight in electric lime on hover).
   - Or click the on-screen sidebar D-pad (**`← ↑ ↓ →`** and **`WAIT`**).
4. **Control the 3D Camera:** **Click-and-drag** anywhere on the arena to pan, **scroll wheel** to zoom (`0.55× – 2.0×`), and press **`C`** to snap back to your operative (camera auto-follow can be toggled in **SETTINGS**).
5. **Inspect Adaptive AI Overlays & Audio:** Click **`VISION`**, **`MAP`**, or **`PATHS`** in the sidebar (or press **`V`**, **`H`**, **`E`**) to visualize guard vision cones, learned visit heatmaps, and planned A\* paths. Toggle synthesized footsteps/chimes and stealth bass music from **SETTINGS** or the top-right **`MUSIC`** button (**`M`**).
6. **Advance Rounds:** After `EXTRACTED` or `SIGNAL LOST`, click **NEXT ROUND →** (or press **`Enter`** / **`R`**) to play the next round with persistent guard memory, or press **`Esc`** / click **OPERATIONS** to return to the start menu.

<details>
<summary><b>🔌 Localhost REST API Endpoints (<code>web_server.py</code>)</b></summary>

| Method & Route | Purpose |
| :--- | :--- |
| `GET /api/levels` | Returns all 4 sectors with sector code, title, archetype, subtitle, and grid dimensions. |
| `GET /api/state` | Returns serialized live `Game` state (walls, objectives, player, enemies, vision cones, path previews, normalized heatmap). |
| `POST /api/new` | Starts a fresh `Game(level, seed)` session (`{ "level": 1..4, "seed": optional }`). |
| `POST /api/move` | Steps the real engine by `{ "dx": -1..1, "dy": -1..1 }`, returning updated positions, key pickup, and capture/escape flags. |
| `POST /api/next_round` | Calls `game.reset_enemies()` to start the next round while **preserving** the learned `Tracker` and `ZoneModel`. |

</details>

---

## 🎮 Tactical Pygame GUI

The desktop Pygame interface (`gui/`) has been completely redesigned around the **SNEAKOUT** tactical stealth aesthetic while keeping Bot Demo Mode, Replay Scrubber, and CLI automation flags intact:

### Step-by-Step Instructions
1. **Launch:** Run `python main.py --gui` (or jump straight into a Bot Demo with `python main.py --gui --demo fixed --level 1 --rounds 15 --speed 8`).
2. **Configure Your Operation (Start Menu):**
   - Click any sector chip (**`01 BLACKOUT`**, **`02 HOLLOW`**, **`03 LABYRINTH`**, **`04 TRIAD`**) or navigate with `↑`/`↓` (`W`/`S`).
   - Click the **`MODE`** selector (or press `Tab` / `←` `→`) to choose between **`I play`** (Human), **`Bot: Fixed Route`**, and **`Bot: Rotating Route`**.
   - In bot modes, click **`RND`** (or focus it and press `←`/`→`) to set the round count (`5–50`).
   - Click **`START MISSION >`** (or press `Enter`) to deploy.
3. **Play & Inspect:**
   - Move with **`W A S D` / Arrow Keys**, **`Space`** to wait, or the clickable sidebar D-pad (**`< ^ v > WAIT`**).
   - Monitor the live **`DETECTION`** meter, guard roster (`G1`–`G4` states), and bottom-right **2D radar mini-map** (which also tints with the learned heatmap when `MAP` is enabled).
   - Click the top nav bar or press **`F1`** (**Field Guide**) and **`O`** (**Settings**) at any time to adjust SFX, music volume, and tactical overlays (`VISION`, `MAP`, `PATHS`).
   - Press **`P`** after any completed round to scrub through the **Interactive Replay Timeline** frame-by-frame.

---

## 🖼️ Gameplay Gallery

### 🧊 3D Isometric Web App

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/web_menu.png" alt="SNEAKOUT 3D Web App Start Menu" width="100%">
      <br><sub><b>3D Web Start Menu</b> — Sector chips (<code>01 BLACKOUT</code>–<code>04 TRIAD</code>), top nav bar, bottom telemetry cards, and live animated <code>CAM / LIVE</code> 3D isometric preview.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/web_overlays.png" alt="SNEAKOUT 3D Web App Overlays in Sector 02 Hollow" width="100%">
      <br><sub><b>3D Adaptive Overlays (<code>02 HOLLOW</code>)</b> — <code>VISION</code> cones, learned <code>MAP</code> heatmap, and amber A* <code>PATHS</code> active during a <code>HUNTED</code> multi-guard chase.</sub>
    </td>
  </tr>
</table>

### 🎮 Redesigned Tactical Pygame GUI

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/start_menu.png" alt="SNEAKOUT Pygame GUI Start Menu" width="100%">
      <br><sub><b>Pygame Start Menu</b> — SNEAKOUT tactical layout with sector selector, Human/Bot mode switcher, isometric preview, and music toggle.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/demo_running.png" alt="Live Bot Demo with Heatmap and Overlays" width="100%">
      <br><sub><b>Live Bot Demo &amp; Learned Heatmap</b> — Bright purple-to-lime visit trail, checked key objective, per-round demo squares, and heatmap-tinted mini-map.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/demo_summary.png" alt="Bot Demo Summary Screen" width="100%">
      <br><sub><b>End-of-Demo Analytics Card</b> — Per-round capture vs. escape bar chart showing early escapes turning into captures as the guard adapts.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/level1.png" alt="Sector 01 BLACKOUT Rooms and Corridors" width="100%">
      <br><sub><b>Sector 01 · BLACKOUT (30×15)</b> — Rooms &amp; Corridors with beveled server-rack walls, glowing lime vault key, mint extraction door, and patrolling guard.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/level2.png" alt="Sector 02 HOLLOW Cellular Cave" width="100%">
      <br><sub><b>Sector 02 · HOLLOW (36×18)</b> — Organic Cellular Cave with 3 Patrollers (<code>P</code>), 1 Flanker (<code>F</code>), and live Bresenham vision cones.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/level3.png" alt="Sector 03 LABYRINTH Loop Maze" width="100%">
      <br><sub><b>Sector 03 · LABYRINTH (43×21)</b> — Randomized Kruskal loop maze with tight line-of-sight corridors and multi-guard <code>CHASE</code> engagement.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/level4.png" alt="Sector 04 TRIAD Three-Lane Complex" width="100%">
      <br><sub><b>Sector 04 · TRIAD (50×25)</b> — Three-lane tactical arena with 2 Patrollers, 2 Flankers, amber planned A* <code>PATHS</code>, and live <code>ELEVATED</code> threat meter.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/replay.png" alt="Interactive Replay Timeline Scrubber" width="100%">
      <br><sub><b>Interactive Replay Scrubber (<code>P</code>)</b> — Step frame-by-frame (<code>←</code>/<code>→</code>), jump (<code>Home</code>/<code>End</code>), or play/pause recorded rounds with ghost operative &amp; guard markers.</sub>
    </td>
  </tr>
</table>

---

## ✨ Key Highlights

| Pillar | What's Built |
| :--- | :--- |
| **🧠 Persistent Adaptive AI** | Decaying visit-count `Tracker` + Laplace-smoothed `ZoneModel` (first-order Markov chain) that persist across rounds while enemy spawns reset deterministically per round. |
| **🧭 Hand-Written Pathfinding** | From-scratch **BFS**, **Dijkstra**, and **cost-weighted A\*** (`ai/pathing.py`) with flattened `StepCostMap` caching, admissible scaled Manhattan heuristic ($h = \text{Manhattan} \times c_{\min}$), and single-pass `distance_map` BFS. |
| **👁️ Tactical Enemy State Machine** | Two distinct archetypes (**Patroller** & **Flanker**) operating across `PATROL`, `FLANK`, and `CHASE` states with **Bresenham Line-of-Sight** wall occlusion, reaction delay, and periodic chase replanning. |
| **🗺️ 4 Procedural Sector Archetypes** | Seeded generators (**01 BLACKOUT** Rooms & Corridors, **02 HOLLOW** Cellular Cave, **03 LABYRINTH** Loop Maze, **04 TRIAD** Three-Lane) validating $\ge 3$ distinct `S → V → E` routes ($<40\%$ overlap), chokepoints, and dead-ends below $4\%$. |
| **📊 Scientific Evaluation Harness** | 9 automated player bots (`sim/bots.py`), multi-seed batch runner (`sim/run_batch.py`), statistical 95% CI plots, and a dedicated pathfinding benchmark suite (`sim/benchmark_pathfinding.py`). |

---

## 🧠 How the Adaptive AI Works

Every turn closes a four-stage learning loop connecting hand-written graph search to online probabilistic modeling:

```mermaid
flowchart LR
    A["1. OBSERVE<br/>Log player tile &amp; route zone"] --> B["2. MODEL<br/>Decay Tracker counts &amp;<br/>update Markov ZoneModel"]
    B --> C["3. REWEIGHT<br/>Build cached StepCostMap<br/>cost = max(0.1, 1 - α·p̂)"]
    C --> D["4. ACT<br/>Patrollers sample hot waypoints;<br/>Flankers ambush hot chokepoints"]
    D -. "Next turn / Persists across rounds" .-> A
```

### Enemy State Machine

```mermaid
stateDiagram-v2
    [*] --> PATROL: Patroller Spawn
    [*] --> FLANK: Flanker Spawn

    PATROL --> CHASE: Player inside Bresenham LOS<br/>(dist ≤ sight_radius)
    CHASE --> PATROL: Line-of-sight lost<br/>(Patroller)

    FLANK --> CHASE: Player inside Bresenham LOS<br/>(dist ≤ sight_radius)
    CHASE --> FLANK: Line-of-sight lost<br/>(Flanker)

    state CHASE {
        [*] --> ReactionDelay: Wait reaction_delay (1 turn)
        ReactionDelay --> ReplanAStar: Replan every 3 turns<br/>with shared StepCostMap
        ReplanAStar --> StepTowardPlayer: Advance 1 tile
    }
```

<details>
<summary><b>🔬 Deep Dive: Learning Equations, Cost Maps &amp; Pathfinding Optimizations</b></summary>

1. **Decaying Visit Tracker (`ai/learning.py`)**
   - Every turn, `Tracker.record(pos)` increments the visit count for the player's tile and bumps `tracker.version` for zero-stale caching.
   - Every `decay_interval` turns (4–5 turns depending on level), all visit counts multiply by `decay_rate` (0.90–0.95), pruning values $\le 0.01$ so stale habits naturally fade.
   - Normalizes into a probability distribution $p(x, y) = \frac{c(x, y)}{\sum c}$.

2. **First-Order Markov Zone Model (`ai/learning.py`)**
   - Maps every walkable tile to its closest validated route zone (`route_0`, `route_1`, `route_2` or legacy `west`/`middle`/`east`).
   - Records transitions $z_t \to z_{t+1}$ and computes smoothed next-zone probabilities with Laplace smoothing ($\alpha = 1.0$):
     $$P(z_{\text{next}} \mid z_{\text{curr}}) = \frac{\text{count}(z_{\text{curr}} \to z_{\text{next}}) + 1}{\sum_{z'} \text{count}(z_{\text{curr}} \to z') + |Z|}$$

3. **Adaptive Cost Map (`ai/costs.py`)**
   - Probabilities are normalized against the hottest tile ($\hat{p} = p / p_{\max} \in [0, 1]$) and converted into step-cost discounts:
     $$\Delta c(x, y) = \max\big(c_{\min} - 1.0,\; -\alpha \cdot \hat{p}(x, y)\big), \quad c_{\min} = 0.1$$
   - Higher player visit frequency produces cheaper traversal cost ($1.0 + \Delta c \in [0.1, 1.0]$), naturally pulling A\* routes through high-traffic corridors.
   - `get_step_costs()` caches one flattened `StepCostMap` per `(grid, tracker.version, alpha)` and shares it across all enemies on that turn.

4. **Admissible Cost-Weighted A\* (`ai/pathing.py`)**
   - Because learned discounts lower tile step costs below $1.0$, raw Manhattan distance would overestimate remaining cost and break optimality.
   - Our A\* scales the heuristic by the minimum tile step cost on the board:
     $$h(n, g) = \text{Manhattan}(n, g) \times c_{\min,\text{board}}$$
   - This guarantees **admissibility and consistency**, ensuring A\* always matches Dijkstra's exact optimal path cost while exploring fewer nodes.

5. **Symmetric Capture & Isolated RNG (`game/engine.py`, `game/enemy_rng.py`)**
   - Capture triggers cleanly on all three collision cases: player steps onto enemy, enemy steps onto player, or both swap adjacent tiles on the same turn.
   - Every enemy owns a deterministic `random.Random` stream keyed by `(level_seed, round_number, role, index)`—guaranteeing 100% reproducible simulations regardless of global RNG state.

</details>

<details>
<summary><b>👾 Enemy Roles Compared: Patroller vs. Flanker</b></summary>

| Trait | 🛡️ Patroller (`P`) | 🗡️ Flanker (`F`) |
| :--- | :--- | :--- |
| **Default State** | `PATROL` (crimson-rose marker) | `FLANK` (amber marker) |
| **How It Adapts** | Samples next route waypoint weighted by `prob(wp) × 1 / (1 + 0.1 · dist)` and walks via cost-weighted A\*. | Sums tracker heat per route zone, scores chokepoints by `prob(tile) - 0.01 · dist_to_exit`, and waits in ambush. |
| **Chase Trigger** | Enters `CHASE` (bright red `C` / `!`) when player is within Manhattan `sight_radius` AND unobstructed by walls (Bresenham LOS). | Stays in ambush until gaining direct Bresenham LOS on the player, then switches to `CHASE`. |
| **Reaction & Replan** | 1-turn reaction delay upon spotting; replans A\* chase path every 3 turns. | 1-turn reaction delay upon spotting; replans A\* chase path every 3 turns; returns to `FLANK` if sight breaks. |

</details>

---

## 🗺️ Procedural Sectors & Difficulty Scaling

Each sector is generated procedurally from a seed, validated for **3 distinct `S → V → E` routes ($<40\%$ pairwise overlap)** and **$\ge 2$ chokepoints**, and iteratively pruned until dead-ends drop below **4%**.

| Sector | Archetype | Grid Size | Generation Method | Enemies | Sight Radius | Cost Weight ($\alpha$) | Decay Rate / Interval | Max Turns |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **01 BLACKOUT** | `rooms_and_corridors` | `30 × 15` | Non-overlapping rooms + MST & loop corridors | 1 Patroller | 3 tiles | `1.50` | `0.95` / 5 turns | 500 |
| **02 HOLLOW** | `cave` | `36 × 18` | 5-step Cellular Automata (largest component) | 3 Patrollers, 1 Flanker | 8 tiles | `2.00` | `0.92` / 5 turns | 600 |
| **03 LABYRINTH** | `loop_maze` | `43 × 21` | Randomized Kruskal maze + 25% wall removal | 3 Patrollers, 2 Flankers | 9 tiles | `2.50` | `0.90` / 4 turns | 800 |
| **04 TRIAD** | `three_lane` | `50 × 25` | 3 parallel lanes + 5–8 horizontal & diagonal links | 2 Patrollers, 2 Flankers | 7 tiles | `2.25` | `0.93` / 5 turns | 600 |

---

## 🎮 Controls & Overlays

### Play Modes (Selectable in Pygame Start Menu or via CLI)
- **I Play (Human Mode):** Play manually across rounds while watching the guards adapt to your habits.
- **Bot: Fixed Route (`FixedRouteBot`):** Repeats the same validated route every round so you can watch enemy heatmaps and capture rates climb rapidly.
- **Bot: Rotating Route (`RotatingBot`):** Switches to a new route every 3 rounds to test how fast the decay factor adapts to shifting tactics.

<details open>
<summary><b>⌨️ Complete Controls Cheat Sheet (3D Web App · Pygame GUI · Terminal)</b></summary>

| Context | Key(s) / Mouse | Action |
| :--- | :--- | :--- |
| **3D Web Camera & Mouse** | `Click adjacent tile` | Move directly on the 3D isometric floor (lime hover outline) |
| | `Click & Drag` / `Scroll` / `C` | Pan camera, zoom (`0.55× – 2.0×`), and re-center on operative |
| **Start Menu** | `Click sector chip` / `↑` `↓` (`W` `S`) | Select Sector (`01 BLACKOUT` – `04 TRIAD`) |
| | `Click MODE` / `←` `→` / `Tab` *(Pygame)* | Switch Human / `FixedRouteBot` / `RotatingBot` or adjust demo rounds (`5–50`) |
| | `START MISSION` / `Enter` | Launch selected sector & mode |
| **Active Gameplay** | `W` `A` `S` `D` or Arrow Keys | Move 1 tile (cardinal directions) |
| | `Space` or Sidebar `WAIT` | Wait 1 turn in place (guards still advance) |
| | Sidebar D-Pad (`← ↑ ↓ →`) | Click to move 1 tile in Web App or Pygame GUI |
| | `F1` / `O` *(Pygame)* or Top Nav | Open **Field Guide** / **Settings** modal |
| | `R` | Start next round immediately (**keeps learned AI memory**) |
| | `Enter` *(round end)* or `NEXT ROUND` | Advance to next round (learning persists) |
| | `Esc` *(gameplay)* / `M` *(Pygame round end)* | Return to Start Menu (or close open modal) |
| **Visual Overlays** | `V` or `VISION` pill | Toggle **Guard Vision Cones** (on by default) |
| | `H` or `MAP` pill | Toggle **Learned Probability Heatmap** |
| | `E` or `PATHS` pill | Toggle **Enemy Planned A\* Paths** |
| | `P` *(Pygame)* | Open / close **Interactive Replay Timeline Scrubber** for latest round |
| | `G` *(Pygame)* | Toggle **Results View** |
| **Replay Scrubber *(Pygame)*** | `P` *(human)* / `Space` *(demo)* | Play / Pause replay |
| | `←` / `→` | Step backward / forward 1 turn |
| | `Home` / `End` | Jump to first / last frame |
| | `Esc` | Exit replay overlay |
| **Bot Demo Mode *(Pygame)*** | `Space` | Pause / Resume bot playback |
| | `[` / `]` | Decrease / Increase tick speed (`2x – 20x` turns/sec) |
| | `B` | Switch live between `FixedRouteBot` and `RotatingBot` |
| | `R` *(summary screen)* | Re-run demo |
| | `Esc` | Return to Start Menu |
| **Audio** | `M` or Top-Right `MUSIC` pill | Toggle background music (Web Audio synth in Web App; `.ogg` in Pygame) |
| | `-` / `+` (`=`) *(Pygame)* | Adjust music volume in 10% steps |
| **Exit** | `Q` *(Pygame / Terminal)* | Quit application |

</details>

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/U1mar/Adaptive_Enemies.git
cd Adaptive_Enemies
```

### 2. Launch the 3D Isometric Web App *(Zero Extra Installs!)*

Requires only **Python 3.10+** — no `pip install`, no Node.js, no bundler:

```bash
# Starts localhost server and automatically opens http://127.0.0.1:8000
python web_server.py

# Optional flags: custom port or disable auto-opening the browser
python web_server.py --port 8080 --no-browser
```

### 3. Install Optional Dependencies *(Pygame GUI, Terminal, Analytics & Tests)*

```bash
pip install pygame numpy matplotlib scipy networkx rich readchar pytest
```

> [!NOTE]
> Procedural sound effects (`gui/theme.py`) work out of the box with Pygame, and the looping soundtrack (`assets/audio/dungeon_theme.ogg`) loads automatically if present and degrades gracefully to silent mode otherwise.

### 4. Launch Pygame GUI, Bot Demo, or Terminal Mode

```bash
# 🎮 Launch the redesigned Tactical Pygame GUI (Start Menu, maps, SFX, music, bot demo)
python main.py --gui

# Launch directly into a specific sector and deterministic seed
python main.py --gui --level 3 --seed 42

# Watch the AI adapt live in Bot Demo Mode (FixedRouteBot or RotatingBot)
python main.py --gui --demo fixed --level 1 --rounds 15 --speed 8
python main.py --gui --demo rotating --level 4 --rounds 15 --speed 10

# ⌨️ Launch Terminal / CLI mode (ANSI map + side HUD)
python main.py
```

<details>
<summary><b>⚙️ All CLI Flags (<code>web_server.py</code> &amp; <code>main.py</code>)</b></summary>

**3D Web Server (`web_server.py`)**

| Flag | Default | Description |
| :--- | :---: | :--- |
| `--port <int>` | `8000` | Localhost HTTP port (`127.0.0.1`) |
| `--no-browser` | `False` | Start the server without automatically opening a browser tab |

**Pygame GUI & Terminal (`main.py`)**

| Flag | Default | Description |
| :--- | :---: | :--- |
| `--gui` | `False` | Launch the Pygame graphical interface instead of terminal mode |
| `--level <1-4>` | `1` | Initial sector (`1`: BLACKOUT, `2`: HOLLOW, `3`: LABYRINTH, `4`: TRIAD) |
| `--seed <int>` | Random | Fixed RNG seed for reproducible map layouts and enemy spawns |
| `--demo {fixed,rotating}` | `None` | Start GUI directly in automated bot demo mode |
| `--rounds <5-50>` | `15` | Number of rounds to run in bot demo mode |
| `--speed <2-20>` | `8` | Bot demo simulation speed in turns per second |
| `--seconds <float>` | `None` | Auto-exit timer (useful for headless CI runs or automated captures) |
| `--screenshot <path>` | `None` | Save a PNG screenshot upon auto-exit |

</details>

---

## 🤖 Evaluation Bots & Batch Experiments

The simulation harness (`sim/bots.py` + `sim/run_batch.py`) evaluates adaptive enemy learning against **9 distinct automated player policies** across all 4 procedural archetypes:

<details>
<summary><b>📋 View All 9 Automated Player Bots</b></summary>

| Bot | Strategy | What It Tests |
| :--- | :--- | :--- |
| **`FixedRouteBot`** | Always takes the rightmost corridor / same route every round | Baseline learning speed against pure habit |
| **`SwitchingBot`** | Rotates corridors every 3 rounds | Adaptation speed when habits shift abruptly |
| **`RandomBot`** | Picks a random walkable neighbor every turn | Unpredictable random-walk baseline |
| **`AdaptiveBot`** | Heads to goal via A\* while avoiding enemies within radius 5 | Evasive player counter-play |
| **`HabitBot`** | Uses one preferred route 85% of rounds, deviates 15% (+ 5% pause/sidestep noise) | Realistic human-like habitual play |
| **`RotatingBot`** | Cycles through all validated level routes every 3 rounds in a shuffled order | Periodic route-switching adaptation |
| **`RandomRouteBot`** | Picks a fresh validated `S → V → E` route every round | High-entropy route selection |
| **`CounterBot`** | Selects the route used *least* in the last 5 rounds | Anti-tracker counter-strategy |
| **`ExplorerBot`** | Visits 1–2 random waypoints before heading to Vault and Exit | Non-direct exploratory movement |

</details>

---

## 📊 Benchmarks & Evaluation

### Running Experiments & Tests

```bash
# Run full batch evaluation (generates results/results.csv + plots)
python sim/run_batch.py --seeds 3 --rounds 20

# Benchmark hand-written BFS vs. Dijkstra vs. A* (map sizes & real game levels)
python sim/benchmark_pathfinding.py
python sim/benchmark_pathfinding.py --levels

# Run the unit test suite
python -m pytest tests/ -v
```

### Visual Evaluation Results

Latest batch run across **4 archetypes × 9 bots × 3 seeds × 20 rounds = 2,160 simulated rounds** (`results/results.csv`):

<table>
  <tr>
    <td align="center" width="50%">
      <img src="results/capture_rate.png" alt="Capture Rate by Archetype and Bot" width="100%">
      <br><sub><b>Capture Rate with 95% CI</b> — Per-round capture curves faceted across all 4 dungeon archetypes and 9 bot policies.</sub>
    </td>
    <td align="center" width="50%">
      <img src="results/prediction_accuracy.png" alt="Markov Route Prediction Accuracy" width="100%">
      <br><sub><b>Markov Route Prediction Accuracy</b> — Online next-zone prediction accuracy of the <code>ZoneModel</code> over 20 rounds.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="results/pathfinding_comparison.png" alt="BFS vs Dijkstra vs A* Nodes Explored" width="100%">
      <br><sub><b>Pathfinding Scaling Comparison</b> — Hand-written BFS, Dijkstra, and A* node expansion benchmark across grid sizes.</sub>
    </td>
    <td align="center" width="50%">
      <img src="results/tracker_heatmap.png" alt="Tracker Visit Probability Heatmap" width="100%">
      <br><sub><b>Learned Tracker Heatmap</b> — Spatial visit-probability concentration after 30 rounds of habitual bot traversal.</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>📈 Batch Summary Table (2,160 Rounds in <code>results/results.csv</code>)</b></summary>

| Sector / Archetype | Total Rounds | Captured | Escaped | Timeout |
| :--- | :---: | :---: | :---: | :---: |
| `rooms_and_corridors` *(01 BLACKOUT)* | 540 | 397 | 121 | 22 |
| `cave` *(02 HOLLOW)* | 540 | 540 | 0 | 0 |
| `loop_maze` *(03 LABYRINTH)* | 540 | 538 | 0 | 2 |
| `three_lane` *(04 TRIAD)* | 540 | 535 | 3 | 2 |

</details>

---

## 📁 Project Architecture

```text
Adaptive_Enemies/
├── main.py                        # Entry point (CLI flags, Terminal mode, Pygame GUI launcher)
├── web_server.py                  # Localhost HTTP backend + REST API for the 3D Web App
│
├── web/
│   └── index.html                 # Self-contained 3D isometric SNEAKOUT web client + Web Audio synth
│
├── gui/                           # Tactical Pygame GUI package
│   ├── app.py                     # Main loop, SNEAKOUT menu, mission sidebar, modals, input
│   ├── theme.py                   # Fonts, procedural SFX, isometric preview, key/exit icons, mini-map
│   ├── constants.py               # Tactical dark palette, sector metadata, layout & audio settings
│   ├── tiles.py                   # Dynamic tile sizing & optional Dungeon Crawl sprite loader
│   ├── panel.py                   # Side HUD plugin renderer
│   ├── heatmap.py                 # Translucent probability heatmap renderer + legend
│   ├── enemy_overlay.py           # Vision cones & planned A* path overlays
│   ├── replay.py                  # Ghost-entity replay overlay & timeline scrubber
│   ├── demo.py                    # BotDriver & Demo Summary analytics card
│   └── audio.py                   # Looping OGG music player with fade-out & silent fallback
│
├── game/                          # Core game engine & level generation
│   ├── engine.py                  # Game loop, symmetric capture, spawn placement, learning persistence
│   ├── grid.py                    # 2D Grid graph, route-based zone_of(), BFS path_distance
│   ├── levels.py                  # 4 procedural generators, route validation, dead-end pruning
│   ├── enemy.py                   # Patroller & Flanker FSMs + Bresenham line-of-sight
│   ├── enemy_rng.py               # Deterministic per-enemy isolated RNG streams
│   ├── constants.py               # Tunable constants (MIN_STEP_COST, SIGHT_RADIUS, REPLAN_INTERVAL)
│   ├── replay.py                  # RoundRecorder, ReplayStore, ReplayPlayer frame capture
│   └── ui.py                      # ANSI terminal renderer & aligned level selection table
│
├── ai/                            # Learning & pathfinding algorithms
│   ├── pathing.py                 # Hand-written BFS, Dijkstra, A*, StepCostMap, distance_map
│   ├── learning.py                # Decaying visit Tracker & Laplace-smoothed Markov ZoneModel
│   └── costs.py                   # Adaptive cost maps, cached get_step_costs(), flank target scoring
│
├── sim/                           # Evaluation & benchmarking harness
│   ├── bots.py                    # 9 automated player bot policies
│   ├── run_batch.py               # Multi-seed batch evaluation & plotting harness
│   ├── plots.py                   # Statistical 95% CI plotting
│   └── benchmark_pathfinding.py   # BFS vs. Dijkstra vs. A* nodes-explored & runtime benchmark
│
├── scripts/                       # Dev helpers (screenshot captures, level writers, previews)
├── assets/                        # Optional CC0 Dungeon Crawl tileset + dungeon_theme.ogg
├── docs/screens/                  # 3D Web App, Pygame GUI, sector, demo & replay screenshots
├── results/                       # Batch CSV metrics & generated evaluation plots
└── tests/                         # Automated unit & visual tests (bots, enemy, engine, GUI, audio, demo)
```

<details>
<summary><b>🧱 Core Data Structures &amp; Algorithms Showcase</b></summary>

| Game System | Data Structure / Algorithm | Implementation |
| :--- | :--- | :--- |
| Dungeon Map | 2D Grid Graph + Wall Hash Set | `game/grid.py` |
| Unweighted Distances | Single-Source Breadth-First Search (`deque`) | `ai/pathing.py` (`distance_map`) |
| Weighted Shortest Paths | Dijkstra &amp; Cost-Scaled A\* (`heapq` binary heap) | `ai/pathing.py` |
| Step-Cost Lookup | Flattened 1D `bytearray` + `list[float]` cache | `ai/pathing.py` (`StepCostMap`), `ai/costs.py` |
| Maze Generation | Randomized Kruskal's Algorithm (Union-Find w/ path compression) | `game/levels.py` |
| Cave Generation | 5-Iteration Cellular Automata + BFS Connected Components | `game/levels.py` |
| Visit Memory | Decaying Hash Map (`dict`) + Bounded `deque` History | `ai/learning.py` (`Tracker`) |
| Route Prediction | First-Order Markov Chain Transition Matrix + Laplace Smoothing | `ai/learning.py` (`ZoneModel`) |
| Guard Vision | Bresenham's Line Algorithm / DDA Raycasting | `game/enemy.py`, `web_server.py` |

</details>

---

## 🧪 Testing

The repository includes automated tests across `tests/` covering pathfinding optimality, deterministic per-enemy RNG, Bresenham LOS, symmetric capture, bot policies, terminal alignment, headless Pygame rendering, audio graceful degradation, and demo-mode summaries:

```bash
python -m pytest tests/ -q
```

---

## 👥 Team

Built by a 3-member Computer Science team as a 3rd-Semester Data Structures & Algorithms group project:

<table>
  <tr>
    <td align="center" width="33%">
      <a href="https://github.com/U1mar">
        <img src="https://github.com/U1mar.png?size=100" width="84" style="border-radius: 50%;" alt="U1mar"><br>
        <sub><b>U1mar</b></sub>
      </a>
      <br><code>@U1mar</code>
      <br><sub>Game Engine · Procedural Levels · 3D Web App &amp; SNEAKOUT Pygame GUI, Menu, Audio &amp; Bot Demo · Terminal UI</sub>
    </td>
    <td align="center" width="33%">
      <a href="https://github.com/ZealZain">
        <img src="https://github.com/ZealZain.png?size=100" width="84" style="border-radius: 50%;" alt="ZealZain"><br>
        <sub><b>ZealZain</b></sub>
      </a>
      <br><code>@ZealZain</code>
      <br><sub>Admissible A* &amp; StepCostMap · Per-Enemy RNG · Enemy Overlays · Round Replay · Benchmarks</sub>
    </td>
    <td align="center" width="33%">
      <a href="https://github.com/maaz10415">
        <img src="https://github.com/maaz10415.png?size=100" width="84" style="border-radius: 50%;" alt="Muhammad Maaz"><br>
        <sub><b>Muhammad Maaz</b></sub>
      </a>
      <br><code>@maaz10415</code>
      <br><sub>Route-Based Flank Targets · Adaptive Difficulty &amp; Reaction Tuning · Batch Experiments &amp; Plots</sub>
    </td>
  </tr>
</table>

---

## 🎨 Credits & License

- **Repository:** [github.com/U1mar/Adaptive_Enemies](https://github.com/U1mar/Adaptive_Enemies)
- **Audio:** Procedural Web Audio & Pygame WAV synthesis plus looping soundtrack (`assets/audio/dungeon_theme.ogg`) via `pygame.mixer`.
- **Optional Sprites:** [Dungeon Crawl Stone Soup](https://github.com/crawl/crawl) public-domain / CC0 32×32 tileset (`assets/dc/`).

<div align="center">
  <br>
  <sub>Built with Python, HTML5 Canvas, Pygame, and from-scratch graph algorithms by <a href="https://github.com/U1mar">@U1mar</a>, <a href="https://github.com/ZealZain">@ZealZain</a>, and <a href="https://github.com/maaz10415">@maaz10415</a>. 🔺</sub>
</div>
