# 🎥 Video Presentation Guide — Adaptive Enemies (5–7 Min Solo)

> **Target Length:** ~6:00 minutes (comfortably inside the 5–7 min window)  
> **Presenter:** 1 person narrating over live screen recording (Game GUI + VS Code + Results plots)

---

## 1. Research Statement (Say this in the first 45 seconds)

> *"Static stealth-game AI becomes predictable once a player learns enemy patrol loops. This project investigates whether lightweight, first-course Data Structures & Algorithms—specifically cost-weighted A\* search combined with a decaying visit-frequency map and a first-order Markov chain—can adapt enemy patrol and ambush behavior across rounds to counter habitual player routes without heavy machine learning."*

---

## 2. Minute-by-Minute Timeline (6:00 Total)

| Time | Section | What to Show on Screen | Key Points to Say |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:45** | **Intro & Research Statement** | Start Menu (`python main.py --gui`) | Introduce *Adaptive Enemies* ("The route you repeat becomes the route they guard"), goal (`Start → Vault → Exit`), and state the **Research Statement**. |
| **0:45 – 2:15** | **Live Gameplay & Adaptation Demo** | Run Bot Demo (`python main.py --gui --demo fixed --level 1 --rounds 10 --speed 10`), toggle **`H`** (Heatmap), **`E`** (Paths), **`V`** (Vision), then **`P`** (Replay) | Show Round 1 vs. later rounds: heatmap turns purple → yellow on repeated tiles, Markov route bars shift, enemies bias toward hot tiles. Pause to scrub a round in **Replay (`P`)**. |
| **2:15 – 3:45** | **Core DSA & Pathfinding** | Open `ai/pathing.py` & `game/levels.py` in VS Code | Explain hand-written **BFS, Dijkstra, A\*** (`heapq`), **admissible scaled heuristic** ($h = \text{Manhattan} \times c_{\min}$), flattened `StepCostMap`, and **Kruskal's Union-Find / Cellular Automata** level generation. |
| **3:45 – 5:00** | **Adaptive AI & Enemy FSM** | Open `ai/learning.py`, `ai/costs.py`, `game/enemy.py`, `game/engine.py` | Walk through the 4-step turn loop (**Observe → Model → Reweight → Act**): decaying `Tracker`, Laplace-smoothed `ZoneModel`, cost discounts, `Patroller` vs. `Flanker` states + Bresenham LOS, and learning persistence in `reset_enemies()`. |
| **5:00 – 6:15** | **Benchmarks, Results & Limitations** | Open `results/pathfinding_comparison.png`, `results/capture_rate.png`, `results/tracker_heatmap.png` | Show A\* vs. Dijkstra/BFS scaling across levels, 3,240-round batch results (e.g., Cave `AdaptiveBot` capture rate rising `76.7% → 96.7%`), and honestly state the **Limitations**. |

---

## 3. DSA & AI Structures Used (Quick Reference Table)

| Category | Structure / Algorithm | Purpose in Game | Complexity |
| :--- | :--- | :--- | :--- |
| **Graph** | 2D Grid + `set` of walls (`game/grid.py`) | Walkability & $O(1)$ wall collision lookups | $O(1)$ lookup |
| **Unweighted Search** | BFS + `collections.deque` (`ai/pathing.py`) | `distance_map()` computes distances to all tiles in 1 pass | $O(V + E)$ |
| **Weighted Search** | Dijkstra & Cost-Scaled A\* + `heapq` (`ai/pathing.py`) | Shortest paths over dynamic probability-discounted tiles | $O((V+E)\log V)$ |
| **Cache Structure** | 1D `bytearray` + `list[float]` (`StepCostMap`) | Flattened per-turn cost array shared across all enemies | $O(W \cdot H)$ once/turn |
| **Procedural Maps** | Kruskal's MST (Union-Find) & Cellular Automata (`game/levels.py`) | Generates Loop Maze & Cave; validates 3 distinct routes | $O(E \log E)$ |
| **Vision** | Bresenham's Line Algorithm (`game/enemy.py`) | Grid raycasting for wall-occluded enemy line-of-sight | $O(\text{sight\_radius})$ |
| **AI: Visit Memory** | Decaying Hash Map (`dict`) + bounded `deque` (`Tracker`) | Tracks recent tile frequencies; fades old habits every 4–5 turns | $O(1)$ record |
| **AI: Sequence Model** | 1st-Order Markov Chain + Laplace Smoothing (`ZoneModel`) | Predicts next corridor/route zone $P(z_{\text{next}} \mid z_{\text{curr}})$ | $O(|Z|)$ predict |
| **AI: Behavior** | 3-State FSM (`PATROL`, `FLANK`, `CHASE`) | Separates waypoint patrolling, chokepoint ambushing, and chasing | $O(1)$ transition |

---

## 4. Exact Functions to Open & Explain (Stick to These 8!)

Keep these 5 files open in VS Code tabs before recording and only explain these exact functions:

1. **`ai/pathing.py` → `StepCostMap` (L43) & `_search` (L106)**  
   *Talking point:* Flattens the 2D grid into 1D arrays and runs both Dijkstra (`scale=0`) and A\* (`scale=c.lowest`). Scaling Manhattan distance by `c.lowest` (minimum step cost $\ge 0.1$) keeps A\* **admissible and optimal** even when learned discounts drop tile costs below `1.0`.
2. **`ai/pathing.py` → `distance_map` (L231)**  
   *Talking point:* Runs a single cached BFS from a source (like the Exit or Start) instead of calling A\* repeatedly per tile—major speedup for spawning and flank scoring.
3. **`ai/learning.py` → `Tracker.record` (L20) & `decay_counts` (L26)**  
   *Talking point:* Hash map increments player tile visits and multiplies counts by `decay_rate` (0.90–0.95) every 4–5 turns so old habits fade, bumping `tracker.version` to invalidate the cost cache.
4. **`ai/learning.py` → `ZoneModel.record_transition` (L71) & `predict_next` (L77)**  
   *Talking point:* First-order Markov transition matrix over route zones with Laplace smoothing ($\alpha = 1$) to prevent zero probabilities on unseen transitions.
5. **`ai/costs.py` → `build_cost_map` (L13) & `get_step_costs` (L51)**  
   *Talking point:* Converts normalized visit probability $\hat{p}$ into negative step-cost discounts $\Delta c = \max(-0.9, -\alpha \hat{p})$ so A\* is pulled through popular corridors; `get_step_costs` caches one `StepCostMap` per turn across all enemies.
6. **`game/enemy.py` → `Enemy._bresenham_los` (L59), `Patroller._choose_next_waypoint` (L210) & `Flanker._compute_flank_target` (L342)**  
   *Talking point:* Bresenham checks wall occlusion; Patrollers sample hot waypoints weighted by `prob × inverse_distance`; Flankers ambush the highest-scoring chokepoint in the hottest zone closest to the Exit.
7. **`game/engine.py` → `Game.step` (L362) & `Game.reset_enemies` (L460)**  
   *Talking point:* `step()` closes the full turn loop (symmetric capture detection, tracker + Markov update, periodic decay, enemy updates). `reset_enemies()` resets enemy positions each round while **preserving `tracker` and `zone_model`** so learning carries over.
8. **`game/levels.py` → `generate_level` (L691) & `_generate_loop_maze` (L294)** *(mention briefly, ~20 sec)*  
   *Talking point:* Shows Kruskal Union-Find maze generation, 3-route validation (`<40%` overlap), and dead-end pruning (`<4%`).

---

## 5. Limitations (Honest, Data-Backed — Mention in Final 45 Seconds)

1. **Map Geometry & Difficulty Saturation:** On larger/denser levels (`cave`, `loop_maze`, `three_lane`) with 4–5 enemies and wide sight radius (7–9 tiles), baseline capture rates are already near 95–100% in early rounds—leaving little headroom to measure capture-rate *growth* except against evasive bots (e.g., `AdaptiveBot` on Cave rose from **76.7% → 96.7%**).
2. **Short Rounds Limit Training Signal:** Fast captures (often <15 turns) leave limited observations before the round resets.
3. **First-Order Markov Memory Only:** `ZoneModel` only considers the immediately previous zone $P(z_t \mid z_{t-1})$ and cannot detect multi-step patterns (like alternating `Route 0 → Route 1 → Route 2`).
4. **Heuristic Weakening Under Heavy Discounts:** Scaling A\*'s heuristic by `c.lowest` (down to `0.1`) preserves optimality, but makes A\* explore nearly as many nodes as Dijkstra when heavily discounted tiles exist (clearly visible in `results/pathfinding_comparison.png`).
5. **No Inter-Enemy Coordination:** Enemies share the same `Tracker`/`ZoneModel`, but choose targets independently rather than coordinating pincer traps.

---

## 6. Pre-Recording Commands to Keep Ready

```bash
# 1. Start Menu (Intro)
python main.py --gui

# 2. Live Adaptation Demo (press H for heatmap, E for paths, P for replay after Round 1)
python main.py --gui --demo fixed --level 1 --rounds 10 --speed 10

# 3. Optional quick verification of tests / benchmark
python sim/benchmark_pathfinding.py --levels
python -m pytest tests/ -q
```
