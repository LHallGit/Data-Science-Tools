import json
import streamlit as st
from database import db
from utils.exercises_data import MUSCLE_GROUPS
from utils.license import is_pro, upgrade_prompt
from utils.animations import get_animation_html


def _equipment_badge(eq: str) -> str:
    colours = {"bodyweight": "🟢", "dumbbell": "🔵", "kettlebell": "🟠"}
    return colours.get(eq, "⚪") + " " + eq.title()


def render():
    st.title("Exercise Library")

    all_exercises = db.get_all_exercises()

    # ── Filters ───────────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    with col1:
        eq_filter = st.multiselect(
            "Equipment",
            ["bodyweight", "dumbbell", "kettlebell"],
            default=["bodyweight", "dumbbell", "kettlebell"],
        )
    with col2:
        muscle_filter = st.multiselect("Muscle Group", MUSCLE_GROUPS)
    with col3:
        diff_filter = st.multiselect(
            "Difficulty", ["beginner", "intermediate", "advanced"]
        )

    search = st.text_input("Search exercises", placeholder="e.g. squat")

    def matches(ex):
        primary = json.loads(ex.get("muscles_primary", "[]"))
        if eq_filter and ex["equipment"] not in eq_filter:
            return False
        if muscle_filter and not any(m in primary for m in muscle_filter):
            return False
        if diff_filter and ex["difficulty"] not in diff_filter:
            return False
        if search and search.lower() not in ex["name"].lower():
            return False
        return True

    filtered = [e for e in all_exercises if matches(e)]
    st.caption(f"{len(filtered)} exercises shown")

    # ── Table ─────────────────────────────────────────────────────────────────
    for ex in filtered:
        primary = json.loads(ex.get("muscles_primary", "[]"))
        secondary = json.loads(ex.get("muscles_secondary", "[]"))
        with st.expander(f"{_equipment_badge(ex['equipment'])}  **{ex['name']}**  — {ex['difficulty'].title()}"):
            col_anim, col_a, col_b = st.columns([1, 2, 1])
            with col_anim:
                st.components.v1.html(
                    get_animation_html(ex["name"], width=130, height=155, show_label=False),
                    height=160,
                )
            with col_a:
                st.write(f"**Description:** {ex.get('description', '—')}")
                st.write(f"**Primary muscles:** {', '.join(primary)}")
                if secondary:
                    st.write(f"**Secondary muscles:** {', '.join(secondary)}")
            with col_b:
                st.metric("MET Value", ex["met_value"])
                if ex.get("is_custom"):
                    if st.button("Delete", key=f"del_{ex['id']}", type="secondary"):
                        db.delete_exercise(ex["id"])
                        st.rerun()
                    if st.button("Edit", key=f"edit_{ex['id']}"):
                        st.session_state["edit_exercise_id"] = ex["id"]
                        st.rerun()

    st.divider()

    # ── Add / Edit form (Pro only) ────────────────────────────────────────────
    if not is_pro():
        upgrade_prompt("Adding custom exercises", compact=True)
        return

    edit_id = st.session_state.get("edit_exercise_id")
    edit_data = db.get_exercise_by_id(edit_id) if edit_id else None
    form_title = f"Edit: {edit_data['name']}" if edit_data else "Add New Exercise"

    with st.expander(form_title, expanded=bool(edit_data)):
        with st.form("exercise_form", clear_on_submit=True):
            name = st.text_input("Exercise Name", value=edit_data["name"] if edit_data else "")
            col1, col2, col3 = st.columns(3)
            with col1:
                equipment = st.selectbox(
                    "Equipment",
                    ["bodyweight", "dumbbell", "kettlebell"],
                    index=["bodyweight", "dumbbell", "kettlebell"].index(
                        edit_data.get("equipment", "bodyweight") if edit_data else "bodyweight"
                    ),
                )
            with col2:
                difficulty = st.selectbox(
                    "Difficulty",
                    ["beginner", "intermediate", "advanced"],
                    index=["beginner", "intermediate", "advanced"].index(
                        edit_data.get("difficulty", "intermediate") if edit_data else "intermediate"
                    ),
                )
            with col3:
                met_value = st.number_input(
                    "MET Value",
                    min_value=1.0, max_value=15.0, step=0.5,
                    value=float(edit_data.get("met_value", 5.0)) if edit_data else 5.0,
                )

            existing_primary = json.loads(edit_data.get("muscles_primary", "[]")) if edit_data else []
            existing_secondary = json.loads(edit_data.get("muscles_secondary", "[]")) if edit_data else []

            primary_muscles = st.multiselect(
                "Primary Muscles", MUSCLE_GROUPS, default=existing_primary
            )
            secondary_muscles = st.multiselect(
                "Secondary Muscles", MUSCLE_GROUPS, default=existing_secondary
            )
            description = st.text_area(
                "Description", value=edit_data.get("description", "") if edit_data else ""
            )

            col_save, col_cancel = st.columns(2)
            with col_save:
                submitted = st.form_submit_button("Save Exercise", type="primary")
            with col_cancel:
                cancelled = st.form_submit_button("Cancel")

        if submitted:
            if not name.strip():
                st.error("Exercise name is required.")
            elif not primary_muscles:
                st.error("Select at least one primary muscle group.")
            else:
                data = {
                    "name": name.strip(),
                    "muscles_primary": primary_muscles,
                    "muscles_secondary": secondary_muscles,
                    "equipment": equipment,
                    "difficulty": difficulty,
                    "met_value": met_value,
                    "description": description,
                    "is_custom": 1,
                }
                if edit_id:
                    db.update_exercise(edit_id, data)
                    st.session_state.pop("edit_exercise_id", None)
                    st.success("Exercise updated!")
                else:
                    db.insert_exercise(data)
                    st.success(f"'{name}' added to library!")
                st.rerun()

        if cancelled:
            st.session_state.pop("edit_exercise_id", None)
            st.rerun()
