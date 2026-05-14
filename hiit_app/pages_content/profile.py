import streamlit as st
from database import db
from utils.exercises_data import DEFAULT_INVENTORY, EQUIPMENT_DISPLAY


def render():
    st.title("Profile & Settings")

    profile = db.get_profile()

    with st.form("profile_form"):
        st.subheader("Personal Details")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Name", value=profile.get("name", "User"))
            weight_kg = st.number_input(
                "Weight (kg)", min_value=30.0, max_value=250.0,
                value=float(profile.get("weight_kg", 75.0)), step=0.5,
            )
            age = st.number_input(
                "Age", min_value=10, max_value=100,
                value=int(profile.get("age", 30)), step=1,
            )
        with col2:
            sex = st.selectbox(
                "Sex", ["male", "female"],
                index=0 if profile.get("sex", "male") == "male" else 1,
            )
            fitness_level = st.selectbox(
                "Fitness Level",
                ["beginner", "intermediate", "advanced"],
                index=["beginner", "intermediate", "advanced"].index(
                    profile.get("fitness_level", "intermediate")
                ),
            )

        st.subheader("Workout Preferences")
        goal_options = [
            "fat_burning", "athletic", "muscle_tone", "endurance", "general_fitness"
        ]
        goal_labels = [g.replace("_", " ").title() for g in goal_options]
        current_goal = profile.get("primary_goal", "fat_burning")
        goal_idx = goal_options.index(current_goal) if current_goal in goal_options else 0

        primary_goal = st.selectbox(
            "Primary Goal", options=goal_options,
            format_func=lambda x: x.replace("_", " ").title(),
            index=goal_idx,
        )
        preferred_duration = st.slider(
            "Preferred Workout Duration (minutes)",
            min_value=10, max_value=60,
            value=int(profile.get("preferred_duration", 20)), step=5,
        )

        st.subheader("API Configuration")
        api_key = st.text_input(
            "Anthropic API Key",
            value=profile.get("api_key", ""),
            type="password",
            help="Get your key at console.anthropic.com",
        )

        submitted = st.form_submit_button("Save Profile", type="primary")

    if submitted:
        db.save_profile({
            "name": name,
            "weight_kg": weight_kg,
            "age": age,
            "sex": sex,
            "fitness_level": fitness_level,
            "primary_goal": primary_goal,
            "preferred_duration": preferred_duration,
            "api_key": api_key,
        })
        st.success("Profile saved!")
        st.rerun()

    # ── Equipment Inventory ───────────────────────────────────────────────────
    st.divider()
    st.subheader("Equipment Inventory")
    st.caption(
        "Tick the equipment you own. The workout editor and AI planner will only "
        "suggest exercises that match your inventory."
    )

    inventory = db.get_inventory()
    inv_map = {item["equipment_name"]: item for item in inventory}

    col1, col2 = st.columns(2)
    for i, (eq_name, display_name, _default) in enumerate(DEFAULT_INVENTORY):
        item = inv_map.get(eq_name, {})
        is_owned = bool(item.get("is_owned", 0))
        locked = eq_name == "bodyweight"  # bodyweight always owned

        with (col1 if i % 2 == 0 else col2):
            new_val = st.checkbox(
                display_name,
                value=True if locked else is_owned,
                disabled=locked,
                key=f"inv_{eq_name}",
            )
            if not locked and new_val != is_owned:
                db.set_equipment_owned(eq_name, new_val)
                st.rerun()
