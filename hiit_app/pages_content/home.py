import json
import streamlit as st
from database import db
from utils.license import is_pro, upgrade_prompt, FREE_TEMPLATE_LIMIT, PAYMENT_LINK, PRO_PRICE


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
    pro = is_pro()

    st.title("HIIT Workouts")
    if pro:
        st.caption("Select a workout to begin, or create a new one.")
    else:
        st.caption(
            f"**Free tier** — {FREE_TEMPLATE_LIMIT} workouts included. "
            f"[Upgrade to Pro]({PAYMENT_LINK}) for unlimited workouts + AI planning."
        )

    templates = db.get_all_templates()
    history = db.get_history(limit=50)

    col_new, col_ai = st.columns([1, 1])
    with col_new:
        if st.button("➕  New Workout", use_container_width=True, disabled=not pro):
            st.session_state["page"] = "workout_editor"
            st.session_state["editing_template_id"] = None
            st.rerun()
        if not pro:
            st.caption("🔒 Pro only")
    with col_ai:
        if st.button("🤖  AI Planner", use_container_width=True, disabled=not pro):
            st.session_state["page"] = "ai_planner"
            st.rerun()
        if not pro:
            st.caption("🔒 Pro only")

    st.divider()

    if not templates:
        st.info("No workouts yet. Create one above or let the AI build one for you.")
        return

    # Free tier: first N templates are accessible, rest show a locked card
    unlocked = templates if pro else templates[:FREE_TEMPLATE_LIMIT]
    locked = [] if pro else templates[FREE_TEMPLATE_LIMIT:]

    cols = st.columns(2)

    # ── Unlocked templates ────────────────────────────────────────────────────
    for i, t in enumerate(unlocked):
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

    # ── Locked templates (free tier only) ─────────────────────────────────────
    offset = len(unlocked)
    for i, t in enumerate(locked):
        icon = WORKOUT_TYPE_ICONS.get(t.get("workout_type", "custom"), "⚙️")
        duration = _estimated_duration(t)

        with cols[(offset + i) % 2]:
            st.markdown(
                f"""
                <div style="
                    border: 1px solid #333;
                    border-radius: 12px;
                    padding: 16px;
                    opacity: 0.5;
                    position: relative;
                    margin-bottom: 8px;
                ">
                    <div style="font-size:18px; font-weight:700; color:white; margin-bottom:4px;">
                        🔒 {icon} {t['name']}
                    </div>
                    <div style="font-size:13px; color:#aaa;">⏱ ~{duration} min</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Show a single upgrade CTA if there are locked templates
    if locked:
        st.divider()
        upgrade_prompt(f"{len(locked)} more workout{'s' if len(locked) > 1 else ''} locked")
