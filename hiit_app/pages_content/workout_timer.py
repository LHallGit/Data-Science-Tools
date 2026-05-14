"""
Workout timer page.
State is stored in st.session_state['timer'] and advanced each autorefresh.
Audio is injected as a zero-height HTML component only when phase changes.
"""

import json
import time as time_module
from datetime import datetime

import streamlit as st
from streamlit_autorefresh import st_autorefresh

from database import db
from utils.ai_client import calculate_calories
from utils.animations import render_animation

# ── Audio helpers ─────────────────────────────────────────────────────────────

def _audio_html(phase: str) -> str:
    """Return an invisible HTML snippet that plays a beep for the given phase."""
    if phase == "work":
        # Two high beeps
        script = """
        function beep(f,d,t){setTimeout(()=>{
            var c=new(window.AudioContext||window.webkitAudioContext)();
            var o=c.createOscillator();var g=c.createGain();
            o.connect(g);g.connect(c.destination);
            o.frequency.value=f;
            g.gain.setValueAtTime(0.5,c.currentTime);
            g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+d);
            o.start(c.currentTime);o.stop(c.currentTime+d);
        },t*1000);}
        beep(880,0.25,0); beep(880,0.25,0.3);
        """
    elif phase == "rest":
        # One low beep
        script = """
        function beep(f,d,t){setTimeout(()=>{
            var c=new(window.AudioContext||window.webkitAudioContext)();
            var o=c.createOscillator();var g=c.createGain();
            o.connect(g);g.connect(c.destination);
            o.frequency.value=f;
            g.gain.setValueAtTime(0.5,c.currentTime);
            g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+d);
            o.start(c.currentTime);o.stop(c.currentTime+d);
        },t*1000);}
        beep(440,0.4,0);
        """
    elif phase == "between_rounds":
        script = """
        function beep(f,d,t){setTimeout(()=>{
            var c=new(window.AudioContext||window.webkitAudioContext)();
            var o=c.createOscillator();var g=c.createGain();
            o.connect(g);g.connect(c.destination);
            o.frequency.value=f;
            g.gain.setValueAtTime(0.5,c.currentTime);
            g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+d);
            o.start(c.currentTime);o.stop(c.currentTime+d);
        },t*1000);}
        beep(550,0.3,0); beep(440,0.4,0.4);
        """
    elif phase == "countdown":
        script = """
        function beep(f,d,t){setTimeout(()=>{
            var c=new(window.AudioContext||window.webkitAudioContext)();
            var o=c.createOscillator();var g=c.createGain();
            o.connect(g);g.connect(c.destination);
            o.frequency.value=f;
            g.gain.setValueAtTime(0.3,c.currentTime);
            g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+d);
            o.start(c.currentTime);o.stop(c.currentTime+d);
        },t*1000);}
        beep(660,0.08,0);
        """
    elif phase == "complete":
        script = """
        function beep(f,d,t){setTimeout(()=>{
            var c=new(window.AudioContext||window.webkitAudioContext)();
            var o=c.createOscillator();var g=c.createGain();
            o.connect(g);g.connect(c.destination);
            o.frequency.value=f;
            g.gain.setValueAtTime(0.6,c.currentTime);
            g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+d);
            o.start(c.currentTime);o.stop(c.currentTime+d);
        },t*1000);}
        beep(523,0.2,0); beep(659,0.2,0.25); beep(784,0.4,0.5);
        """
    else:
        script = ""
    return f"<script>{script}</script>"


def _inject_audio(phase: str):
    st.components.v1.html(_audio_html(phase), height=1)


# ── Timer state helpers ───────────────────────────────────────────────────────

def _init_timer(template: dict, exercises: list):
    ex_names = json.loads(template.get("exercises", "[]"))
    if not ex_names:
        return

    st.session_state["timer"] = {
        "running": True,
        "phase": "prepare",        # prepare → work → rest → between_rounds → complete
        "phase_start": time_module.time(),
        "round_num": 1,
        "exercise_idx": 0,
        "workout_start": time_module.time(),
        "exercises": ex_names,
        "config": {
            "work_time": template["work_time"],
            "rest_time": template["rest_time"],
            "rounds": template["rounds"],
            "rest_between_rounds": template["rest_between_rounds"],
        },
        "template_id": template["id"],
        "workout_name": template["name"],
        "exercises_done": [],        # names of all exercises completed
        "rounds_completed": 0,
        "paused_elapsed": 0.0,       # seconds elapsed when paused
        "last_audio_key": "",
    }


def _next_exercise(timer: dict) -> str:
    """Return a human-readable label for the next thing coming up after the current phase."""
    phase = timer["phase"]
    exercises = timer["exercises"]
    idx = timer["exercise_idx"]
    cfg = timer["config"]
    round_num = timer["round_num"]
    total_rounds = cfg["rounds"]

    if phase == "prepare":
        return exercises[0] if exercises else ""

    if phase == "work":
        if idx < len(exercises) - 1:
            return exercises[idx + 1]
        if round_num < total_rounds:
            return f"Round break → {exercises[0]}"
        return "Last exercise!"

    if phase == "rest":
        next_idx = idx + 1
        if next_idx < len(exercises):
            return exercises[next_idx]
        return "Round break" if round_num < total_rounds else "Final set!"

    if phase == "between_rounds":
        return exercises[0]

    return ""


def _phase_duration(timer: dict) -> float:
    cfg = timer["config"]
    p = timer["phase"]
    if p == "prepare":
        return 5.0
    if p == "work":
        return float(cfg["work_time"])
    if p == "rest":
        return float(cfg["rest_time"])
    if p == "between_rounds":
        return float(cfg["rest_between_rounds"])
    return 0.0


def _elapsed(timer: dict) -> float:
    if not timer["running"]:
        return timer["paused_elapsed"]
    return time_module.time() - timer["phase_start"]


def _advance_phase(timer: dict):
    """Move timer to the next phase/exercise/round in-place."""
    cfg = timer["config"]
    phase = timer["phase"]

    if phase == "prepare":
        timer["phase"] = "work"
        timer["phase_start"] = time_module.time()
        timer["paused_elapsed"] = 0.0
        return

    if phase == "work":
        ex_name = timer["exercises"][timer["exercise_idx"]]
        timer["exercises_done"].append(ex_name)

        is_last_exercise = timer["exercise_idx"] >= len(timer["exercises"]) - 1
        is_last_round = timer["round_num"] >= cfg["rounds"]

        if is_last_exercise and is_last_round:
            timer["rounds_completed"] = timer["round_num"]
            timer["phase"] = "complete"
            timer["running"] = False
        elif is_last_exercise:
            timer["phase"] = "between_rounds"
            timer["phase_start"] = time_module.time()
            timer["paused_elapsed"] = 0.0
        else:
            timer["phase"] = "rest"
            timer["phase_start"] = time_module.time()
            timer["paused_elapsed"] = 0.0
        return

    if phase == "rest":
        timer["exercise_idx"] += 1
        timer["phase"] = "work"
        timer["phase_start"] = time_module.time()
        timer["paused_elapsed"] = 0.0
        return

    if phase == "between_rounds":
        timer["round_num"] += 1
        timer["rounds_completed"] = timer["round_num"] - 1
        timer["exercise_idx"] = 0
        timer["phase"] = "work"
        timer["phase_start"] = time_module.time()
        timer["paused_elapsed"] = 0.0
        return


# ── Completion ────────────────────────────────────────────────────────────────

def _save_workout(timer: dict, notes: str, profile: dict, all_exercises: list):
    started_at = datetime.fromtimestamp(timer["workout_start"]).isoformat()
    completed_at = datetime.now().isoformat()
    duration = int(time_module.time() - timer["workout_start"])
    calories = calculate_calories(timer["exercises_done"], all_exercises, duration, profile.get("weight_kg", 75))

    db.insert_history({
        "template_id": timer.get("template_id"),
        "workout_name": timer["workout_name"],
        "started_at": started_at,
        "completed_at": completed_at,
        "duration_seconds": duration,
        "exercises_completed": timer["exercises_done"],
        "rounds_completed": timer["rounds_completed"],
        "calories_burned": calories,
        "notes": notes,
    })
    return calories, duration


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    template_id = st.session_state.get("active_template_id")
    template = db.get_template(template_id) if template_id else None

    if not template:
        st.error("No workout selected.")
        if st.button("← Back"):
            st.session_state["page"] = "home"
            st.rerun()
        return

    profile = db.get_profile()
    all_exercises = db.get_all_exercises()

    # ── Initialise timer on first load ────────────────────────────────────────
    if "timer" not in st.session_state or st.session_state["timer"].get("template_id") != template_id:
        _init_timer(template, all_exercises)

    timer = st.session_state["timer"]

    # ── Workout complete screen ───────────────────────────────────────────────
    if timer["phase"] == "complete":
        audio_key = "complete"
        if timer.get("last_audio_key") != audio_key:
            timer["last_audio_key"] = audio_key
            _inject_audio("complete")

        st.balloons()
        st.title("🎉 Workout Complete!")
        duration = int(time_module.time() - timer["workout_start"])
        calories = calculate_calories(timer["exercises_done"], all_exercises, duration, profile.get("weight_kg", 75))

        col1, col2, col3 = st.columns(3)
        col1.metric("Duration", f"{duration // 60}m {duration % 60}s")
        col2.metric("Rounds Completed", timer["rounds_completed"])
        col3.metric("Calories Burned", f"{calories} kcal")

        notes = st.text_area("Workout notes (optional)", placeholder="How did it feel?")

        col_save, col_discard = st.columns(2)
        with col_save:
            if st.button("💾 Save & Go Home", type="primary", use_container_width=True):
                _save_workout(timer, notes, profile, all_exercises)
                st.session_state.pop("timer", None)
                st.session_state["page"] = "home"
                st.rerun()
        with col_discard:
            if st.button("Discard & Go Home", use_container_width=True):
                st.session_state.pop("timer", None)
                st.session_state["page"] = "home"
                st.rerun()
        return

    # ── Auto-refresh every 500ms ───────────────────────────────────────────────
    st_autorefresh(interval=500, limit=None, key="workout_autorefresh")

    # ── Advance phase if time expired ─────────────────────────────────────────
    if timer["running"]:
        elapsed = _elapsed(timer)
        duration = _phase_duration(timer)
        if elapsed >= duration:
            _advance_phase(timer)
            st.rerun()

    # ── Audio on phase change ─────────────────────────────────────────────────
    audio_key = f"{timer['phase']}_{timer['round_num']}_{timer['exercise_idx']}"
    if timer.get("last_audio_key") != audio_key:
        timer["last_audio_key"] = audio_key
        _inject_audio(timer["phase"])

    # Countdown beep at 3, 2, 1 for work/rest phases
    elapsed_now = _elapsed(timer)
    dur_now = _phase_duration(timer)
    remaining = max(0.0, dur_now - elapsed_now)
    countdown_key = f"cd_{audio_key}_{int(remaining)}"
    if timer["phase"] in ("work", "rest", "prepare") and int(remaining) in (3, 2, 1):
        if timer.get("last_countdown_key") != countdown_key:
            timer["last_countdown_key"] = countdown_key
            _inject_audio("countdown")

    # ── CSS for the timer display ─────────────────────────────────────────────
    cfg = timer["config"]
    phase = timer["phase"]

    if phase == "work":
        bg_colour = "#c0392b"
        phase_label = "WORK"
    elif phase == "rest":
        bg_colour = "#1a6b5a"
        phase_label = "REST"
    elif phase == "between_rounds":
        bg_colour = "#1a3a6b"
        phase_label = "ROUND BREAK"
    else:
        bg_colour = "#444"
        phase_label = "GET READY"

    exercise_idx = timer["exercise_idx"]
    exercises = timer["exercises"]
    current_exercise = exercises[exercise_idx] if phase in ("work", "rest") else ""
    next_exercise = _next_exercise(timer)
    round_num = timer["round_num"]
    total_rounds = cfg["rounds"]

    next_html = (
        f'<div class="next-exercise">NEXT &nbsp;→&nbsp; {next_exercise}</div>'
        if next_exercise
        else '<div class="next-exercise">&nbsp;</div>'
    )

    st.markdown(
        f"""
        <style>
        .timer-box {{
            background: {bg_colour};
            border-radius: 16px;
            padding: 40px 20px;
            text-align: center;
            margin-bottom: 16px;
        }}
        .phase-label {{
            font-size: 22px;
            font-weight: 700;
            letter-spacing: 6px;
            color: rgba(255,255,255,0.85);
            margin-bottom: 8px;
        }}
        .exercise-name {{
            font-size: 38px;
            font-weight: 800;
            color: white;
            margin-bottom: 12px;
            min-height: 50px;
        }}
        .countdown-number {{
            font-size: 100px;
            font-weight: 900;
            color: white;
            line-height: 1;
            font-family: 'Courier New', monospace;
        }}
        .next-exercise {{
            font-size: 20px;
            font-weight: 600;
            color: rgba(255,255,255,0.65);
            margin-top: 16px;
            letter-spacing: 1px;
        }}
        .round-info {{
            font-size: 18px;
            color: rgba(255,255,255,0.75);
            margin-top: 10px;
        }}
        </style>
        <div class="timer-box">
            <div class="phase-label">{phase_label}</div>
            <div class="exercise-name">{current_exercise}</div>
            <div class="countdown-number">{int(remaining):02d}</div>
            {next_html}
            <div class="round-info">Round {round_num} / {total_rounds}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Progress bar ──────────────────────────────────────────────────────────
    progress = min(1.0, elapsed_now / max(dur_now, 1))
    st.progress(progress)

    # ── Exercise animation ────────────────────────────────────────────────────
    if phase == "work":
        anim_name = current_exercise
        anim_phase = "work"
    elif phase == "rest":
        next_idx = exercise_idx + 1
        anim_name = exercises[next_idx] if next_idx < len(exercises) else exercises[0]
        anim_phase = "rest"
    elif phase == "between_rounds":
        anim_name = exercises[0]
        anim_phase = "between_rounds"
    else:  # prepare
        anim_name = exercises[0] if exercises else ""
        anim_phase = "prepare"

    if anim_name:
        _, anim_col, _ = st.columns([1, 2, 1])
        with anim_col:
            render_animation(anim_name, anim_phase, width=160, show_label=False)

    # ── Exercise circuit overview (always visible) ────────────────────────────
    circuit_items = []
    for i, ex in enumerate(exercises):
        if i < exercise_idx or (i == exercise_idx and phase not in ("work",)):
            marker = "✓"
            style = "color:#aaa; text-decoration:line-through;"
        elif i == exercise_idx and phase == "work":
            marker = "▶"
            style = "color:white; font-weight:700;"
        else:
            marker = f"{i + 1}."
            style = "color:#ccc;"
        circuit_items.append(f'<span style="{style}">{marker} {ex}</span>')

    st.markdown(
        "<div style='display:flex; flex-wrap:wrap; gap:14px; margin:8px 0 4px 0; font-size:15px;'>"
        + "".join(circuit_items)
        + "</div>",
        unsafe_allow_html=True,
    )

    # ── Controls ──────────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)

    with col1:
        label = "▶ Resume" if not timer["running"] else "⏸ Pause"
        if st.button(label, use_container_width=True):
            if timer["running"]:
                timer["paused_elapsed"] = _elapsed(timer)
                timer["running"] = False
            else:
                timer["phase_start"] = time_module.time() - timer["paused_elapsed"]
                timer["running"] = True
            st.rerun()

    with col2:
        if st.button("⏭ Skip", use_container_width=True):
            _advance_phase(timer)
            st.rerun()

    with col3:
        if st.button("✕ Quit", use_container_width=True):
            if st.session_state.get("confirm_quit"):
                st.session_state.pop("timer", None)
                st.session_state.pop("confirm_quit", None)
                st.session_state["page"] = "home"
                st.rerun()
            else:
                st.session_state["confirm_quit"] = True

    if st.session_state.get("confirm_quit"):
        st.warning("Are you sure you want to quit without saving?")
        qc1, qc2 = st.columns(2)
        with qc1:
            if st.button("Yes, quit"):
                st.session_state.pop("timer", None)
                st.session_state.pop("confirm_quit", None)
                st.session_state["page"] = "home"
                st.rerun()
        with qc2:
            if st.button("Keep going"):
                st.session_state.pop("confirm_quit", None)
                st.rerun()
