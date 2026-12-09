"""
Shuttle Stop Crowd Ranking - a visual Merge Sort simulator (CISC 121 project).

Problem : rank campus shuttle stops by crowd_count (highest first) so an extra
          shuttle can be sent where it is needed most.
Algorithm: Merge Sort, implemented by hand (no sorted(), list.sort(), etc.).

Layout of this file
  1. Data helpers      - parsing/validating user input, random + sample data
  2. Merge Sort        - the algorithm, which also records "frames" for the animation
  3. Rendering         - turns one frame into an HTML bar chart
  4. Look and sound    - colour themes, dark mode, high contrast (CSS) and the
                         sound effects / background music (browser script)
  5. Gradio UI         - the interactive app
"""

import csv
import itertools
import os
import random

# ---------------------------------------------------------------------------
# 1. DATA HELPERS
# ---------------------------------------------------------------------------

MAX_STOPS = 30          # keeps the animation readable
MAX_CROWD = 100000      # sanity limit for a crowd estimate
SAMPLE_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_stops.csv")

RANDOM_NAMES = [
    "Union Station", "Library", "Engineering Building", "Residence Hall A",
    "Residence Hall B", "Arena", "Science Complex", "Student Centre",
    "Medical Building", "Parking Lot 5", "Athletics Centre", "Business School",
    "Arts Quad", "Downtown Terminal", "North Gate", "South Gate",
    "Music Hall", "Law Building", "Observatory", "Botanical Gardens",
]


def parse_stops(text):
    """Turn the text box contents into a list of stops.

    Expected format: one stop per line, "stop_name, crowd_count".
    Returns (stops, errors). `stops` is a list of dicts {"name", "crowd"}.
    If `errors` is non-empty the input must not be sorted.
    """
    stops, errors, seen = [], [], set()

    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return [], ["Please enter at least one stop (format: stop_name, crowd_count)."]

    for number, line in enumerate(lines, start=1):
        if "," not in line:
            errors.append(f"Line {number} ('{line}'): missing a comma. Use: stop_name, crowd_count")
            continue
        # rsplit so stop names that contain a comma still work
        name, crowd_text = line.rsplit(",", 1)
        name, crowd_text = name.strip(), crowd_text.strip()

        if name == "":
            errors.append(f"Line {number}: the stop name is empty.")
            continue
        try:
            crowd = int(crowd_text)
        except ValueError:
            errors.append(f"Line {number} ('{line}'): crowd_count '{crowd_text}' is not a whole number.")
            continue
        if crowd < 0:
            errors.append(f"Line {number} ('{name}'): crowd_count cannot be negative ({crowd}).")
            continue
        if crowd > MAX_CROWD:
            errors.append(f"Line {number} ('{name}'): crowd_count is above the limit of {MAX_CROWD}.")
            continue
        if name.lower() in seen:
            errors.append(f"Line {number}: duplicate stop name '{name}'.")
            continue

        seen.add(name.lower())
        stops.append({"name": name, "crowd": crowd})

    if len(stops) > MAX_STOPS:
        errors.append(f"Too many stops ({len(stops)}). The maximum is {MAX_STOPS}.")

    return stops, errors


def stops_to_text(stops):
    """Inverse of parse_stops - used to fill the text box."""
    return "\n".join(f"{s['name']}, {s['crowd']}" for s in stops)


def random_stops(count, seed=None):
    """Generate `count` random stops with crowd estimates (some ties on purpose)."""
    count = max(1, min(int(count), MAX_STOPS, len(RANDOM_NAMES)))
    rng = random.Random(seed)
    names = RANDOM_NAMES[:]
    rng.shuffle(names)
    # small range -> ties are likely, which shows off merge sort's stability
    return [{"name": names[i], "crowd": rng.randint(5, 120)} for i in range(count)]


def load_sample_stops():
    """Read data/sample_stops.csv (columns: stop_name, crowd_count)."""
    stops = []
    with open(SAMPLE_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            stops.append({"name": row["stop_name"], "crowd": int(row["crowd_count"])})
    return stops


def is_sorted_desc(stops):
    """True if crowd counts are already in non-increasing order (own loop, no sorted())."""
    for i in range(len(stops) - 1):
        if stops[i]["crowd"] < stops[i + 1]["crowd"]:
            return False
    return True


# ---------------------------------------------------------------------------
# 2. MERGE SORT (hand-written) + FRAME RECORDING
# ---------------------------------------------------------------------------
# Order: DESCENDING by crowd (busiest stop first).
# Ties: the stop that appears first in the input stays first (stable), because
#       on a tie we always take from the LEFT half.
#
# Each "frame" is one moment in the animation:
#   {"items": [...], "roles": [...], "message": "...",
#    "kind": "start|split|compare|place|merged|done",
#    "depth": recursion level (0 = whole list),
#    "comparisons": comparisons made so far,
#    "sound": [crowd values the sound effect is based on]}
# roles[i] is one of: idle, range, left, right, compare, placed, done

def merge_sort_with_frames(stops):
    """Sort `stops` by crowd (highest first) using Merge Sort.

    Returns (sorted_list, frames). The input list is not modified.
    """
    a = list(stops)                       # working copy
    frames = []
    comparisons = [0]                     # a list so the nested functions can update it

    def snapshot(items, roles, message, kind, depth=0, sound=None):
        frames.append({"items": list(items), "roles": list(roles), "message": message,
                       "kind": kind, "depth": depth, "comparisons": comparisons[0],
                       "sound": list(sound or [])})

    def label(s):
        return f"{s['name']} ({s['crowd']})"

    snapshot(a, ["idle"] * len(a), f"Start: {len(a)} stop(s) in the order they were entered.", "start")

    def sort_range(lo, hi, depth):
        """Sort a[lo:hi] (hi exclusive). Divide, conquer, then merge."""
        if hi - lo <= 1:                  # base case: 0 or 1 item is already sorted
            return
        mid = (lo + hi) // 2

        roles = ["idle"] * len(a)
        for i in range(lo, mid):
            roles[i] = "left"
        for i in range(mid, hi):
            roles[i] = "right"
        snapshot(a, roles, f"SPLIT (level {depth}) positions {lo + 1}-{hi} into a left half "
                           f"({mid - lo} item(s)) and a right half ({hi - mid} item(s)).",
                 "split", depth)

        sort_range(lo, mid, depth + 1)    # conquer left half
        sort_range(mid, hi, depth + 1)    # conquer right half
        merge(lo, mid, hi, depth)         # combine the two sorted halves

    def merge(lo, mid, hi, depth):
        """Merge the sorted halves a[lo:mid] and a[mid:hi] into one sorted run."""
        left = a[lo:mid]
        right = a[mid:hi]
        out = []                          # merged result so far
        i = j = 0

        def view(extra_roles):
            """Logical contents of the range during the merge, plus its roles."""
            items = a[:lo] + out + left[i:] + right[j:] + a[hi:]
            roles = ["idle"] * len(items)
            for k in range(len(out)):
                roles[lo + k] = "placed"
            pos = lo + len(out)
            for k in range(len(left) - i):
                roles[pos + k] = "left"
            pos += len(left) - i
            for k in range(len(right) - j):
                roles[pos + k] = "right"
            for index, role in extra_roles:
                roles[index] = role
            return items, roles

        while i < len(left) and j < len(right):
            # Show the two front-runners being compared
            left_pos = lo + len(out)
            right_pos = left_pos + (len(left) - i)
            comparisons[0] += 1
            items, roles = view([(left_pos, "compare"), (right_pos, "compare")])
            snapshot(items, roles, f"COMPARE {label(left[i])} (left) with {label(right[j])} (right).",
                     "compare", depth, [left[i]["crowd"], right[j]["crowd"]])

            # '>=' means ties take the LEFT item first -> stable sort
            if left[i]["crowd"] >= right[j]["crowd"]:
                out.append(left[i])
                chosen, i = left[i], i + 1
                why = "tie, so the left one goes first (stable)" if chosen["crowd"] == right[j]["crowd"] \
                    else "left is busier"
            else:
                out.append(right[j])
                chosen, j = right[j], j + 1
                why = "right is busier"
            items, roles = view([])
            snapshot(items, roles, f"PLACE {label(chosen)} next ({why}).",
                     "place", depth, [chosen["crowd"]])

        # One half is empty: copy whatever remains of the other half
        while i < len(left):
            out.append(left[i])
            i += 1
        while j < len(right):
            out.append(right[j])
            j += 1

        for k in range(len(out)):         # write the merged run back
            a[lo + k] = out[k]

        roles = ["idle"] * len(a)
        for k in range(lo, hi):
            roles[k] = "placed"
        snapshot(a, roles, f"MERGED (level {depth}) positions {lo + 1}-{hi}: "
                           "this run is now sorted (highest crowd first).", "merged", depth)

    sort_range(0, len(a), 0)

    snapshot(a, ["done"] * len(a),
             f"DONE: all stops are ranked from busiest to quietest using {comparisons[0]} comparison(s).",
             "done")
    return a, frames


# ---------------------------------------------------------------------------
# 3. RENDERING
# ---------------------------------------------------------------------------
# No colours are written here. Each bar gets a CSS class (role-left, role-compare, ...)
# and the colour theme picked by the user (see APP_CSS) decides how that class looks.
# That is what makes the theme, dark mode and high-contrast options work.

ROLE_NAMES = {
    "left": "left half",
    "right": "right half",
    "compare": "being compared",
    "placed": "merged in order",
    "idle": "not involved",
}

KIND_LABELS = {"start": "START", "split": "SPLIT", "compare": "COMPARE", "place": "PLACE",
               "merged": "MERGED", "done": "DONE"}

LEGEND = '<div class="msv-legend">' + "".join(
    f'<span><i class="msv-swatch role-{role}"></i>{text}</span>' for role, text in ROLE_NAMES.items()
) + "</div>"

PLACEHOLDER = (
    '<div class="msv msv-empty"><div class="msv-empty-icon">&#128652;</div>'
    "<b>Ready when you are</b>"
    "<p>Enter your stops (or load the sample), then press <b>Sort &amp; visualise</b>.</p></div>"
)


def escape(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_frame(frame, step, total):
    """Draw one frame as horizontal bars (bar length = crowd_count)."""
    items, roles = frame["items"], frame["roles"]
    biggest = max([s["crowd"] for s in items] + [1])

    rows = []
    for position, (stop, role) in enumerate(zip(items, roles), start=1):
        width = max(3, round(100 * stop["crowd"] / biggest))
        name = escape(stop["name"])
        rows.append(
            f'<div class="msv-row role-{role}">'
            f'<div class="msv-pos">{position}</div>'
            f'<div class="msv-name" title="{name}">{name}</div>'
            f'<div class="msv-track"><div class="msv-bar" style="width:{width}%">'
            f'<span>{stop["crowd"]}</span></div></div></div>'
        )

    kind = frame.get("kind", "")
    sound = ",".join(str(c) for c in frame.get("sound", []))
    progress = round(100 * (step + 1) / max(total, 1))
    level = (f'<span class="msv-level">recursion level {frame["depth"]}</span>'
             if kind in ("split", "merged") else "")

    # The coloured badge already says COMPARE / SPLIT / ..., so drop that word from the message
    message = frame["message"]
    label = KIND_LABELS.get(kind, "")
    if label and message.upper().startswith(label):
        message = message[len(label):].lstrip(" :")
    badge = f'<span class="msv-badge kind-{kind}">{label}</span>' if label else ""

    # Invisible marker read by the browser script (see HEAD_JS) to play this step's sound.
    # data-step makes every step unique, so the same sound is not replayed by accident.
    marker = (f'<div class="sfx-marker" style="display:none" data-kind="{kind}" '
              f'data-sound="{sound}" data-max="{biggest}" data-step="{step}-{total}"></div>')

    return (
        f'<div class="msv">{marker}'
        '<div class="msv-top">'
        f'<div class="msv-step">Step {step + 1} <span class="msv-of">of {total}</span>{level}</div>'
        f'<div class="msv-count">Comparisons so far: <b>{frame.get("comparisons", 0)}</b></div></div>'
        f'<div class="msv-progress"><div style="width:{progress}%"></div></div>'
        f'<div class="msv-msg kind-{kind}">{badge}<span>{escape(message)}</span></div>'
        f'{LEGEND}<div class="msv-bars">{"".join(rows)}</div></div>'
    )


_error_count = itertools.count(1)   # makes each error box unique so its sound always plays


def render_error(errors):
    """Red box listing every input problem (also triggers the 'error' sound)."""
    items = "".join(f"<li>{escape(e)}</li>" for e in errors)
    return (
        '<div class="msv">'
        '<div class="sfx-marker" style="display:none" data-kind="error" data-sound="" '
        f'data-max="1" data-step="error-{next(_error_count)}"></div>'
        '<div class="msv-error"><div class="msv-error-title">&#9888;&#65039; Please fix the input</div>'
        f"<ul>{items}</ul></div></div>"
    )


def render_ranking(ranked, top_n, comparisons=None):
    """Final ranked table + plain-language recommendation."""
    if not ranked:
        return ""
    top_n = max(1, min(int(top_n), len(ranked)))
    lines = ["### Final ranking (busiest first)", ""]
    if comparisons is not None:
        n = len(ranked)
        # n * log2(n), worked out with a loop so no extra library is needed
        log2, size = 0, 1
        while size < n:
            size *= 2
            log2 += 1
        lines += [f"Merge Sort used **{comparisons} comparison(s)** for {n} stop(s). "
                  f"Its worst case grows like n log2 n, which here is about {n} x {log2} = {n * log2}.", ""]
    lines += ["| Rank | Stop | Crowd |", "|---|---|---|"]
    for rank, stop in enumerate(ranked, start=1):
        marker = " **(top)**" if rank <= top_n else ""
        lines.append(f"| {rank} | {stop['name']}{marker} | {stop['crowd']} |")

    best = ranked[0]
    ties = [s["name"] for s in ranked if s["crowd"] == best["crowd"]]
    lines.append("")
    if len(ties) > 1:
        lines.append(f"**Recommendation:** {len(ties)} stops tie for busiest at {best['crowd']} "
                     f"({', '.join(ties)}). They stay in the order you entered them, "
                     "because Merge Sort is stable.")
    else:
        lines.append(f"**Recommendation:** send the extra shuttle to **{best['name']}** "
                     f"(crowd estimate {best['crowd']}).")
    if top_n > 1:
        names = ", ".join(s["name"] for s in ranked[:top_n])
        lines.append(f"\nTop {top_n} stops to prioritise: {names}.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 4. LOOK AND SOUND (CSS + browser script)
# ---------------------------------------------------------------------------

HERO_HTML = """
<div class="msv-hero">
  <div>
    <div class="msv-eyebrow">CISC 121 &middot; Merge Sort visualiser</div>
    <h1>Shuttle Stop Crowd Ranking</h1>
    <p>Rank campus shuttle stops from busiest to quietest, and watch every split,
       compare and merge of <b>Merge Sort</b> as it happens.</p>
    <ol class="msv-steps">
      <li><b>1</b>Enter stops or load the sample</li>
      <li><b>2</b>Press Sort &amp; visualise</li>
      <li><b>3</b>Play, pause or step through</li>
    </ol>
  </div>
  <div class="msv-chips">
    <span>&#9201; O(n log n) every time</span>
    <span>&#9878; Stable for ties</span>
    <span>&#10024; Divide &amp; conquer</span>
  </div>
</div>
"""

THEMES = [("ocean", "Ocean", "#2563eb", "#0ea5e9"),
          ("sunset", "Sunset", "#e11d48", "#f97316"),
          ("forest", "Forest", "#059669", "#84cc16"),
          ("lavender", "Lavender", "#7c3aed", "#ec4899"),
          ("colourblind", "Colour-blind safe", "#0072b2", "#e69f00")]

SETTINGS_HTML = (
    '<div class="msv-settings" id="msv-settings">'
    '<div class="msv-set-group"><span class="msv-set-label">Theme</span>'
    + "".join(
        f'<button type="button" class="msv-chip" data-theme-pick="{key}" aria-pressed="false">'
        f'<i style="background:linear-gradient(135deg,{a},{b})"></i>{name}</button>'
        for key, name, a, b in THEMES)
    + "</div>"
    '<div class="msv-set-group"><span class="msv-set-label">View</span>'
    '<button type="button" class="msv-chip" data-toggle="dark" aria-pressed="false">&#127769; Dark mode</button>'
    '<button type="button" class="msv-chip" data-toggle="contrast" aria-pressed="false">&#9680; High contrast</button>'
    "</div>"
    '<div class="msv-set-group"><span class="msv-set-label">Sound</span>'
    '<button type="button" class="msv-chip" data-toggle="sfx" aria-pressed="true">&#128266; Effects</button>'
    '<input type="range" min="0" max="100" value="70" data-vol="sfx" aria-label="Sound effects volume">'
    '<button type="button" class="msv-chip" data-toggle="music" aria-pressed="false">&#127925; Chill music</button>'
    '<input type="range" min="0" max="100" value="40" data-vol="music" aria-label="Music volume">'
    "</div></div>"
)

HOW_IT_WORKS = """
**Reading the bars.** Each bar is one stop, and its length is the crowd count. Merge Sort keeps
**splitting** the list in half until every piece has one stop, then **merges** the pieces back
together. While merging it **compares** the front stop of each half and **places** the busier one
first. If two stops tie, the one from the left half goes first, which keeps the sort **stable**.

**Sounds.** Split: a soft swoosh. Compare: two blips, one per stop (busier stops play higher notes).
Place: a pluck. Merged: a chime. Done: a fanfare (with confetti). Bad input: a low buzz.
Buttons, theme changes and sliders have their own small sounds too, and **Chill music**
plays a calm, endless loop made live in your browser.

**Look.** Pick a colour theme, switch on dark mode, or turn on high contrast for bolder text and
outlined bars. *Colour-blind safe* uses a palette that stays distinct for most kinds of colour
blindness. Your choices are remembered in this browser.
"""

APP_CSS = """
/* ---------- colour themes ---------- */
:root, html[data-theme="ocean"] {
  --msv-accent:#2563eb; --msv-accent-2:#0ea5e9;
  --msv-left:#60a5fa; --msv-right:#fb923c; --msv-compare:#facc15; --msv-placed:#4ade80; --msv-done:#16a34a;
  --msv-glow-1:#bfdbfe; --msv-glow-2:#a5f3fc; --msv-glow-d1:#1e3a8a; --msv-glow-d2:#155e75;
}
html[data-theme="sunset"] {
  --msv-accent:#e11d48; --msv-accent-2:#f97316;
  --msv-left:#f472b6; --msv-right:#fb923c; --msv-compare:#fde047; --msv-placed:#c084fc; --msv-done:#9333ea;
  --msv-glow-1:#fecdd3; --msv-glow-2:#fed7aa; --msv-glow-d1:#881337; --msv-glow-d2:#7c2d12;
}
html[data-theme="forest"] {
  --msv-accent:#059669; --msv-accent-2:#65a30d;
  --msv-left:#5eead4; --msv-right:#fbbf24; --msv-compare:#fb7185; --msv-placed:#86efac; --msv-done:#15803d;
  --msv-glow-1:#bbf7d0; --msv-glow-2:#d9f99d; --msv-glow-d1:#064e3b; --msv-glow-d2:#365314;
}
html[data-theme="lavender"] {
  --msv-accent:#7c3aed; --msv-accent-2:#db2777;
  --msv-left:#a5b4fc; --msv-right:#f9a8d4; --msv-compare:#fde68a; --msv-placed:#c4b5fd; --msv-done:#7c3aed;
  --msv-glow-1:#ddd6fe; --msv-glow-2:#fbcfe8; --msv-glow-d1:#4c1d95; --msv-glow-d2:#831843;
}
html[data-theme="colourblind"] {   /* Okabe-Ito palette */
  --msv-accent:#0072b2; --msv-accent-2:#009e73;
  --msv-left:#56b4e9; --msv-right:#e69f00; --msv-compare:#f0e442; --msv-placed:#009e73; --msv-done:#00704f;
  --msv-glow-1:#cfe8f7; --msv-glow-2:#fdebc8; --msv-glow-d1:#0b3a5b; --msv-glow-d2:#5c4100;
}

/* ---------- light / dark / high contrast ---------- */
body {
  --msv-text:#0f172a; --msv-muted:#64748b; --msv-idle:#cbd5e1; --msv-track:#eef2f7;
  --msv-card:rgba(255,255,255,.78); --msv-border:rgba(15,23,42,.08); --msv-shadow:0 12px 32px rgba(15,23,42,.08);
  --msv-page: radial-gradient(1200px 600px at -10% -10%, var(--msv-glow-1), transparent 60%),
              radial-gradient(1000px 500px at 110% -10%, var(--msv-glow-2), transparent 55%), #f8fafc;
}
body.dark {
  --msv-text:#e2e8f0; --msv-muted:#94a3b8; --msv-idle:#475569; --msv-track:#1e293b;
  --msv-card:rgba(15,23,42,.72); --msv-border:rgba(148,163,184,.18); --msv-shadow:0 12px 32px rgba(0,0,0,.4);
  --msv-page: radial-gradient(1200px 600px at -10% -10%, var(--msv-glow-d1), transparent 60%),
              radial-gradient(1000px 500px at 110% -10%, var(--msv-glow-d2), transparent 55%), #0b1120;
}
html[data-contrast="high"] body {
  --msv-text:#000; --msv-muted:#1f2937; --msv-idle:#9ca3af; --msv-track:#e5e7eb;
  --msv-card:#fff; --msv-border:#000;
}
html[data-contrast="high"] body.dark {
  --msv-text:#fff; --msv-muted:#e5e7eb; --msv-idle:#6b7280; --msv-track:#111827;
  --msv-card:#000; --msv-border:#fff;
}

/* ---------- hook the theme into Gradio's own colours ---------- */
:root body, :root body.dark {
  --body-background-fill: transparent;
  --background-fill-primary: transparent;
  --block-background-fill: var(--msv-card);
  --block-border-color: var(--msv-border);
  --block-radius: 18px;
  --block-shadow: var(--msv-shadow);
  --button-primary-background-fill: linear-gradient(135deg, var(--msv-accent), var(--msv-accent-2));
  --button-primary-background-fill-hover: linear-gradient(135deg, var(--msv-accent-2), var(--msv-accent));
  --button-primary-text-color: #fff;
  --button-primary-border-color: transparent;
  --slider-color: var(--msv-accent);
  --color-accent: var(--msv-accent);
  --color-accent-soft: color-mix(in srgb, var(--msv-accent) 14%, transparent);
  --checkbox-background-color-selected: var(--msv-accent);
  --body-text-color: var(--msv-text);
  --body-text-color-subdued: var(--msv-muted);
  --block-label-background-fill: color-mix(in srgb, var(--msv-accent) 14%, transparent);
  --block-label-text-color: var(--msv-accent);
  --block-title-background-fill: var(--block-label-background-fill);
  --block-title-text-color: var(--msv-accent);
  --border-color-accent: var(--msv-accent);
  --input-border-color-focus: var(--msv-accent);
  --checkbox-label-background-fill-selected: var(--msv-accent);
  --loader-color: var(--msv-accent);
  --link-text-color: var(--msv-accent);
}
:root[data-contrast="high"] body, :root[data-contrast="high"] body.dark { --block-border-width: 2px; --block-shadow: none;
  --block-label-background-fill: transparent; --block-label-text-color: var(--msv-text); --block-title-text-color: var(--msv-text); }
body { background: var(--msv-page) fixed !important; color: var(--msv-text); }
gradio-app, .gradio-container, .main { background: transparent !important; }
.gradio-container { max-width: 1280px !important; margin: 0 auto !important; }
footer { opacity: .6; }
button.primary, button.lg { transition: transform .15s ease, box-shadow .15s ease, filter .15s ease; }
button.primary:hover { transform: translateY(-1px); box-shadow: 0 8px 20px color-mix(in srgb, var(--msv-accent) 35%, transparent); }
button.primary:active { transform: translateY(0); }
#sort-btn { font-size: 17px; padding: 14px; border-radius: 14px; }
.msv-card { border-radius: 18px !important; box-shadow: var(--msv-shadow); backdrop-filter: blur(10px); }

/* ---------- header ---------- */
.msv-hero { display:flex; justify-content:space-between; gap:24px; flex-wrap:wrap; align-items:flex-end;
  padding: 26px 28px; border-radius: 22px; color: var(--msv-text);
  background: var(--msv-card); border: 1px solid var(--msv-border); box-shadow: var(--msv-shadow); backdrop-filter: blur(10px); }
.msv-hero h1 { margin: 4px 0 6px; font-size: 34px; line-height: 1.1; font-weight: 800; letter-spacing: -.02em;
  color: var(--msv-accent); }
html[data-contrast="high"] .msv-hero h1 { color: var(--msv-text); background: none; }
.msv-hero p { margin: 0; max-width: 640px; color: var(--msv-muted); font-size: 15px; }
.msv-eyebrow { font-size: 12px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--msv-accent); }
.msv-steps { list-style: none; padding: 0; margin: 14px 0 0; display: flex; flex-wrap: wrap; gap: 8px 18px; font-size: 13px; }
.msv-steps li { display: flex; align-items: center; gap: 8px; color: var(--msv-text); }
.msv-steps b { width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; font-size: 12px; color: #fff;
  background: linear-gradient(135deg, var(--msv-accent), var(--msv-accent-2)); }
.msv-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.msv-chips span { font-size: 12px; font-weight: 600; padding: 6px 12px; border-radius: 999px; color: var(--msv-accent);
  background: color-mix(in srgb, var(--msv-accent) 12%, transparent); border: 1px solid color-mix(in srgb, var(--msv-accent) 25%, transparent); }

/* ---------- settings bar ---------- */
.msv-settings { display: flex; flex-wrap: wrap; gap: 10px 22px; align-items: center; padding: 12px 16px; border-radius: 16px;
  background: var(--msv-card); border: 1px solid var(--msv-border); box-shadow: var(--msv-shadow); backdrop-filter: blur(10px); }
.msv-set-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.msv-set-label { font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--msv-muted); margin-right: 2px; }
.msv-chip { display: inline-flex; align-items: center; gap: 6px; font: inherit; font-size: 13px; font-weight: 600; cursor: pointer;
  padding: 6px 12px; border-radius: 999px; color: var(--msv-text); background: transparent; border: 1px solid var(--msv-border);
  transition: background .15s, border-color .15s, transform .1s; }
.msv-chip:hover { background: color-mix(in srgb, var(--msv-accent) 10%, transparent); }
.msv-chip:active { transform: scale(.96); }
.msv-chip[aria-pressed="true"] { border-color: var(--msv-accent); background: color-mix(in srgb, var(--msv-accent) 16%, transparent); color: var(--msv-accent); }
html[data-contrast="high"] .msv-chip[aria-pressed="true"] { background: var(--msv-text); color: var(--msv-card); }
.msv-chip i { width: 14px; height: 14px; border-radius: 50%; display: inline-block; }
.msv-chip:focus-visible, .msv-settings input:focus-visible { outline: 3px solid var(--msv-accent); outline-offset: 2px; }
.msv-settings input[type=range] { width: 80px; accent-color: var(--msv-accent); }

/* ---------- visualisation ---------- */
.msv { color: var(--msv-text); font-size: 14px; }
.msv-top { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; }
.msv-step { font-weight: 800; font-size: 20px; }
.msv-of { color: var(--msv-muted); font-weight: 500; }
.msv-level { margin-left: 8px; font-size: 12px; padding: 3px 9px; border-radius: 999px; vertical-align: 2px; font-weight: 600;
  background: color-mix(in srgb, var(--msv-accent) 14%, transparent); color: var(--msv-accent); }
.msv-count { font-size: 13px; color: var(--msv-muted); }
.msv-count b { color: var(--msv-text); font-size: 18px; }
.msv-progress { height: 8px; border-radius: 999px; background: var(--msv-track); margin: 10px 0 12px; overflow: hidden; }
.msv-progress > div { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--msv-accent), var(--msv-accent-2)); transition: width .35s ease; }
.msv-msg { display: flex; gap: 10px; align-items: center; padding: 10px 12px; border-radius: 12px;
  background: color-mix(in srgb, var(--msv-accent) 9%, transparent); border-left: 4px solid var(--msv-accent); }
.msv-badge { font-size: 11px; font-weight: 800; letter-spacing: .06em; padding: 4px 8px; border-radius: 6px; flex-shrink: 0;
  background: var(--msv-accent); color: #fff; }
.msv-badge.kind-split { background: var(--msv-left); color: #0f172a; }
.msv-badge.kind-compare { background: var(--msv-compare); color: #0f172a; }
.msv-badge.kind-place, .msv-badge.kind-merged { background: var(--msv-placed); color: #0f172a; }
.msv-badge.kind-done { background: var(--msv-done); color: #fff; }
.msv-legend { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 12px; color: var(--msv-muted); margin: 12px 0 8px; }
.msv-legend span { display: inline-flex; align-items: center; gap: 6px; }
.msv-swatch { width: 12px; height: 12px; border-radius: 4px; display: inline-block; }
.msv-row { display: grid; grid-template-columns: 22px minmax(90px, 170px) 1fr; gap: 10px; align-items: center; margin: 6px 0; }
.msv-pos { text-align: right; font-size: 12px; color: var(--msv-muted); font-variant-numeric: tabular-nums; }
.msv-name { font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.msv-track { background: var(--msv-track); border-radius: 9px; height: 28px; }
.msv-bar { height: 100%; border-radius: 9px; display: flex; align-items: center; padding: 0 9px; box-sizing: border-box;
  font-size: 12px; font-weight: 700; color: #0f172a; min-width: 30px; transition: width .35s ease;
  box-shadow: inset 0 -2px 0 rgba(0,0,0,.08); }
.role-idle .msv-bar, .msv-swatch.role-idle { background: var(--msv-idle); }
.role-idle .msv-bar { color: var(--msv-text); }
.role-left .msv-bar, .msv-swatch.role-left { background: var(--msv-left); }
.role-right .msv-bar, .msv-swatch.role-right { background: var(--msv-right); }
.role-compare .msv-bar, .msv-swatch.role-compare { background: var(--msv-compare); }
.role-placed .msv-bar, .msv-swatch.role-placed { background: var(--msv-placed); }
.role-done .msv-bar { background: linear-gradient(90deg, var(--msv-placed), var(--msv-done)); color: #fff; }
.role-compare .msv-bar { outline: 3px solid color-mix(in srgb, var(--msv-compare) 55%, #000); outline-offset: 1px; animation: msv-pulse .55s ease; }
.role-compare .msv-name { font-weight: 800; }
html[data-contrast="high"] .msv-bar { border: 2px solid var(--msv-text); font-weight: 800; box-shadow: none; }
html[data-contrast="high"] .role-compare .msv-bar { outline: 4px solid var(--msv-text); }
html[data-contrast="high"] .msv-name, html[data-contrast="high"] .msv-legend { font-weight: 700; color: var(--msv-text); }
@keyframes msv-pulse { 0% { transform: scaleY(.75); } 55% { transform: scaleY(1.12); } 100% { transform: scaleY(1); } }
.msv-empty { text-align: center; padding: 48px 16px; color: var(--msv-muted); }
.msv-empty b { display: block; font-size: 18px; color: var(--msv-text); margin-top: 6px; }
.msv-empty-icon { font-size: 44px; animation: msv-float 3s ease-in-out infinite; }
@keyframes msv-float { 50% { transform: translateY(-6px); } }
.msv-error { padding: 12px 14px; border-radius: 12px; border-left: 4px solid #ef4444;
  background: color-mix(in srgb, #ef4444 10%, transparent); animation: msv-shake .35s ease; }
.msv-error-title { font-weight: 800; margin-bottom: 4px; }
.msv-error ul { margin: 4px 0 0 18px; }
@keyframes msv-shake { 25% { transform: translateX(-5px); } 75% { transform: translateX(5px); } }

/* ---------- confetti for the final step ---------- */
.msv-confetti { position: fixed; inset: 0; pointer-events: none; z-index: 9999; overflow: hidden; }
.msv-confetti i { position: absolute; top: -14px; width: 8px; height: 14px; border-radius: 2px; opacity: .95;
  animation: msv-fall 2.3s cubic-bezier(.2,.6,.4,1) forwards; }
@keyframes msv-fall { to { transform: translate(var(--dx), 105vh) rotate(var(--rot)); opacity: .8; } }
@media (prefers-reduced-motion: reduce) { .msv *, .msv-confetti { animation: none !important; transition: none !important; } }
"""

# Everything below runs in the visitor's browser. Sound and music are made live with
# the Web Audio API, so there are no sound files. It:
#   * applies the chosen theme / dark mode / high contrast (remembered in localStorage)
#   * plays a sound for each sorting step, read from the hidden ".sfx-marker"
#   * plays small sounds for buttons, sliders and settings
#   * runs an optional calm background music loop (soft chords + a few bell notes)
#   * throws confetti on the final step
HEAD_JS = """
<script>
(function () {
  const KEY = "msv-settings-v1";
  const state = { theme: "ocean", dark: null, contrast: false, sfx: true, music: false, sfxVol: 0.7, musicVol: 0.4 };
  try { Object.assign(state, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) {}
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }

  /* ---------------- look ---------------- */
  const root = document.documentElement;
  function applyLook() {
    root.dataset.theme = state.theme;
    root.dataset.contrast = state.contrast ? "high" : "normal";
    if (state.dark !== null && document.body && document.body.classList.contains("dark") !== state.dark) {
      document.body.classList.toggle("dark", state.dark);
    }
  }
  applyLook();

  function syncUI() {
    document.querySelectorAll("[data-theme-pick]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.themePick === state.theme));
    });
    const flags = { dark: document.body.classList.contains("dark"), contrast: state.contrast, sfx: state.sfx, music: state.music };
    Object.keys(flags).forEach(function (k) {
      document.querySelectorAll('[data-toggle="' + k + '"]').forEach(function (b) { b.setAttribute("aria-pressed", String(flags[k])); });
    });
    document.querySelectorAll("[data-vol]").forEach(function (r) {
      r.value = Math.round(100 * (r.dataset.vol === "sfx" ? state.sfxVol : state.musicVol));
    });
  }

  /* ---------------- audio ---------------- */
  let ctx = null, sfxBus = null, musicBus = null;
  function audio() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      sfxBus = ctx.createGain(); sfxBus.connect(ctx.destination);
      // music: gain -> soft low-pass filter (+ a gentle echo) -> speakers
      musicBus = ctx.createGain(); musicBus.gain.value = 0;
      const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 1500;
      const echo = ctx.createDelay(); echo.delayTime.value = 0.42;
      const fb = ctx.createGain(); fb.gain.value = 0.28;
      musicBus.connect(lp); musicBus.connect(echo); echo.connect(fb); fb.connect(echo); echo.connect(lp);
      lp.connect(ctx.destination);
      setVolumes();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }
  function setVolumes() {
    if (!ctx) return;
    sfxBus.gain.value = state.sfxVol;
    musicBus.gain.setTargetAtTime(state.music ? state.musicVol * 0.6 : 0, ctx.currentTime, 0.4);
  }
  // Browsers only allow sound after the visitor clicks or presses a key once.
  ["pointerdown", "keydown"].forEach(function (ev) {
    window.addEventListener(ev, function () { audio(); if (state.music) startMusic(); }, { once: true, capture: true });
  });

  function tone(freq, start, dur, type, vol, endFreq, bus) {
    const c = audio(); if (!c) return;
    const t = c.currentTime + start;
    const osc = c.createOscillator(), gain = c.createGain();
    osc.type = type || "sine";
    osc.frequency.setValueAtTime(freq, t);
    if (endFreq) osc.frequency.exponentialRampToValueAtTime(endFreq, t + dur);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(vol || 0.15, t + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(gain).connect(bus || sfxBus);
    osc.start(t); osc.stop(t + dur + 0.05);
  }
  // crowd 0 -> 220 Hz, biggest crowd -> 880 Hz (two octaves)
  function pitch(crowd, max) { return 220 * Math.pow(2, 2 * crowd / Math.max(max, 1)); }

  const SOUNDS = {
    start:   function () { tone(330, 0, 0.25, "sine", 0.12, 660); },
    split:   function () { tone(520, 0, 0.14, "triangle", 0.07, 260); },
    compare: function (v, m) { tone(pitch(v[0], m), 0, 0.07, "sine", 0.12); tone(pitch(v[1], m), 0.09, 0.07, "sine", 0.12); },
    place:   function (v, m) { tone(pitch(v[0], m), 0, 0.12, "triangle", 0.16); },
    merged:  function () { tone(660, 0, 0.12, "sine", 0.1); tone(990, 0.1, 0.16, "sine", 0.1); },
    done:    function () { [523, 659, 784, 1047].forEach(function (f, i) { tone(f, i * 0.11, i === 3 ? 0.45 : 0.14, "triangle", 0.14); }); },
    error:   function () { tone(150, 0, 0.18, "sawtooth", 0.08); tone(110, 0.2, 0.25, "sawtooth", 0.08); },
    sample:  function () { tone(660, 0, 0.08, "sine", 0.1); tone(880, 0.08, 0.14, "sine", 0.1); },
    dice:    function () { for (let i = 0; i < 7; i++) tone(300 + Math.random() * 700, i * 0.045, 0.04, "square", 0.04); },
    play:    function () { tone(523, 0, 0.1, "triangle", 0.12); tone(784, 0.09, 0.16, "triangle", 0.12); },
    pause:   function () { tone(784, 0, 0.1, "triangle", 0.12); tone(523, 0.09, 0.16, "triangle", 0.12); },
    theme:   function () { [1047, 1319, 1568, 2093].forEach(function (f, i) { tone(f, i * 0.055, 0.12, "sine", 0.06); }); },
    darkOn:  function () { tone(700, 0, 0.3, "sine", 0.08, 250); },
    darkOff: function () { tone(250, 0, 0.3, "sine", 0.08, 700); },
    toggle:  function () { tone(1200, 0, 0.035, "square", 0.04); },
    tick:    function () { tone(1800, 0, 0.015, "square", 0.022); }
  };
  function play(name, values, max) {
    if (!state.sfx || !SOUNDS[name] || !audio()) return;
    SOUNDS[name](values || [], max || 1);
  }
  let lastTick = 0;
  function tick() { const now = Date.now(); if (now - lastTick > 70) { lastTick = now; play("tick"); } }

  /* ---------------- chill background music ---------------- */
  // Fmaj7 - Em7 - Dm7 - Cmaj7, four seconds each, with a few random bell notes on top.
  const CHORDS = [[174.61, 220.00, 261.63, 329.63], [164.81, 196.00, 246.94, 293.66],
                  [146.83, 174.61, 220.00, 261.63], [130.81, 164.81, 196.00, 246.94]];
  const BELLS = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50];
  let musicTimer = null, nextBar = 0, bar = 0;
  function pad(freq, t, dur, vol) {
    [0, 4].forEach(function (cents, k) {
      const osc = ctx.createOscillator(), g = ctx.createGain();
      osc.type = k ? "sine" : "triangle";
      osc.frequency.value = freq; osc.detune.value = cents;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol, t + 1.2);
      g.gain.setValueAtTime(vol, t + dur - 1.2);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.6);
      osc.connect(g).connect(musicBus); osc.start(t); osc.stop(t + dur + 0.7);
    });
  }
  function bell(freq, t) {
    const osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = "sine"; osc.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.06, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 1.6);
    osc.connect(g).connect(musicBus); osc.start(t); osc.stop(t + 1.7);
  }
  function scheduleMusic() {
    while (nextBar < ctx.currentTime + 1.5) {
      const chord = CHORDS[bar % CHORDS.length];
      chord.forEach(function (f) { pad(f, nextBar, 4, 0.035); });
      pad(chord[0] / 2, nextBar, 4, 0.06);                       // soft bass note
      for (let beat = 0; beat < 4; beat++) {
        if (Math.random() < 0.5) bell(BELLS[Math.floor(Math.random() * BELLS.length)],
                                      nextBar + beat + (Math.random() < 0.3 ? 0.5 : 0));
      }
      nextBar += 4; bar += 1;
    }
  }
  function startMusic() {
    if (!audio() || musicTimer) { setVolumes(); return; }
    nextBar = ctx.currentTime + 0.1;
    scheduleMusic();
    musicTimer = setInterval(scheduleMusic, 500);
    setVolumes();
  }
  function stopMusic() {
    setVolumes();
    if (musicTimer) { clearInterval(musicTimer); musicTimer = null; }
  }

  /* ---------------- confetti ---------------- */
  function confetti() {
    if (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const css = getComputedStyle(document.body);
    const colours = ["--msv-left", "--msv-right", "--msv-compare", "--msv-placed", "--msv-accent", "--msv-accent-2"]
      .map(function (v) { return css.getPropertyValue(v).trim() || "#facc15"; });
    const box = document.createElement("div"); box.className = "msv-confetti";
    for (let i = 0; i < 70; i++) {
      const p = document.createElement("i");
      p.style.left = (Math.random() * 100) + "%";
      p.style.background = colours[i % colours.length];
      p.style.animationDelay = (Math.random() * 0.4) + "s";
      p.style.setProperty("--dx", ((Math.random() * 2 - 1) * 160) + "px");
      p.style.setProperty("--rot", (Math.random() * 900) + "deg");
      box.appendChild(p);
    }
    document.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 3000);
  }

  /* ---------------- clicks, sliders and settings ---------------- */
  document.addEventListener("click", function (e) {
    const t = e.target.closest("[data-theme-pick],[data-toggle],#sample-btn,#random-btn,#play-btn,#pause-btn");
    if (!t) return;
    audio();
    if (t.dataset.themePick) { state.theme = t.dataset.themePick; play("theme"); }
    else if (t.dataset.toggle === "dark") { state.dark = !document.body.classList.contains("dark"); play(state.dark ? "darkOn" : "darkOff"); }
    else if (t.dataset.toggle === "contrast") { state.contrast = !state.contrast; play("toggle"); }
    else if (t.dataset.toggle === "sfx") { state.sfx = !state.sfx; play("toggle"); }
    else if (t.dataset.toggle === "music") { state.music = !state.music; if (state.music) startMusic(); else stopMusic(); play("toggle"); }
    else if (t.id === "sample-btn") play("sample");
    else if (t.id === "random-btn") play("dice");
    else if (t.id === "play-btn") play("play");
    else if (t.id === "pause-btn") play("pause");
    applyLook(); setVolumes(); syncUI(); save();
  }, true);

  document.addEventListener("input", function (e) {
    const r = e.target;
    if (!r || r.type !== "range") return;
    if (r.dataset.vol) {
      if (r.dataset.vol === "sfx") state.sfxVol = r.value / 100; else state.musicVol = r.value / 100;
      setVolumes(); save();
    }
    if (!r.closest("#step-slider")) tick();
  }, true);

  /* ---------------- react to each new step ---------------- */
  let lastStep = null;
  function check() {
    applyLook();
    const bar = document.getElementById("msv-settings");
    if (bar && !bar.dataset.synced) { bar.dataset.synced = "1"; syncUI(); }
    const m = document.querySelector(".sfx-marker");
    if (!m || m.dataset.step === lastStep) return;
    lastStep = m.dataset.step;
    if (m.dataset.kind === "done") confetti();
    const values = (m.dataset.sound || "").split(",").filter(Boolean).map(Number);
    play(m.dataset.kind, values, Number(m.dataset.max || 1));
  }
  function start() {
    applyLook();
    new MutationObserver(check).observe(document.body, { childList: true, subtree: true });
  }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
</script>
"""


# ---------------------------------------------------------------------------
# 5. GRADIO UI
# ---------------------------------------------------------------------------

def build_ui():
    import gradio as gr  # imported here so the sorting code can be tested without Gradio

    def prepare(text, top_n):
        stops, errors = parse_stops(text)
        if errors:
            msg = f"Found {len(errors)} problem(s) in the input. See the red box."
            return ([], gr.Slider(minimum=0, maximum=1, value=0, interactive=False),
                    render_error(errors), "", msg, gr.Timer(active=False))

        already = is_sorted_desc(stops)
        ranked, frames = merge_sort_with_frames(stops)
        notes = f"Sorting {len(stops)} stop(s) took {len(frames)} steps."
        if len(stops) == 1:
            notes += " With a single stop there is nothing to compare."
        if already:
            notes += " (The list was already in order; Merge Sort still does its full split/merge work.)"

        slider = gr.Slider(minimum=0, maximum=len(frames) - 1, value=0, step=1,
                           interactive=True, label="Step")
        return (frames, slider, render_frame(frames[0], 0, len(frames)),
                "", notes, gr.Timer(active=False))

    def show_step(frames, step, top_n):
        if not frames:
            return PLACEHOLDER, ""
        step = max(0, min(int(step), len(frames) - 1))
        html = render_frame(frames[step], step, len(frames))
        last = frames[-1]
        final = render_ranking(last["items"], top_n, last.get("comparisons")) if step == len(frames) - 1 else ""
        return html, final

    # Each button returns the new step AND its drawing in one reply, so every
    # step needs only one trip to the server (keeps Play smooth on a slow host).
    def move(frames, step, delta, top_n):
        if not frames:
            return 0, PLACEHOLDER, ""
        new = max(0, min(int(step) + delta, len(frames) - 1))
        return (new, *show_step(frames, new, top_n))

    def tick(frames, step, top_n):
        """Called by the timer while playing: advance one step, stop at the end."""
        if not frames:
            return 0, PLACEHOLDER, "", gr.Timer(active=False)
        nxt = min(int(step) + 1, len(frames) - 1)
        keep_going = nxt < len(frames) - 1
        return (nxt, *show_step(frames, nxt, top_n), gr.Timer(active=keep_going))

    def play(frames, step, speed, top_n):
        interval = 1.0 / max(float(speed), 0.1)   # steps per second -> seconds per step
        if not frames:
            return step, PLACEHOLDER, "", gr.Timer(active=False)
        if int(step) >= len(frames) - 1:
            step = 0                                # restart from the beginning
        return (step, *show_step(frames, step, top_n), gr.Timer(value=interval, active=True))

    def change_speed(speed):
        return gr.Timer(value=1.0 / max(float(speed), 0.1))

    def fill_sample():
        return stops_to_text(load_sample_stops())

    def fill_random(count, seed):
        seed = None if seed in (None, "") else int(seed)
        return stops_to_text(random_stops(count, seed))

    theme = gr.themes.Soft(
        primary_hue="blue", neutral_hue="slate", radius_size="lg",
        font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
    )

    with gr.Blocks(title="Shuttle Stop Ranking - Merge Sort", theme=theme, css=APP_CSS, head=HEAD_JS) as demo:
        gr.HTML(HERO_HTML)
        gr.HTML(SETTINGS_HTML)
        frames_state = gr.State([])

        with gr.Row(equal_height=False):
            with gr.Column(scale=2, min_width=320):
                with gr.Group(elem_classes="msv-card"):
                    text = gr.Textbox(
                        label="Stops (one per line: stop_name, crowd_count)",
                        lines=9,
                        value=stops_to_text(load_sample_stops()),
                        info=f"Up to {MAX_STOPS} stops. crowd_count must be a whole number from 0 to {MAX_CROWD}.",
                    )
                    with gr.Row():
                        sample_btn = gr.Button("📋 Load sample", elem_id="sample-btn")
                        random_btn = gr.Button("🎲 Random data", elem_id="random-btn")
                with gr.Accordion("Random data options", open=False, elem_classes="msv-card"):
                    count = gr.Slider(3, 20, value=8, step=1, label="Number of stops")
                    seed = gr.Number(label="Seed (optional, same seed = same data)", value=None, precision=0)
                top_n = gr.Slider(1, 10, value=3, step=1, label="Highlight top N stops", elem_classes="msv-card")
                go_btn = gr.Button("🚀 Sort & visualise", variant="primary", size="lg", elem_id="sort-btn")
                status = gr.Markdown()
                with gr.Accordion("How it works", open=False, elem_classes="msv-card"):
                    gr.Markdown(HOW_IT_WORKS)
            with gr.Column(scale=3, min_width=360):
                view = gr.HTML(PLACEHOLDER, elem_classes="msv-card")
                with gr.Group(elem_classes="msv-card"):
                    step_slider = gr.Slider(0, 1, value=0, step=1, label="Step", interactive=False,
                                            elem_id="step-slider")
                    with gr.Row():
                        back_btn = gr.Button("⏮ Back")
                        play_btn = gr.Button("▶ Play", variant="primary", elem_id="play-btn")
                        pause_btn = gr.Button("⏸ Pause", elem_id="pause-btn")
                        next_btn = gr.Button("Next ⏭")
                    speed = gr.Slider(0.5, 5, value=1.5, step=0.5, label="Play speed (steps per second)")
                final = gr.Markdown(elem_classes="msv-card")

        timer = gr.Timer(1 / 1.5, active=False)

        sample_btn.click(fill_sample, None, text)
        random_btn.click(fill_random, [count, seed], text)
        go_btn.click(prepare, [text, top_n], [frames_state, step_slider, view, final, status, timer])
        # .input = only when the user drags the slider or types a step number (not when code moves it);
        # "always_last" skips the in-between values while dragging
        step_slider.input(show_step, [frames_state, step_slider, top_n], [view, final],
                          trigger_mode="always_last")
        top_n.change(show_step, [frames_state, step_slider, top_n], [view, final])
        back_btn.click(lambda f, s, n: move(f, s, -1, n), [frames_state, step_slider, top_n],
                       [step_slider, view, final])
        next_btn.click(lambda f, s, n: move(f, s, 1, n), [frames_state, step_slider, top_n],
                       [step_slider, view, final])
        play_btn.click(play, [frames_state, step_slider, speed, top_n], [step_slider, view, final, timer])
        pause_btn.click(lambda: gr.Timer(active=False), None, timer)
        speed.change(change_speed, speed, timer)
        timer.tick(tick, [frames_state, step_slider, top_n], [step_slider, view, final, timer])

    return demo


if __name__ == "__main__":
    # Render provides the port through the PORT environment variable
    port = int(os.environ.get("PORT", 7860))
    build_ui().launch(server_name="0.0.0.0", server_port=port)
