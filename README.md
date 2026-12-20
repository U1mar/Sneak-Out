<div align="center">

# ⚔️ Adaptive Enemies

### *The route you repeat becomes the route they guard.*

A turn-based stealth dungeon roguelike where enemies **observe your movement habits**, **model your corridor transitions with Markov chains**, and **reweight A\* pathfinding costs in real time** to intercept you across rounds.

<p>
  <a href="https://github.com/U1mar/Adaptive_Enemies"><img src="https://img.shields.io/badge/GitHub-U1mar%2FAdaptive__Enemies-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Repository"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Pygame-2.6%2B-00C853?style=for-the-badge&logo=python&logoColor=white" alt="Pygame">
  <img src="https://img.shields.io/badge/DSA-BFS%20%C2%B7%20Dijkstra%20%C2%B7%20A*-FF6F00?style=for-the-badge" alt="Hand-Written Pathfinding">
  <img src="https://img.shields.io/badge/AI-Markov%20Chain%20%2B%20Heatmap-9C27B0?style=for-the-badge" alt="Adaptive AI">
  <img src="https://img.shields.io/badge/Levels-4%20Procedural%20Archetypes-00ACC1?style=for-the-badge" alt="4 Procedural Levels">
  <img src="https://img.shields.io/badge/Tests-272%20Passing-2ECC71?style=for-the-badge&logo=pytest&logoColor=white" alt="272 Unit Tests">
</p>

<p>
  <a href="#-gameplay-gallery">Gameplay Gallery</a> •
  <a href="#-how-the-adaptive-ai-works">How It Learns</a> •
  <a href="#-procedural-levels--difficulty-scaling">Levels</a> •
  <a href="#-controls--overlays">Controls</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-benchmarks--evaluation">Benchmarks</a> •
  <a href="#-project-architecture">Architecture</a> •
  <a href="#-team">Team</a>
</p>

<br>

<img src="docs/screens/demo_running.png" alt="Adaptive Enemies Live Gameplay with Heatmap and Markov Bars" width="95%">

*Live Pygame GUI showing dungeon pixel-art tiles, probability heatmap overlay, Markov route prediction bars, enemy status, demo tracker, and background audio controls.*

</div>

---

## 🎯 Overview

Static stealth AI is predictable: once you memorize a guard's patrol loop, you can exploit it forever. **Adaptive Enemies** flips the script.

Your mission in every round is simple:
1. Spawn at **Start (`S`)** and infiltrate the dungeon unseen.
2. Steal the key from the **Vault (`V`)**.
3. Reach the **Exit (`E`)** without getting caught.

The twist? **Enemy memory survives round resets.** Every tile you step on heats up a decaying visit-probability map, and every route switch updates a first-order Markov chain. Repeat your favorite lane and **Patrollers** bias their waypoints toward it while **Flankers** lock down chokepoints ahead of your escape path.

> [!TIP]
> **Master the Bait & Switch:** Commit to one corridor in early rounds to pull enemy probability heat and Flankers toward that side of the dungeon—then pivot to an alternate route to slip past their ambush!

---

## ✨ Key Highlights

| Pillar | What's Built |
| :--- | :--- |
| **🧠 Persistent Adaptive AI** | Decaying visit-count `Tracker` + Laplace-smoothed `ZoneModel` (first-order Markov chain) that persist across rounds while enemy spawns reset deterministically per round. |
| **🧭 Hand-Written Pathfinding** | From-scratch **BFS**, **Dijkstra**, and **cost-weighted A\*** (`ai/pathing.py`) with flattened `StepCostMap` caching, admissible scaled Manhattan heuristic ($h = \text{Manhattan} \times c_{\min}$), and single-pass `distance_map` BFS. |
| **👁️ Tactical Enemy State Machine** | Two distinct archetypes (**Patroller** & **Flanker**) operating across `PATROL`, `FLANK`, and `CHASE` states with **Bresenham Line-of-Sight** wall occlusion, reaction delay, and periodic chase replanning. |
| **🗺️ 4 Procedural Dungeon Archetypes** | Seeded generators (*Rooms & Corridors*, *Cellular Cave*, *Loop Maze*, *Three-Lane*) that validate $\ge 3$ distinct `S → V → E` routes ($<40\%$ overlap), identify chokepoints, and prune dead-ends below $4\%$. |
| **🎨 Rich Pygame GUI + Terminal Mode** | Dungeon Crawl pixel-art sprites, glowing objectives, dark vignette, live **Heatmap (`H`)**, **Enemy A\* Paths (`E`)**, **Vision Cones (`V`)**, **Replay Scrubber (`P`)**, **Live Bot Demo Mode**, and looping `.ogg` background audio. |
| **📊 Scientific Evaluation Harness** | 9 automated player bots (`sim/bots.py`), multi-seed batch runner (`sim/run_batch.py`), statistical 95% CI plots, and a dedicated pathfinding benchmark suite (`sim/benchmark_pathfinding.py`). |

---

## 🖼️ Gameplay Gallery

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/demo_running.png" alt="Live Bot Demo with Heatmap and Markov Predictions" width="100%">
      <br><sub><b>Live Bot Demo &amp; Probability Heatmap</b> — Purple-to-yellow heat trail, live Markov route probabilities, and per-round outcome tracker.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/demo_summary.png" alt="Bot Demo Summary Screen" width="100%">
      <br><sub><b>End-of-Demo Analytics Card</b> — Per-round capture vs. escape bar chart, total capture rate, and instant replay/restart options.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/level1.png" alt="Level 1 Rooms and Corridors" width="100%">
      <br><sub><b>Level 1 · Rooms &amp; Corridors (30×15)</b> — Connected dungeon chambers with glowing Start, Vault, Exit, and patrolling guard.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/level2.png" alt="Level 2 Cellular Automata Cave" width="100%">
      <br><sub><b>Level 2 · Cellular Cave (36×18)</b> — Organic cavern geometry with 3 Patrollers, 1 Flanker, and live Bresenham vision cones.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screens/level3.png" alt="Level 3 Loop Maze" width="100%">
      <br><sub><b>Level 3 · Loop Maze (43×21)</b> — Randomized Kruskal maze with 25% wall removal for tactical loops and tight line-of-sight ambushes.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screens/level4.png" alt="Level 4 Three-Lane Dungeon" width="100%">
      <br><sub><b>Level 4 · Three-Lane (50×25)</b> — Classic three-corridor arena with horizontal cross-links, 2 Patrollers, and 2 Flankers.</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>🎬 View Start Menu &amp; Interactive Replay Screenshots</b></summary>
<br>
<table>
  <tr>
    <td align="center" width="42%">
      <img src="docs/screens/start_menu.png" alt="Pygame Start Menu" width="100%">
      <br><sub><b>Start Menu</b> — Pick any of the 4 archetypes, switch between Human / Fixed / Rotating Bot modes, set demo rounds, and toggle audio.</sub>
    </td>
    <td align="center" width="58%">
      <img src="docs/screens/replay.png" alt="Replay Overlay with Timeline Scrubber" width="100%">
      <br><sub><b>Replay Scrubber (`P`)</b> — Step frame-by-frame (`←`/`→`), jump (`Home`/`End`), or play/pause recorded rounds with ghost player &amp; guard state markers (`P`/`C`/`F`).</sub>
    </td>
  </tr>
</table>
</details>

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

| Trait | 🛡️ Patroller (`PAT`) | 🗡️ Flanker (`FLA`) |
| :--- | :--- | :--- |
| **Default State** | `PATROL` (teal glow) | `FLANK` (amber glow) |
| **How It Adapts** | Samples next route waypoint weighted by `prob(wp) × 1 / (1 + 0.1 · dist)` and walks via cost-weighted A\*. | Sums tracker heat per route zone, scores chokepoints by `prob(tile) - 0.01 · dist_to_exit`, and waits in ambush. |
| **Chase Trigger** | Enters `CHASE` (red glow) when player is within Manhattan `sight_radius` AND unobstructed by walls (Bresenham LOS). | Stays in ambush until gaining direct Bresenham LOS on the player, then switches to `CHASE`. |
| **Reaction & Replan** | 1-turn reaction delay upon spotting; replans A\* chase path every 3 turns. | 1-turn reaction delay upon spotting; replans A\* chase path every 3 turns; returns to `FLANK` if sight breaks. |

</details>

---

## 🗺️ Procedural Levels & Difficulty Scaling

Each level is generated procedurally from a seed, validated for **3 distinct `S → V → E` routes ($<40\%$ pairwise overlap)** and **$\ge 2$ chokepoints**, and iteratively pruned until dead-ends drop below **4%**.

| Level | Archetype | Grid Size | Generation Method | Enemies | Sight Radius | Cost Weight ($\alpha$) | Decay Rate / Interval | Max Turns |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **1** | `rooms_and_corridors` | `30 × 15` | Non-overlapping rooms + MST & loop corridors | 1 Patroller | 3 tiles | `1.50` | `0.95` / 5 turns | 500 |
| **2** | `cave` | `36 × 18` | 5-step Cellular Automata (largest component) | 3 Patrollers, 1 Flanker | 8 tiles | `2.00` | `0.92` / 5 turns | 600 |
| **3** | `loop_maze` | `43 × 21` | Randomized Kruskal maze + 25% wall removal | 3 Patrollers, 2 Flankers | 9 tiles | `2.50` | `0.90` / 4 turns | 800 |
| **4** | `three_lane` | `50 × 25` | 3 parallel lanes + 5–8 horizontal & diagonal links | 2 Patrollers, 2 Flankers | 7 tiles | `2.25` | `0.93` / 5 turns | 600 |

---

## 🎮 Controls & Overlays

### Play Modes (Selectable from Start Menu or CLI)
- **I Play (Human Mode):** Play manually across rounds while watching the AI adapt to your habits.
- **Bot: Fixed Route (`FixedRouteBot`):** Repeats the same validated route every round so you can watch enemy heatmaps and capture rates climb rapidly.
- **Bot: Rotating Route (`RotatingBot`):** Switches to a new route every 3 rounds to test how fast the decay factor adapts to shifting tactics.

<details open>
<summary><b>⌨️ Complete Keyboard Controls Cheat Sheet</b></summary>

| Context | Key(s) | Action |
| :--- | :--- | :--- |
| **Start Menu** | `↑` / `↓` or `W` / `S` | Navigate levels, play mode, and demo rounds |
| | `←` / `→` or `A` / `D` / `Tab` | Switch play mode or adjust demo rounds (`5–50`) |
| | `Enter` | Launch selected level & mode |
| **Human Gameplay** | `W` `A` `S` `D` or Arrow Keys | Move 1 tile (cardinal directions) |
| | `Space` | Wait 1 turn in place |
| | `R` | Restart round (keeps learned AI memory!) |
| | `Enter` *(round end)* | Start next round (learning persists) |
| | `M` *(round end)* | Return to Start Menu |
| **Visual Overlays** | `H` | Toggle **Probability Heatmap** (purple → magenta → orange → yellow) |
| | `E` | Toggle **Enemy Planned A\* Paths** |
| | `V` | Toggle **Enemy Vision Cones** (on by default) |
| | `P` | Open / close **Replay Timeline Scrubber** for latest round |
| | `G` | Toggle **Results View** |
| **Replay Scrubber** | `P` *(human)* / `Space` *(demo)* | Play / Pause replay |
| | `←` / `→` | Step backward / forward 1 turn |
| | `Home` / `End` | Jump to first / last frame |
| | `Esc` | Exit replay overlay |
| **Bot Demo Mode** | `Space` | Pause / Resume bot playback |
| | `[` / `]` | Decrease / Increase tick speed (`2x – 20x` turns/sec) |
| | `B` | Switch live between `FixedRouteBot` and `RotatingBot` |
| | `R` *(summary screen)* | Re-run demo |
| | `Esc` | Return to Start Menu |
| **Audio (Global)** | `M` *(menu / gameplay)* | Mute / Unmute dungeon music (`assets/audio/dungeon_theme.ogg`) |
| | `-` / `+` (`=`) | Adjust music volume in 10% steps |
| **Exit** | `Q` or `Esc` | Quit game |

</details>

---

## 🚀 Quick Start

### 1. Prerequisites & Installation

```bash
# Clone the repository
git clone https://github.com/U1mar/Adaptive_Enemies.git
cd Adaptive_Enemies

# Install dependencies (GUI + Terminal + Analytics + Tests)
pip install pygame numpy matplotlib scipy networkx rich readchar pytest
```

> [!NOTE]
> Both sprites (`assets/dc/...`) and background music (`assets/audio/dungeon_theme.ogg`) load automatically if present and degrade gracefully to colored vector shapes / silent mode if omitted.

### 2. Launch the Game

```bash
# Launch the full Pygame GUI (Start Menu, sprites, overlays, music, bot demo)
python main.py --gui

# Launch directly into a specific level and deterministic seed
python main.py --gui --level 3 --seed 42

# Watch the AI adapt live in Bot Demo Mode (FixedRouteBot or RotatingBot)
python main.py --gui --demo fixed --level 1 --rounds 15 --speed 8
python main.py --gui --demo rotating --level 4 --rounds 15 --speed 10

# Launch Terminal / CLI mode (ANSI map + side HUD)
python main.py
```

<details>
<summary><b>⚙️ All CLI Flags (`main.py`)</b></summary>

| Flag | Default | Description |
| :--- | :---: | :--- |
| `--gui` | `False` | Launch the Pygame graphical interface instead of terminal mode |
| `--level <1-4>` | `1` | Initial dungeon level (`1`: Rooms, `2`: Cave, `3`: Maze, `4`: Three-Lane) |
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
python sim/run_batch.py --seeds 3 --rounds 30

# Benchmark hand-written BFS vs. Dijkstra vs. A* (map sizes & real game levels)
python sim/benchmark_pathfinding.py
python sim/benchmark_pathfinding.py --levels

# Run the complete unit test suite (272 tests)
python -m pytest tests/ -v
```

### Visual Evaluation Results

Latest batch run across **4 archetypes × 9 bots × 3 seeds × 30 rounds = 3,240 simulated rounds** (`results/results.csv`):

<table>
  <tr>
    <td align="center" width="50%">
      <img src="results/capture_rate.png" alt="Capture Rate by Archetype and Bot" width="100%">
      <br><sub><b>Capture Rate with 95% CI</b> — Per-round capture curves over 30 rounds faceted across all 4 dungeon archetypes and 9 bot policies.</sub>
    </td>
    <td align="center" width="50%">
      <img src="results/prediction_accuracy.png" alt="Markov Route Prediction Accuracy" width="100%">
      <br><sub><b>Markov Route Prediction Accuracy</b> — Online next-zone prediction accuracy of the `ZoneModel` over 30 rounds.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="results/pathfinding_comparison.png" alt="BFS vs Dijkstra vs A* Nodes Explored and Runtime" width="100%">
      <br><sub><b>Pathfinding Scaling Comparison</b> — Hand-written BFS, Dijkstra, and A\* nodes explored &amp; runtime (ms) across all 4 game levels.</sub>
    </td>
    <td align="center" width="50%">
      <img src="results/tracker_heatmap.png" alt="Tracker Visit Probability Heatmap" width="100%">
      <br><sub><b>Learned Tracker Heatmap</b> — Spatial visit-probability concentration after 30 rounds of habitual bot traversal on Level 1.</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>📈 Batch Summary Table (3,240 Rounds in <code>results/results.csv</code>) &amp; Route Usage Plot</b></summary>

| Level Archetype | Total Rounds | Captured | Escaped | Timeout |
| :--- | :---: | :---: | :---: | :---: |
| `rooms_and_corridors` *(Level 1)* | 810 | 619 | 162 | 29 |
| `cave` *(Level 2)* | 810 | 800 | 10 | 0 |
| `loop_maze` *(Level 3)* | 810 | 801 | 0 | 9 |
| `three_lane` *(Level 4)* | 810 | 802 | 5 | 3 |

<br>
<div align="center">
  <img src="results/route_usage.png" alt="Bot Route Usage Distribution Across Archetypes" width="95%">
  <br><sub><b>Route Usage Distribution</b> — Per-round route proportions across all 4 archetypes for the 5 route-based bots (<code>HabitBot</code>, <code>RotatingBot</code>, <code>RandomRouteBot</code>, <code>CounterBot</code>, <code>ExplorerBot</code>).</sub>
</div>

</details>

---

## 📁 Project Architecture

```text
Adaptive_Enemies/
├── main.py                      # Entry point (CLI flags, Terminal mode, Pygame GUI launcher)
├── README.md                    # Project overview & documentation
│
├── ai/
│   ├── pathing.py               # Hand-written BFS, Dijkstra, A*, StepCostMap, distance_map
│   ├── learning.py              # Decaying visit Tracker & Laplace-smoothed Markov ZoneModel
│   └── costs.py                 # Adaptive cost maps, cached get_step_costs(), flank target scoring
│
├── game/
│   ├── grid.py                  # 2D Grid graph, route-based zone_of(), BFS path_distance
│   ├── constants.py             # Tunable constants (MIN_STEP_COST, SIGHT_RADIUS, REPLAN_INTERVAL)
│   ├── levels.py                # 4 procedural generators, route validation, dead-end pruning
│   ├── engine.py                # Game loop, symmetric capture, spawn placement, learning persistence
│   ├── enemy.py                 # Patroller & Flanker FSMs + Bresenham line-of-sight
│   ├── enemy_rng.py             # Deterministic per-enemy isolated RNG streams
│   ├── replay.py                # RoundRecorder, ReplayStore, ReplayPlayer frame capture
│   └── ui.py                    # ANSI terminal renderer & aligned level selection table
│
├── gui/
│   ├── app.py                   # Pygame main loop, Start Menu, lighting/vignette, plugin orchestrator
│   ├── constants.py             # Palette, heatmap color ramp, layout, audio & demo settings
│   ├── tiles.py                 # Dynamic tile sizing & deterministic Dungeon Crawl sprite loader
│   ├── panel.py                 # Right-hand HUD (turn counter, mini-heatmap, Markov bars, enemies)
│   ├── heatmap.py               # Translucent probability heatmap renderer + legend
│   ├── enemy_overlay.py         # Vision cones & planned A* path overlays
│   ├── replay.py                # Ghost-entity replay overlay & interactive timeline scrubber
│   ├── demo.py                  # BotDriver & Demo Summary analytics card
│   └── audio.py                 # Looping OGG music player with fade-out & silent fallback
│
├── sim/
│   ├── bots.py                  # 9 automated player bot policies (Fixed, Habit, Rotating, Counter, ...)
│   ├── run_batch.py             # Multi-seed batch evaluation & statistical plotting harness
│   ├── benchmark_pathfinding.py # BFS vs. Dijkstra vs. A* nodes-explored & runtime benchmark
│   └── plots.py                 # Standalone analytics plot generator
│
├── scripts/                     # Developer debug, screenshot & preview utilities
├── assets/                      # Optional CC0 Dungeon Crawl tileset + dungeon_theme.ogg
├── docs/                        # Report notes, improvement logs & gameplay screenshots (docs/screens/)
├── results/                     # Batch CSV metrics & generated evaluation plots
└── tests/                       # 272 unit & visual tests (bots, enemy, engine, GUI, audio, demo, pathing)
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
| Guard Vision | Bresenham's Line Algorithm (grid raycasting) | `game/enemy.py` |

</details>

---

## 🧪 Testing

The repository includes **272 automated tests** across `tests/` covering pathfinding optimality, deterministic per-enemy RNG, Bresenham LOS, symmetric capture, bot policies, terminal alignment, headless Pygame rendering, audio graceful degradation, and demo-mode summaries:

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
      <br><sub>Game Engine · Procedural Levels · Pygame GUI, Menu, Audio &amp; Bot Demo · Terminal UI</sub>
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
- **Sprites:** [Dungeon Crawl Stone Soup](https://github.com/crawl/crawl) public-domain / CC0 32×32 tileset (`assets/dc/`).
- **Audio:** Looping dungeon soundtrack (`assets/audio/dungeon_theme.ogg`) via `pygame.mixer`.

<div align="center">
  <br>
  <sub>Built with Python, Pygame, and from-scratch graph algorithms by <a href="https://github.com/U1mar">@U1mar</a>, <a href="https://github.com/ZealZain">@ZealZain</a>, and <a href="https://github.com/maaz10415">@maaz10415</a>. ⚔️</sub>
</div>
