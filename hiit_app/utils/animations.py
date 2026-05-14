"""
CSS-animated SVG exercise silhouettes for the HIIT Workout AI app.
Nike Training Club-style thick-stroke white figure on dark background.

Supports two render modes:
  render_animation()   — st.components.v1.html() iframe with JS clock-sync
                         (use for Workout Timer and Workout Editor: one at a time)
  get_animation_svg()  — inline HTML/SVG for st.markdown(unsafe_allow_html=True)
                         (use for Exercise Library: avoids one iframe per exercise)
"""

from __future__ import annotations
import streamlit as st

# ── Exercise → movement category ─────────────────────────────────────────────

_CATEGORY_MAP: dict[str, str] = {
    # squat
    "squat": "squat", "goblet squat": "squat", "sumo squat": "squat",
    "box squat": "squat", "front squat": "squat", "wall sit": "squat",
    "prisoner squat": "squat", "dumbbell squat": "squat",
    "overhead squat": "squat", "air squat": "squat",
    # lunge
    "lunge": "lunge", "reverse lunge": "lunge", "walking lunge": "lunge",
    "lateral lunge": "lunge", "curtsy lunge": "lunge",
    "dumbbell lunge": "lunge", "kettlebell lunge": "lunge",
    "split squat": "lunge", "bulgarian split squat": "lunge",
    # hinge
    "deadlift": "hinge", "romanian deadlift": "hinge", "rdl": "hinge",
    "good morning": "hinge", "hip hinge": "hinge",
    "single leg deadlift": "hinge", "dumbbell deadlift": "hinge",
    "kettlebell deadlift": "hinge", "stiff leg deadlift": "hinge",
    # push horizontal
    "push-up": "push_h", "push up": "push_h", "pushup": "push_h",
    "wide push-up": "push_h", "diamond push-up": "push_h",
    "decline push-up": "push_h", "incline push-up": "push_h",
    "dumbbell bench press": "push_h", "chest press": "push_h",
    "floor press": "push_h",
    # push vertical
    "overhead press": "push_v", "shoulder press": "push_v",
    "dumbbell overhead press": "push_v", "kettlebell press": "push_v",
    "arnold press": "push_v", "pike push-up": "push_v",
    "handstand push-up": "push_v",
    # pull
    "bent-over row": "pull", "dumbbell row": "pull", "kettlebell row": "pull",
    "inverted row": "pull", "pull-up": "pull", "chin-up": "pull",
    "face pull": "pull", "upright row": "pull", "band pull-apart": "pull",
    # plank / core isometric
    "plank": "plank", "side plank": "plank", "forearm plank": "plank",
    "hollow body hold": "plank", "mountain climber": "plank",
    "bear crawl": "plank", "ab rollout": "plank", "dead bug": "plank",
    # jump / plyometric
    "jump squat": "jump", "box jump": "jump", "jumping jack": "jump",
    "jump rope": "jump", "burpee": "jump", "broad jump": "jump",
    "tuck jump": "jump", "skater jump": "jump", "high knees": "jump",
    "sprint": "jump", "butt kicks": "jump",
    # rotation / core twist
    "russian twist": "rotation", "bicycle crunch": "rotation",
    "wood chop": "rotation", "windmill": "rotation",
    "pallof press": "rotation", "t-rotation": "rotation",
    # carry / swing / loaded movement
    "kettlebell swing": "carry", "dumbbell swing": "carry",
    "farmer carry": "carry", "suitcase carry": "carry",
    "overhead carry": "carry", "kettlebell clean": "carry",
    "kettlebell snatch": "carry", "thruster": "carry",
    "dumbbell thruster": "carry",
}

_KEYWORD_FALLBACK: list[tuple[list[str], str]] = [
    (["squat", "wall sit"], "squat"),
    (["lunge", "split squat"], "lunge"),
    (["deadlift", "rdl", "hinge", "good morning"], "hinge"),
    (["push", "chest press", "floor press", "dip"], "push_h"),
    (["overhead", "shoulder press", "pike", "handstand"], "push_v"),
    (["row", "pull", "chin", "band pull"], "pull"),
    (["plank", "hollow", "mountain climber", "rollout", "dead bug"], "plank"),
    (["jump", "hop", "burpee", "jack", "sprint", "run", "high knee", "butt kick"], "jump"),
    (["twist", "rotat", "chop", "bicycle", "windmill", "pallof"], "rotation"),
    (["swing", "carry", "clean", "snatch", "thruster"], "carry"),
]


def classify_exercise(name: str) -> str:
    """Return movement category for an exercise name."""
    lower = name.lower().strip()
    if lower in _CATEGORY_MAP:
        return _CATEGORY_MAP[lower]
    for keywords, cat in _KEYWORD_FALLBACK:
        if any(kw in lower for kw in keywords):
            return cat
    return "squat"


# ── SVG drawing primitives ────────────────────────────────────────────────────

def _head(cx: int, cy: int, r: int = 13) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="white" stroke="none"/>'


def _ln(x1: int, y1: int, x2: int, y2: int) -> str:
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>'


def _grp(cls: str, *parts: str) -> str:
    return (
        f'<g class="{cls}" stroke="white" stroke-width="11" '
        f'stroke-linecap="round" stroke-linejoin="round" fill="none">'
        + "".join(parts) + "</g>"
    )


def _standing(cls: str, hy: int = 22) -> str:
    """Generic upright standing pose."""
    hx = 80
    return _grp(
        cls,
        _head(hx, hy),
        _ln(hx, hy + 13, hx, hy + 88),            # spine
        _ln(hx, hy + 28, hx - 28, hy + 68),        # L upper arm
        _ln(hx - 28, hy + 68, hx - 32, hy + 100),  # L forearm
        _ln(hx, hy + 28, hx + 28, hy + 68),        # R upper arm
        _ln(hx + 28, hy + 68, hx + 32, hy + 100),  # R forearm
        _ln(hx - 10, hy + 88, hx - 13, hy + 148),  # L thigh
        _ln(hx - 13, hy + 148, hx - 15, hy + 200), # L shin
        _ln(hx + 10, hy + 88, hx + 13, hy + 148),  # R thigh
        _ln(hx + 13, hy + 148, hx + 15, hy + 200), # R shin
    )


# ── Pose pairs for each movement category ────────────────────────────────────

def _poses_squat() -> str:
    p1 = _standing("p1")
    p2 = _grp(
        "p2",
        _head(80, 62),
        _ln(80, 75, 80, 138),               # spine (shorter, slight lean)
        _ln(80, 98, 44, 112), _ln(44, 112, 22, 120),   # L arm forward
        _ln(80, 98, 116, 112), _ln(116, 112, 138, 120), # R arm forward
        _ln(70, 138, 42, 170), _ln(42, 170, 50, 210),   # L leg (knee wide)
        _ln(90, 138, 118, 170), _ln(118, 170, 110, 210),# R leg (knee wide)
    )
    return p1 + p2


def _poses_lunge() -> str:
    p1 = _standing("p1")
    p2 = _grp(
        "p2",
        _head(80, 28),
        _ln(80, 41, 80, 114),               # spine
        _ln(80, 60, 54, 100), _ln(54, 100, 48, 132),  # L arm
        _ln(80, 60, 106, 100), _ln(106, 100, 112, 132),# R arm
        _ln(70, 114, 48, 162), _ln(48, 162, 54, 212),  # L front leg (bent)
        _ln(90, 114, 114, 170), _ln(114, 170, 120, 218),# R back leg
    )
    return p1 + p2


def _poses_hinge() -> str:
    p1 = _standing("p1")
    p2 = _grp(
        "p2",
        _head(112, 56),
        _ln(112, 69, 66, 126),              # spine (angled ~50° forward)
        _ln(90, 88, 78, 130), _ln(78, 130, 72, 164),  # L arm hanging
        _ln(88, 96, 80, 138), _ln(80, 138, 76, 170),  # R arm hanging
        _ln(58, 126, 52, 182), _ln(52, 182, 48, 228),  # L leg (slight knee bend)
        _ln(74, 128, 78, 184), _ln(78, 184, 74, 228),  # R leg
    )
    return p1 + p2


def _poses_push_h() -> str:
    # Side view — figure diagonal, head top-right, feet bottom-left
    p1 = _grp(                              # high plank: arms extended
        "p1",
        _head(118, 57),
        _ln(118, 70, 38, 190),              # body line
        _ln(105, 83, 122, 112), _ln(122, 112, 130, 130),  # R arm
        _ln(95, 94, 78, 120), _ln(78, 120, 72, 138),      # L arm
        _ln(38, 190, 26, 210), _ln(38, 190, 50, 212),     # feet
    )
    p2 = _grp(                              # low pushup: elbows bent
        "p2",
        _head(116, 72),
        _ln(116, 85, 36, 200),
        _ln(105, 97, 116, 124), _ln(116, 124, 118, 144),  # R arm bent
        _ln(94, 107, 78, 132), _ln(78, 132, 72, 150),     # L arm bent
        _ln(36, 200, 24, 218), _ln(36, 200, 48, 220),
    )
    return p1 + p2


def _poses_push_v() -> str:
    # Overhead press: elbows at 90° → arms extended overhead
    p1 = _grp(
        "p1",
        _head(80, 22),
        _ln(80, 35, 80, 108),
        _ln(80, 52, 44, 72), _ln(44, 72, 40, 44),     # L arm: elbow out, hand up
        _ln(80, 52, 116, 72), _ln(116, 72, 120, 44),   # R arm
        _ln(70, 108, 66, 168), _ln(66, 168, 64, 222),
        _ln(90, 108, 94, 168), _ln(94, 168, 96, 222),
    )
    p2 = _grp(
        "p2",
        _head(80, 22),
        _ln(80, 35, 80, 108),
        _ln(80, 50, 63, 18), _ln(63, 18, 61, 4),       # L arm straight up
        _ln(80, 50, 97, 18), _ln(97, 18, 99, 4),        # R arm straight up
        _ln(70, 108, 66, 168), _ln(66, 168, 64, 222),
        _ln(90, 108, 94, 168), _ln(94, 168, 96, 222),
    )
    return p1 + p2


def _poses_pull() -> str:
    # Row: arms extended → elbows pulled back
    p1 = _grp(
        "p1",
        _head(82, 30),
        _ln(82, 43, 78, 112),               # spine (slight forward lean)
        _ln(80, 62, 46, 72), _ln(46, 72, 22, 78),      # L arm extended fwd
        _ln(80, 62, 114, 72), _ln(114, 72, 138, 78),   # R arm extended fwd
        _ln(70, 112, 66, 170), _ln(66, 170, 62, 224),
        _ln(90, 112, 94, 170), _ln(94, 170, 98, 224),
    )
    p2 = _grp(
        "p2",
        _head(82, 30),
        _ln(82, 43, 78, 112),
        _ln(80, 62, 50, 70), _ln(50, 70, 64, 58),      # L arm: elbow pulled back
        _ln(80, 62, 110, 70), _ln(110, 70, 96, 58),    # R arm: elbow pulled back
        _ln(70, 112, 66, 170), _ln(66, 170, 62, 224),
        _ln(90, 112, 94, 170), _ln(94, 170, 98, 224),
    )
    return p1 + p2


def _poses_plank() -> str:
    # Forearm plank — held with very subtle breathing shift
    p1 = _grp(
        "p1",
        _head(116, 60),
        _ln(116, 73, 36, 192),
        _ln(105, 80, 116, 108), _ln(116, 108, 126, 124),  # R forearm
        _ln(96, 90, 82, 116), _ln(82, 116, 74, 132),      # L forearm
        _ln(36, 192, 24, 212), _ln(36, 192, 48, 214),
    )
    p2 = _grp(                              # barely different — breathing hold
        "p2",
        _head(116, 62),
        _ln(116, 75, 36, 196),
        _ln(105, 82, 116, 110), _ln(116, 110, 126, 126),
        _ln(96, 92, 82, 118), _ln(82, 118, 74, 134),
        _ln(36, 196, 24, 214), _ln(36, 196, 48, 216),
    )
    return p1 + p2


def _poses_jump() -> str:
    # Crouch/load → jump with arms overhead, knees tucked
    p1 = _grp(
        "p1",
        _head(80, 58),
        _ln(80, 71, 80, 138),
        _ln(80, 90, 114, 118), _ln(114, 118, 128, 148),  # arms back (load)
        _ln(80, 90, 46, 118), _ln(46, 118, 32, 148),
        _ln(70, 138, 48, 168), _ln(48, 168, 56, 210),    # L leg bent
        _ln(90, 138, 112, 168), _ln(112, 168, 104, 210), # R leg bent
    )
    p2 = _grp(
        "p2",
        _head(80, 20),
        _ln(80, 33, 80, 102),
        _ln(80, 50, 61, 17), _ln(61, 17, 59, 4),          # L arm up
        _ln(80, 50, 99, 17), _ln(99, 17, 101, 4),          # R arm up
        _ln(72, 102, 54, 135), _ln(54, 135, 66, 162),     # L knee tuck
        _ln(88, 102, 106, 135), _ln(106, 135, 94, 162),   # R knee tuck
    )
    return p1 + p2


def _poses_rotation() -> str:
    # Torso rotation: arms sweep left → right
    p1 = _grp(
        "p1",
        _head(80, 22),
        _ln(80, 35, 80, 108),
        _ln(80, 65, 40, 55), _ln(40, 55, 18, 64),         # arms pointing left
        _ln(80, 65, 108, 78), _ln(108, 78, 120, 94),
        _ln(70, 108, 66, 168), _ln(66, 168, 64, 222),
        _ln(90, 108, 94, 168), _ln(94, 168, 96, 222),
    )
    p2 = _grp(
        "p2",
        _head(80, 22),
        _ln(80, 35, 80, 108),
        _ln(80, 65, 120, 55), _ln(120, 55, 142, 64),      # arms pointing right
        _ln(80, 65, 52, 78), _ln(52, 78, 40, 94),
        _ln(70, 108, 66, 168), _ln(66, 168, 64, 222),
        _ln(90, 108, 94, 168), _ln(94, 168, 96, 222),
    )
    return p1 + p2


def _poses_carry() -> str:
    # Kettlebell swing: backswing (hip hinge, arms between legs) → float up
    p1 = _grp(
        "p1",
        _head(108, 54),
        _ln(108, 67, 68, 122),              # spine (forward lean)
        _ln(87, 86, 73, 120), _ln(73, 120, 62, 152),  # arms together (weight)
        _ln(68, 122, 60, 180), _ln(60, 180, 52, 226),
        _ln(82, 124, 88, 180), _ln(88, 180, 84, 226),
    )
    p2 = _grp(
        "p2",
        _head(80, 22),
        _ln(80, 35, 80, 108),
        _ln(80, 60, 50, 56), _ln(50, 56, 33, 70),    # L arm fwd-up (weight)
        _ln(80, 60, 110, 56), _ln(110, 56, 127, 70), # R arm fwd-up
        _ln(70, 108, 66, 168), _ln(66, 168, 64, 222),
        _ln(90, 108, 94, 168), _ln(94, 168, 96, 222),
    )
    return p1 + p2


def _poses_rest() -> str:
    # Standing still; slight arm raise for breathing feel
    p1 = _standing("p1")
    p2 = _grp(
        "p2",
        _head(80, 22),
        _ln(80, 35, 80, 108),
        _ln(80, 28, 46, 58), _ln(46, 58, 40, 90),    # L arm slightly raised
        _ln(80, 28, 114, 58), _ln(114, 58, 120, 90), # R arm slightly raised
        _ln(70, 108, 66, 168), _ln(66, 168, 64, 222),
        _ln(90, 108, 94, 168), _ln(94, 168, 96, 222),
    )
    return p1 + p2


_POSES: dict[str, object] = {
    "squat": _poses_squat,
    "lunge": _poses_lunge,
    "hinge": _poses_hinge,
    "push_h": _poses_push_h,
    "push_v": _poses_push_v,
    "pull": _poses_pull,
    "plank": _poses_plank,
    "jump": _poses_jump,
    "rotation": _poses_rotation,
    "carry": _poses_carry,
    "rest": _poses_rest,
}

_PHASE_BORDER: dict[str, str] = {
    "work": "#c0392b",
    "rest": "#1a6b5a",
    "between_rounds": "#1a3a6b",
    "prepare": "#555555",
    "preview": "#2a2a2a",
}

_PHASE_DURATION_MS: dict[str, int] = {
    "work": 1800,
    "rest": 3200,
    "between_rounds": 3000,
    "prepare": 2500,
    "preview": 2200,
}


# ── Public API ────────────────────────────────────────────────────────────────

def get_animation_html(
    exercise_name: str,
    phase: str = "work",
    width: int = 160,
    show_label: bool = True,
) -> str:
    """
    Return a full self-contained HTML document for st.components.v1.html().
    Uses JS to sync animation phase with wall-clock time so it appears
    continuous across Streamlit's 500 ms autorefresh.
    """
    category = classify_exercise(exercise_name) if exercise_name else "rest"
    poses = _POSES.get(category, _poses_squat)()
    dur_ms = _PHASE_DURATION_MS.get(phase, 2000)
    border = _PHASE_BORDER.get(phase, "#444")
    svg_h = int(width * 1.5)

    label_html = ""
    if show_label and exercise_name:
        label_html = (
            f'<div style="color:rgba(255,255,255,0.72);font-size:11px;'
            f'letter-spacing:2px;font-weight:600;margin-top:6px;'
            f'font-family:system-ui,sans-serif;text-transform:uppercase;'
            f'text-align:center;max-width:{width}px;'
            f'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
            f'{exercise_name}</div>'
        )

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:transparent;
  display:flex;justify-content:center;align-items:flex-start;}}
.wrap{{display:inline-flex;flex-direction:column;align-items:center;
  background:rgba(10,10,10,0.9);border-radius:14px;
  border:2px solid {border};padding:10px 8px 8px;}}
.p1{{animation:f1 {dur_ms}ms ease-in-out infinite}}
.p2{{animation:f2 {dur_ms}ms ease-in-out infinite}}
@keyframes f1{{0%,38%{{opacity:1}}50%,88%{{opacity:0}}100%{{opacity:1}}}}
@keyframes f2{{0%,38%{{opacity:0}}50%,88%{{opacity:1}}100%{{opacity:0}}}}
</style></head><body>
<div class="wrap">
<svg viewBox="0 0 160 240" width="{width}" height="{svg_h}"
     xmlns="http://www.w3.org/2000/svg">{poses}</svg>
{label_html}
</div>
<script>
(function(){{
  var ms={dur_ms};
  var off=-(Date.now()%ms);
  document.querySelectorAll('.p1,.p2').forEach(function(el){{
    el.style.animationDelay=off+'ms';
  }});
}})();
</script>
</body></html>"""


def get_animation_svg(
    exercise_name: str,
    uid: str,
    width: int = 85,
) -> str:
    """
    Return inline HTML (style + SVG) for st.markdown(unsafe_allow_html=True).
    Uses a unique uid to avoid CSS class collisions when many exercises are shown.
    """
    category = classify_exercise(exercise_name) if exercise_name else "rest"
    poses_raw = _POSES.get(category, _poses_squat)()
    # Make class names unique per exercise
    safe_uid = "".join(c if c.isalnum() else "_" for c in uid)
    poses = (
        poses_raw
        .replace('class="p1"', f'class="u{safe_uid}p1"')
        .replace('class="p2"', f'class="u{safe_uid}p2"')
    )
    svg_h = int(width * 1.5)
    dur_ms = _PHASE_DURATION_MS["preview"]

    return (
        f'<style>'
        f'.u{safe_uid}p1{{animation:f1_{safe_uid} {dur_ms}ms ease-in-out infinite}}'
        f'.u{safe_uid}p2{{animation:f2_{safe_uid} {dur_ms}ms ease-in-out infinite}}'
        f'@keyframes f1_{safe_uid}{{0%,38%{{opacity:1}}50%,88%{{opacity:0}}100%{{opacity:1}}}}'
        f'@keyframes f2_{safe_uid}{{0%,38%{{opacity:0}}50%,88%{{opacity:1}}100%{{opacity:0}}}}'
        f'</style>'
        f'<svg viewBox="0 0 160 240" width="{width}" height="{svg_h}" '
        f'style="background:rgba(255,255,255,0.04);border-radius:8px;display:block;" '
        f'xmlns="http://www.w3.org/2000/svg">{poses}</svg>'
    )


def render_animation(
    exercise_name: str,
    phase: str = "work",
    width: int = 160,
    show_label: bool = True,
) -> None:
    """Render animation as a Streamlit iframe component with a stable key."""
    html = get_animation_html(exercise_name, phase, width, show_label)
    label_h = 30 if (show_label and exercise_name) else 0
    total_h = int(width * 1.5) + label_h + 30   # svg + label + padding
    key = f"anim__{exercise_name}__{phase}"
    st.components.v1.html(html, height=total_h, scrolling=False)
