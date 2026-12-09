# Merge Sort

**Shuttle Stop Crowd Ranking: a visual Merge Sort simulator** (CISC 121 project)

- GitHub: https://github.com/StefArcadzz/shuttle-merge-sort
- Render: https://shuttle-merge-sort-jyfg.onrender.com

## Chosen Problem

Problem (2), *Shuttle Stop Crowd Ranking*. Given campus shuttle stops with crowd estimates (`stop_name, crowd_count`), rank them from busiest to quietest so the user can decide where to send an extra shuttle.

## Chosen Algorithm

**Merge Sort**, written by hand (no `sorted()`, `list.sort()`, or `in`; `sorted()` appears only in the tests to check answers).

Why it fits:
- The ranking must be correct and predictable for any crowd data. Merge Sort is O(n log n) in the best, average and worst case, so there is no bad input.
- It is **stable**: if two stops have the same crowd, they keep the order they were entered in. That matters here because a tie should not be broken by chance. The app takes from the left half on a tie (`>=`) and reports ties in the recommendation.
- Its split/compare/merge steps are easy to watch, which suits the step-by-step visual.
- Assumptions: crowd counts are whole numbers that can be compared. No precondition on order is needed: the data may be random, already sorted, or reversed. The app **checks** the input instead (see below), and notes when the list was already in order.

## Demo

![Start screen](screenshots/start.png?v=2)

*Mid-sort: two stops being compared (yellow).*

![Mid-sort step](screenshots/mid-sort.png?v=2)

*Finished: final ranking and recommendation.*

![Final ranking](screenshots/final-sample.png?v=2)

What the user sees (bars are as long as the crowd count):

| Colour | Meaning |
|---|---|
| Blue | Left half of the part being merged |
| Orange | Right half of the part being merged |
| Yellow (outlined) | The two stops being compared right now |
| Light green | Already merged into the correct order |
| Grey | Not involved at this step |
| Dark green | Finished: final ranking |

A message above the bars states each step in words (SPLIT, COMPARE, PLACE, MERGED, DONE), with the recursion level for splits and merges. A progress bar and a live **comparisons counter** sit above it. When the last step is reached, a ranking table, the total number of comparisons (next to the n log2 n estimate), a recommendation and the top N stops appear.

Controls: **Play / Pause / Back / Next**, a step slider, and a **Play speed** slider (0.5 to 5 steps per second).

**Sound effects** (can be switched off): every step has its own sound, made in the browser with the Web Audio API (no sound files):

| Step | Sound |
|---|---|
| Split | Soft downward swoosh |
| Compare | Two short blips, one for each stop; busier stops sound higher |
| Place | A pluck at the pitch of the stop that was placed |
| Merged | Two-note rising chime |
| Done | Short fanfare |
| Invalid input | Low buzz |

Because pitch follows the crowd size, you can hear the ranking settle from high to low notes as the merges finish.

Buttons and settings have their own small sounds too (a dice roll for **Random data**, rising/falling notes for **Play/Pause**, a sparkle when you change theme), and the final step ends with confetti.

**Chill music** (optional): a calm background loop (soft Fmaj7-Em7-Dm7-Cmaj7 chords with random bell notes), also generated live in the browser, with its own volume slider.

**Look and accessibility** (settings bar at the top, remembered in your browser):

| Setting | What it does |
|---|---|
| Colour theme | Ocean, Sunset, Forest, Lavender, or **Colour-blind safe** (Okabe-Ito palette) |
| Dark mode | Dark background with adjusted colours |
| High contrast | Black/white text, outlined bars and bolder labels |
| Sound | Effects on/off and volume, music on/off and volume |

## Problem Breakdown & Computational Thinking

**Data structure:** a Python `list` of `dict`s, `{"name": str, "crowd": int}`. Input is a text box (one `stop_name, crowd_count` per line), a sample CSV (`data/sample_stops.csv`), or randomly generated data. Output is a list of animation frames plus the final ranking.

```mermaid
flowchart TD
    A([User enters stops, loads sample, or generates random data]) --> B[Click Sort & visualise]
    B --> C{Input valid?<br/>format, whole number,<br/>not negative, no duplicates, max 30}
    C -- No --> D[Show list of helpful error messages] --> A
    C -- Yes --> E[Merge Sort: split list in halves]
    E --> F{Half has 0 or 1 item?}
    F -- No --> E
    F -- Yes --> G[Merge two sorted halves:<br/>compare fronts, place bigger crowd first]
    G --> H[Record a frame at every split / compare / place / merge]
    H --> I{More halves to merge?}
    I -- Yes --> G
    I -- No --> J[Frames + final ranking]
    J --> K[Gradio shows frame: Play / Next / Back / slider]
    K --> L([Final ranking, recommendation, top N])
```

- **Decomposition:** (1) read and validate input; (2) split the list in half until each piece has one stop; (3) merge two sorted pieces by repeatedly comparing their front stops; (4) record each step as a frame; (5) draw a frame; (6) explain the result.
- **Pattern recognition:** the same two moves repeat at every level: *split in half* and *compare two fronts, take the larger crowd (left on ties)*. Merging is always a loop over two sorted runs, and the whole algorithm is the same recursion applied to smaller lists.
- **Abstraction:** *shown*: stop names, crowd bars, which halves are being merged, which two stops are compared, the merged part. *Hidden*: recursion call stack, index variables, temporary copy arrays, and the stop `dict` internals. The user sees what the algorithm decides, not how Python stores it.
- **Algorithm design (input → process → output):** text → `parse_stops` (validate) → `merge_sort_with_frames` (sort and record) → `render_frame` (HTML bars) → Gradio display with step controls and final ranking.

## Steps to Run

Local:

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:7860. (`requirements.txt` lists `gradio`.)

Run the tests:

```bash
pip install pytest
python -m pytest -v
```

Files: `app.py` (app, algorithm, look and sound), `requirements.txt`, `data/sample_stops.csv`, `tests/test_app.py`, `render.yaml` (Render setup).

## Render Link

Deployed at: https://shuttle-merge-sort-jyfg.onrender.com

Render settings (also in `render.yaml`): *Web Service*, build command `pip install -r requirements.txt`, start command `python app.py`. The app reads Render's `PORT` variable and listens on `0.0.0.0`.

## Testing

Automated tests are in `tests/test_app.py` (`python -m pytest -v`). Result: **30 passed**. `sorted()` is used only inside the tests as the reference answer.

| What I tried | Expected | Actual |
|---|---|---|
| Typical list `42, 87, 63, 95, 18` | `95, 87, 63, 42, 18` | Matches |
| Sample CSV (8 stops, 48 steps) | Student Centre (110) first, Arena (18) last | Matches |
| Empty list | No crash, empty result | Matches |
| One stop | Returned unchanged | Matches |
| Two stops, both orders | `[2, 1]` both times | Matches |
| Already sorted / reverse sorted | Same correct ranking | Matches |
| All equal crowds | Order unchanged | Matches |
| Zero crowd values | Zeros last | Matches |
| Ties (A5, B9, C5, D9) | `B, D, A, C` (stable) | Matches |
| 300 random lists (0-30 stops) vs reference | Identical to reference | Matches |
| Original input list after sorting | Not modified | Matches |
| Every animation frame | Same stops, none lost or duplicated; last frame equals result | Matches |
| Compare frames | Exactly two stops highlighted | Matches |
| Bad input: missing comma, text count, decimal, negative, empty name, huge number | Clear error, nothing sorted | Matches |
| Duplicate stop names, more than 30 stops | Clear error | Matches |
| Several bad lines at once | All errors reported together | Matches |
| Stop name containing `<script>` | Escaped in the HTML | Matches |
| Comparison counter | Never goes down; total equals the number of COMPARE steps | Matches |
| Recursion levels for `[1, 2, 3, 4]` | Splits at levels 0, 1, 1 | Matches |
| Sound markers | Each step has the right kind; compare carries 2 crowd values, place carries 1 | Matches |
| Sound script in a browser | One sound per new step, no repeat for the same step, silent when switched off | Matches |
| Themes, dark mode, high contrast in a browser | Colours change, choices are remembered, music plays, muting stops effects | Matches |

Screenshots of manual runs:

*Tie case: North Gate and Union Station both have 120 and keep their entered order (stable).*

![Tie case](screenshots/tie-case.png?v=2)

*Invalid input: clear line-by-line error messages.*

![Invalid input](screenshots/error-input.png?v=2)

## Author & AI Acknowledgment

Author: Stefano Arcadi, Queen's University, CISC 121.

AI use (Level 4): I came up with the idea (ranking campus shuttle stops by crowd size). Claude (Anthropic) helped generate the initial code, tests and README draft, and later added the sound effects, background music, colour themes, dark mode, high contrast, Play speed and Pause controls and the comparisons counter at my request. I reviewed all of it. I tested the app myself with my own inputs (typical data, ties, invalid input), took the screenshots, and had it deployed on GitHub and Render.

Sources: Gradio documentation (gradio.app); course project guidelines.
