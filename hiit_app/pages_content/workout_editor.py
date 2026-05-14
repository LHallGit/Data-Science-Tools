import json
import streamlit as st
from database import db
from utils.license import is_pro, upgrade_prompt
from utils.animations import render_animation


WORKOUT_TYPES = ["fat_burning", "athletic", "upper_body", "lower_body", "core", "deload", "custom"]


def _duration_preview(work_time, rest_time, rounds, rest_between, num_exercises) -> str:
    per_round = num_exercises * (work_time + rest_time)
    total = rounds * per_round + max(0, rounds - 1) * rest_between
    return f"~{total // 60} min {total % 60} sec"


def render():
    template_id = st.session_state.get("editing_template_id")
    template = db.get_template(template_id) if template_id else None

    # Free users can edit existing templates but cannot create new ones
    if not template_id and not is_pro():
        st.title("New Workout")
        if st.button("← Back to Home"):
            st.session_state["page"] = "home"
            st.rerun()
        upgrade_prompt("Creating custom workouts")
        return

    st.title("Edit Workout" if template else "New Workout")

    if st.button("← Back to Home"):
        st.session_state["page"] = "home"
        st.rerun()

    # ── Defaults ──────────────────────────────────────────────────────────────
    def _d(key, default):
        return template.get(key, default) if template else default

    # ── Basic Settings ────────────────────────────────────────────────────────
    with st.container(border=True):
        st.subheader("Workout Details")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Workout Name", value=_d("name", "My Workout"))
            workout_type = st.selectbox(
                "Workout Type",
                WORKOUT_TYPES,
                format_func=lambda x: x.replace("_", " ").title(),
                index=WORKOUT_TYPES.index(_d("workout_type", "custom")),
            )
        with col2:
            description = st.text_area(
                "Description (optional)", value=_d("description", ""), height=100
            )

    # ── Timer Settings ────────────────────────────────────────────────────────
    with st.container(border=True):
        st.subheader("Timer Settings")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            work_time = st.number_input(
                "Work (seconds)", min_value=5, max_value=120,
                value=int(_d("work_time", 20)), step=5,
            )
        with col2:
            rest_time = st.number_input(
                "Rest (seconds)", min_value=5, max_value=120,
                value=int(_d("rest_time", 10)), step=5,
            )
        with col3:
            rounds = st.number_input(
                "Rounds", min_value=1, max_value=20,
                value=int(_d("rounds", 6)), step=1,
            )
        with col4:
            rest_between = st.number_input(
                "Rest Between Rounds (sec)", min_value=0, max_value=300,
                value=int(_d("rest_between_rounds", 60)), step=10,
            )

        equipment_type = st.radio(
            "Equipment",
            ["bodyweight", "weighted"],
            format_func=lambda x: "🟢 Bodyweight Only" if x == "bodyweight" else "🔵 Dumbbells / Kettlebells",
            index=0 if _d("equipment_type", "bodyweight") == "bodyweight" else 1,
            horizontal=True,
        )

    # ── Exercise Selection ────────────────────────────────────────────────────
    with st.container(border=True):
        st.subheader("Exercise Circuit")

        if equipment_type == "bodyweight":
            available = db.get_exercises_by_equipment(["bodyweight"])
        else:
            owned = db.get_owned_equipment()
            available = db.get_exercises_by_equipment(owned if owned else ["bodyweight"])

        exercise_names = [e["name"] for e in available]

        # Load current exercise list from template (names, not IDs)
        if "current_exercises" not in st.session_state or st.session_state.get("_editor_template_id") != template_id:
            if template:
                saved = json.loads(template.get("exercises", "[]"))
                # Support both name-lists and id-lists (legacy)
                if saved and isinstance(saved[0], int):
                    ex_map = {e["id"]: e["name"] for e in available}
                    saved = [ex_map.get(eid, "") for eid in saved if eid in ex_map]
                st.session_state["current_exercises"] = saved
            else:
                st.session_state["current_exercises"] = []
            st.session_state["_editor_template_id"] = template_id

        current = st.session_state["current_exercises"]

        # Add exercise
        col_add1, col_add2 = st.columns([3, 1])
        with col_add1:
            add_choice = st.selectbox(
                "Add exercise to circuit",
                ["— select —"] + exercise_names,
                key="add_exercise_choice",
            )
        with col_add2:
            st.write("")
            st.write("")
            if st.button("Add ➕", use_container_width=True):
                if add_choice != "— select —":
                    st.session_state["current_exercises"].append(add_choice)
                    st.rerun()

        # Preview animation for the selected exercise
        if add_choice != "— select —":
            _, prev_col, _ = st.columns([2, 1, 2])
            with prev_col:
                render_animation(add_choice, phase="preview", width=110, show_label=True)

        # Current circuit list
        if not current:
            st.info("No exercises added yet. Add some above.")
        else:
            st.write(f"**Circuit** ({len(current)} exercises):")
            for idx, ex_name in enumerate(current):
                c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
                with c1:
                    st.write(f"{idx + 1}. {ex_name}")
                with c2:
                    if idx > 0 and st.button("↑", key=f"up_{idx}"):
                        current[idx - 1], current[idx] = current[idx], current[idx - 1]
                        st.rerun()
                with c3:
                    if idx < len(current) - 1 and st.button("↓", key=f"dn_{idx}"):
                        current[idx], current[idx + 1] = current[idx + 1], current[idx]
                        st.rerun()
                with c4:
                    if st.button("✕", key=f"rm_{idx}"):
                        current.pop(idx)
                        st.rerun()

        if current:
            st.info(
                f"Total workout time: {_duration_preview(work_time, rest_time, rounds, rest_between, len(current))}"
            )

    # ── Save ──────────────────────────────────────────────────────────────────
    st.divider()
    col_save, col_cancel = st.columns(2)
    with col_save:
        if st.button("💾  Save Workout", type="primary", use_container_width=True):
            if not name.strip():
                st.error("Please enter a workout name.")
            elif len(st.session_state["current_exercises"]) == 0:
                st.error("Add at least one exercise.")
            else:
                data = {
                    "name": name.strip(),
                    "description": description,
                    "work_time": int(work_time),
                    "rest_time": int(rest_time),
                    "rounds": int(rounds),
                    "rest_between_rounds": int(rest_between),
                    "equipment_type": equipment_type,
                    "exercises": st.session_state["current_exercises"],
                    "workout_type": workout_type,
                }
                if template_id:
                    db.update_template(template_id, data)
                    st.success("Workout updated!")
                else:
                    db.insert_template(data)
                    st.success("Workout created!")

                # Clean up editor state
                st.session_state.pop("current_exercises", None)
                st.session_state.pop("_editor_template_id", None)
                st.session_state["page"] = "home"
                st.rerun()

    with col_cancel:
        if st.button("Cancel", use_container_width=True):
            st.session_state.pop("current_exercises", None)
            st.session_state.pop("_editor_template_id", None)
            st.session_state["page"] = "home"
            st.rerun()
