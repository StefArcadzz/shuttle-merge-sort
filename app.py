"""
Shuttle Stop Crowd Ranking - a visual Merge Sort simulator (CISC 121 project).

Problem : rank campus shuttle stops by crowd_count (highest first) so an extra
          shuttle can be sent where it is needed most.
Algorithm: Merge Sort, implemented by hand (no sorted(), list.sort(), etc.).

Layout of this file
  1. Data helpers      - parsing/validating user input, random + sample data
  2. Merge Sort        - the algorithm, which also records "frames" for the animation
  3. Rendering         - turns one frame into an HTML bar chart
  4. Gradio UI         - the interactive app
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

ROLE_COLOURS = {
    "idle": "#cbd5e1",
    "range": "#cbd5e1",
    "left": "#60a5fa",
    "right": "#fb923c",
    "compare": "#facc15",
    "placed": "#4ade80",
    "done": "#22c55e",
}

LEGEND = (
    '<div style="display:flex;flex-wrap:wrap;gap:12px;font-size:13px;margin:6px 0 10px">'
    '<span><b style="color:#60a5fa">&#9632;</b> left half</span>'
    '<span><b style="color:#fb923c">&#9632;</b> right half</span>'
    '<span><b style="color:#facc15">&#9632;</b> being compared</span>'
    '<span><b style="color:#4ade80">&#9632;</b> already merged in order</span>'
    '<span><b style="color:#94a3b8">&#9632;</b> not involved right now</span>'
    "</div>"
)


def escape(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def render_frame(frame, step, total):
    """Draw one frame as horizontal bars (bar length = crowd_count)."""
    items, roles = frame["items"], frame["roles"]
    biggest = max([s["crowd"] for s in items] + [1])

    rows = []
    for position, (stop, role) in enumerate(zip(items, roles), start=1):
        width = max(2, round(100 * stop["crowd"] / biggest))
        colour = ROLE_COLOURS[role]
        outline = "outline:3px solid #ca8a04;" if role == "compare" else ""
        rows.append(
            '<div style="display:flex;align-items:center;gap:8px;margin:3px 0;'
            'transition:all .3s">'
            f'<div style="width:26px;text-align:right;color:#64748b;font-size:12px">{position}</div>'
            f'<div style="width:170px;font-size:13px;white-space:nowrap;overflow:hidden;'
            f'text-overflow:ellipsis" title="{escape(stop["name"])}">{escape(stop["name"])}</div>'
            '<div style="flex:1;background:#f1f5f9;border-radius:4px">'
            f'<div style="width:{width}%;background:{colour};{outline}border-radius:4px;'
            f'padding:2px 6px;font-size:12px;color:#0f172a;box-sizing:border-box;'
            f'transition:width .3s">{stop["crowd"]}</div></div></div>'
        )

    kind = frame.get("kind", "")
    sound = ",".join(str(c) for c in frame.get("sound", []))
    progress = round(100 * (step + 1) / max(total, 1))
    level = f" &middot; recursion level {frame['depth']}" if kind in ("split", "merged") else ""

    # Invisible marker read by the sound-effects script (see SOUND_JS).
    # data-step makes every step unique, so the same sound is not replayed by accident.
    marker = (f'<div class="sfx-marker" style="display:none" data-kind="{kind}" '
              f'data-sound="{sound}" data-max="{biggest}" data-step="{step}-{total}"></div>')

    return (
        f'<div style="font-family:sans-serif">{marker}'
        '<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px">'
        f'<div style="font-weight:600">Step {step + 1} of {total}{level}</div>'
        f'<div style="font-size:13px;color:#475569">Comparisons so far: '
        f'<b>{frame.get("comparisons", 0)}</b></div></div>'
        '<div style="height:6px;background:#e2e8f0;border-radius:3px;margin-bottom:8px">'
        f'<div style="height:6px;width:{progress}%;background:#3b82f6;border-radius:3px;'
        'transition:width .3s"></div></div>'
        f'<div style="background:#eff6ff;border-left:4px solid #3b82f6;padding:8px 10px;'
        f'margin-bottom:6px;border-radius:4px">{escape(frame["message"])}</div>'
        f"{LEGEND}{''.join(rows)}</div>"
    )


_error_count = itertools.count(1)   # makes each error box unique so its sound always plays


def render_error(errors):
    """Red box listing every input problem (also triggers the 'error' sound)."""
    items = "".join(f"<li>{escape(e)}</li>" for e in errors)
    return (
        '<div style="font-family:sans-serif">'
        '<div class="sfx-marker" style="display:none" data-kind="error" data-sound="" '
        f'data-max="1" data-step="error-{next(_error_count)}"></div>'
        '<div style="background:#fef2f2;border-left:4px solid #ef4444;padding:10px 12px;border-radius:4px">'
        f'<b>Please fix the input:</b><ul style="margin:6px 0 0 18px">{items}</ul></div></div>'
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
# 4. GRADIO UI
# ---------------------------------------------------------------------------

INSTRUCTIONS = """
## Shuttle Stop Crowd Ranking - Merge Sort visualiser
**What it does:** ranks campus shuttle stops from busiest to quietest so you know where to send an extra shuttle,
and shows every step of **Merge Sort** while it works.

**How to use it**
1. Type stops below, one per line as `stop_name, crowd_count` (or click **Load sample** / **Random data**).
2. Click **Sort & visualise**.
3. Press **Play** (and **Pause**), or use **Next / Back** and the slider to move through the steps.
   Change the speed with the slider. Turn on your sound: each step has its own sound effect.
"""


# Sound effects, made in the browser with the Web Audio API (no sound files needed).
# The script watches the page for a new ".sfx-marker" (added by render_frame /
# render_error) and plays a short sound for that kind of step:
#   split   - soft downward swoosh        compare - two blips, pitch = the two crowds
#   place   - pluck, pitch = crowd placed merged  - two-note rising chime
#   done    - little fanfare              error   - low buzz
# Busier stops sound higher, so you can "hear" the ranking take shape.
SOUND_JS = """
<script>
(function () {
  let ctx = null;
  let lastStep = null;

  function audio() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }
  // Browsers only allow sound after the user clicks or types once.
  ["pointerdown", "keydown"].forEach(function (ev) {
    window.addEventListener(ev, audio, { once: true, capture: true });
  });

  function soundOn() {
    const box = document.querySelector("#sfx-toggle input");
    return !box || box.checked;
  }

  function tone(freq, start, dur, type, vol, endFreq) {
    const c = audio(); if (!c) return;
    const t = c.currentTime + start;
    const osc = c.createOscillator(), gain = c.createGain();
    osc.type = type || "sine";
    osc.frequency.setValueAtTime(freq, t);
    if (endFreq) osc.frequency.exponentialRampToValueAtTime(endFreq, t + dur);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(vol || 0.15, t + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(gain).connect(c.destination);
    osc.start(t); osc.stop(t + dur + 0.02);
  }

  // crowd 0 -> 220 Hz, biggest crowd -> 880 Hz (two octaves)
  function pitch(crowd, max) { return 220 * Math.pow(2, 2 * crowd / Math.max(max, 1)); }

  function play(kind, values, max) {
    if (kind === "start")   tone(440, 0, 0.12, "sine", 0.08);
    if (kind === "split")   tone(520, 0, 0.14, "triangle", 0.07, 260);
    if (kind === "compare") { tone(pitch(values[0], max), 0, 0.07, "sine", 0.12);
                              tone(pitch(values[1], max), 0.09, 0.07, "sine", 0.12); }
    if (kind === "place")   tone(pitch(values[0], max), 0, 0.12, "triangle", 0.16);
    if (kind === "merged")  { tone(660, 0, 0.12, "sine", 0.1); tone(990, 0.1, 0.16, "sine", 0.1); }
    if (kind === "done")    [523, 659, 784, 1047].forEach(function (f, i) {
                              tone(f, i * 0.11, i === 3 ? 0.4 : 0.14, "triangle", 0.14); });
    if (kind === "error")   { tone(150, 0, 0.18, "sawtooth", 0.08); tone(110, 0.2, 0.25, "sawtooth", 0.08); }
  }

  function check() {
    const m = document.querySelector(".sfx-marker");
    if (!m || m.dataset.step === lastStep) return;
    lastStep = m.dataset.step;
    if (!soundOn()) return;
    const values = (m.dataset.sound || "").split(",").filter(Boolean).map(Number);
    play(m.dataset.kind, values, Number(m.dataset.max || 1));
  }

  function start() { new MutationObserver(check).observe(document.body, { childList: true, subtree: true }); }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
</script>
"""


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
            return "", ""
        step = max(0, min(int(step), len(frames) - 1))
        html = render_frame(frames[step], step, len(frames))
        last = frames[-1]
        final = render_ranking(last["items"], top_n, last.get("comparisons")) if step == len(frames) - 1 else ""
        return html, final

    # Each button returns the new step AND its drawing in one reply, so every
    # step needs only one trip to the server (keeps Play smooth on a slow host).
    def move(frames, step, delta, top_n):
        if not frames:
            return 0, "", ""
        new = max(0, min(int(step) + delta, len(frames) - 1))
        return (new, *show_step(frames, new, top_n))

    def tick(frames, step, top_n):
        """Called by the timer while playing: advance one step, stop at the end."""
        if not frames:
            return 0, "", "", gr.Timer(active=False)
        nxt = min(int(step) + 1, len(frames) - 1)
        keep_going = nxt < len(frames) - 1
        return (nxt, *show_step(frames, nxt, top_n), gr.Timer(active=keep_going))

    def play(frames, step, speed, top_n):
        interval = 1.0 / max(float(speed), 0.1)   # steps per second -> seconds per step
        if not frames:
            return step, "", "", gr.Timer(active=False)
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

    with gr.Blocks(title="Shuttle Stop Ranking - Merge Sort", head=SOUND_JS) as demo:
        gr.Markdown(INSTRUCTIONS)
        frames_state = gr.State([])

        with gr.Row():
            with gr.Column(scale=2):
                text = gr.Textbox(
                    label="Stops (one per line: stop_name, crowd_count)",
                    lines=10,
                    value=stops_to_text(load_sample_stops()),
                    info=f"Up to {MAX_STOPS} stops. crowd_count must be a whole number from 0 to {MAX_CROWD}.",
                )
                with gr.Row():
                    sample_btn = gr.Button("Load sample")
                    count = gr.Slider(3, 20, value=8, step=1, label="Random: number of stops")
                    seed = gr.Number(label="Random: seed (optional)", value=None, precision=0)
                    random_btn = gr.Button("Random data")
                top_n = gr.Slider(1, 10, value=3, step=1, label="Highlight top N stops")
                go_btn = gr.Button("Sort & visualise", variant="primary")
                status = gr.Markdown()
            with gr.Column(scale=3):
                view = gr.HTML(label="Visualisation")
                step_slider = gr.Slider(0, 1, value=0, step=1, label="Step", interactive=False)
                with gr.Row():
                    back_btn = gr.Button("Back")
                    play_btn = gr.Button("Play", variant="secondary")
                    pause_btn = gr.Button("Pause")
                    next_btn = gr.Button("Next")
                with gr.Row():
                    speed = gr.Slider(0.5, 5, value=1.5, step=0.5, label="Play speed (steps per second)")
                    sound = gr.Checkbox(value=True, label="Sound effects", elem_id="sfx-toggle",
                                        info="Busier stops play higher notes.")
                final = gr.Markdown()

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
