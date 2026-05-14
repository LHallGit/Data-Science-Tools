import json
import streamlit as st
from database import db


WORKOUT_TYPE_ICONS = {
    "fat_burning": "🔥",
    "athletic": "⚡",
    "upper_body": "💪",
    "lower_body": "🦵",
    "core": "🎯",
    "deload": "🌿",
    "custom": "⚙️",
}


def _last_done(template_id: int, history: list) -> str:
    for h in history:
        if h.get("template_id") == template_id:
            return h["completed_at"][:10]
    return "Never"


def _estimated_duration(t: dict) -> int:
    exercises = json.loads(t.get("exercises", "[]"))
    per_round = len(exercises) * (t["work_time"] + t["rest_time"])
    total = t["rounds"] * per_round + (t["rounds"] - 1) * t["rest_between_rounds"]
    return total // 60


def render():
    st.title("HIIT Workouts")
    st.caption("Select a workout to begin, or create a new one.")

    templates = db.get_all_templates()
    history = db.get_history(limit=50)

    col_new, col_ai = st.columns([1, 1])
    with col_new:
        if st.button("➕  New Workout", use_container_width=True):
            st.session_state["page"] = "workout_editor"
            st.session_state["editing_template_id"] = None
            st.rerun()
    with col_ai:
        if st.button("🤖  AI Planner", use_container_width=True):
            st.session_state["page"] = "ai_planner"
            st.rerun()

    st.divider()

    if not templates:
        st.info("No workouts yet. Create one above or let the AI build one for you.")
        return

    # Two-column card grid
    cols = st.columns(2)
    for i, t in enumerate(templates):
        exercises = json.loads(t.get("exercises", "[]"))
        icon = WORKOUT_TYPE_ICONS.get(t.get("workout_type", "custom"), "⚙️")
        duration = _estimated_duration(t)
        last = _last_done(t["id"], history)
        eq = "🔵 Weighted" if t.get("equipment_type") == "weighted" else "🟢 Bodyweight"

        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(f"### {icon} {t['name']}")
                if t.get("description"):
                    st.caption(t["description"])
                st.markdown(
                    f"⏱ ~{duration} min &nbsp;|&nbsp; 🔄 {t['rounds']} rounds &nbsp;|&nbsp; {eq}",
                    unsafe_allow_html=True,
                )
                st.caption(f"Last done: {last}")

                btn_col1, btn_col2, btn_col3 = st.columns(3)
                with btn_col1:
                    if st.button("▶ Start", key=f"start_{t['id']}", use_container_width=True, type="primary"):
                        st.session_state["page"] = "workout_timer"
                        st.session_state["active_template_id"] = t["id"]
                        st.rerun()
                with btn_col2:
                    if st.button("✏ Edit", key=f"edit_{t['id']}", use_container_width=True):
                        st.session_state["page"] = "workout_editor"
                        st.session_state["editing_template_id"] = t["id"]
                        st.rerun()
                with btn_col3:
                    if st.button("🗑", key=f"del_{t['id']}", use_container_width=True):
                        st.session_state[f"confirm_delete_{t['id']}"] = True

                if st.session_state.get(f"confirm_delete_{t['id']}"):
                    st.warning(f"Delete '{t['name']}'?")
                    dc1, dc2 = st.columns(2)
                    with dc1:
                        if st.button("Yes, delete", key=f"yes_{t['id']}", type="primary"):
                            db.delete_template(t["id"])
                            st.session_state.pop(f"confirm_delete_{t['id']}", None)
                            st.rerun()
                    with dc2:
                        if st.button("Cancel", key=f"no_{t['id']}"):
                            st.session_state.pop(f"confirm_delete_{t['id']}", None)
                            st.rerun()
