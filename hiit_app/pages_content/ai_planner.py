import json
import streamlit as st
from database import db
from utils.ai_client import generate_workout_suggestion
from utils.license import is_pro, upgrade_prompt


def render():
    st.title("🤖 AI Workout Planner")

    if not is_pro():
        st.caption("Intelligent workout scheduling based on your training history and muscle recovery.")
        upgrade_prompt("AI Workout Planner")
        return

    st.caption(
        "Describe the workout you want. The AI will analyse your recent history, "
        "check muscle fatigue, and build a tailored routine."
    )

    if st.button("← Back to Home"):
        st.session_state["page"] = "home"
        st.rerun()

    profile = db.get_profile()

    # Prefer API key from Streamlit secrets (cloud), fall back to profile setting (local)
    try:
        api_key = st.secrets.get("ANTHROPIC_API_KEY", "") or profile.get("api_key", "")
    except Exception:
        api_key = profile.get("api_key", "")

    if not api_key:
        st.warning(
            "No API key configured. Go to **Profile & Settings** and add your Anthropic API key."
        )
        if st.button("Go to Profile"):
            st.session_state["page"] = "profile"
            st.rerun()
        return

    all_exercises = db.get_all_exercises()
    recent_history = db.get_recent_history(days=14)

    # ── Request form ──────────────────────────────────────────────────────────
    with st.container(border=True):
        st.subheader("What kind of workout do you want?")
        user_request = st.text_area(
            "Describe your goal",
            placeholder=(
                "e.g. 'Fat burning session, I worked legs yesterday so avoid them today.' "
                "or 'Deload workout, full body but low intensity.' "
                "or 'Athletic all-rounder, push me hard!'"
            ),
            height=100,
        )

        equipment_type = st.radio(
            "Equipment for this session",
            ["bodyweight", "weighted"],
            format_func=lambda x: "🟢 Bodyweight Only" if x == "bodyweight" else "🔵 Dumbbells / Kettlebells",
            horizontal=True,
        )

        generate_btn = st.button("✨ Generate Workout", type="primary", use_container_width=True)

    # ── Generate ──────────────────────────────────────────────────────────────
    if generate_btn:
        if not user_request.strip():
            st.error("Please describe the workout you want.")
            return

        with st.spinner("Analysing your workout history and generating a routine..."):
            try:
                owned_equipment = db.get_owned_equipment()
                suggestion = generate_workout_suggestion(
                    user_request=user_request,
                    profile=profile,
                    recent_history=recent_history,
                    all_exercises=all_exercises,
                    equipment_type=equipment_type,
                    api_key=api_key,
                    owned_equipment=owned_equipment,
                )
                suggestion_id = db.insert_ai_suggestion(user_request, suggestion)
                st.session_state["ai_suggestion"] = suggestion
                st.session_state["ai_suggestion_id"] = suggestion_id
                st.session_state["ai_editing"] = False
            except json.JSONDecodeError:
                st.error("AI returned an unexpected format. Please try again.")
                return
            except Exception as e:
                st.error(f"Error contacting AI: {e}")
                return

    # ── Display suggestion ────────────────────────────────────────────────────
    suggestion = st.session_state.get("ai_suggestion")
    if not suggestion:
        return

    st.divider()
    st.subheader(f"💡 Suggested: {suggestion.get('workout_name', 'AI Workout')}")
    st.write(suggestion.get("description", ""))

    with st.expander("AI Reasoning", expanded=True):
        st.info(suggestion.get("reasoning", ""))

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Work", f"{suggestion.get('work_time', 20)}s")
    col2.metric("Rest", f"{suggestion.get('rest_time', 10)}s")
    col3.metric("Rounds", suggestion.get("rounds", 6))
    col4.metric("Round Break", f"{suggestion.get('rest_between_rounds', 60)}s")

    # ── Exercise list (editable) ───────────────────────────────────────────────
    ex_map = {e["id"]: e for e in all_exercises}
    ex_name_map = {e["name"]: e for e in all_exercises}

    if st.session_state.get("ai_editing"):
        st.subheader("Edit Exercise List")
        current_names = [
            ex.get("name", ex_map.get(ex.get("exercise_id"), {}).get("name", ""))
            for ex in suggestion.get("exercises", [])
        ]
        if "ai_edit_exercises" not in st.session_state:
            st.session_state["ai_edit_exercises"] = current_names[:]

        edited = st.session_state["ai_edit_exercises"]
        all_names = [e["name"] for e in all_exercises]

        for i, ex_name in enumerate(edited):
            c1, c2 = st.columns([4, 1])
            with c1:
                new_choice = st.selectbox(
                    f"Exercise {i + 1}", all_names,
                    index=all_names.index(ex_name) if ex_name in all_names else 0,
                    key=f"ai_ex_{i}",
                )
                edited[i] = new_choice
            with c2:
                st.write("")
                if st.button("✕", key=f"ai_rm_{i}"):
                    edited.pop(i)
                    st.rerun()

        add_col1, add_col2 = st.columns([4, 1])
        with add_col1:
            add_choice = st.selectbox("Add exercise", ["— select —"] + all_names, key="ai_add")
        with add_col2:
            st.write("")
            if st.button("Add ➕"):
                if add_choice != "— select —":
                    edited.append(add_choice)
                    st.rerun()

        if st.button("✅ Apply Changes", type="primary"):
            suggestion["exercises"] = [{"exercise_id": ex_name_map[n]["id"], "name": n} for n in edited if n in ex_name_map]
            st.session_state["ai_suggestion"] = suggestion
            st.session_state["ai_editing"] = False
            st.session_state.pop("ai_edit_exercises", None)
            st.rerun()
    else:
        st.subheader("Exercise Circuit")
        for i, ex in enumerate(suggestion.get("exercises", [])):
            name = ex.get("name", "")
            ex_data = ex_name_map.get(name, {})
            primary = json.loads(ex_data.get("muscles_primary", "[]")) if ex_data else []
            st.write(f"**{i + 1}. {name}**" + (f"  —  {', '.join(primary)}" if primary else ""))

    st.divider()

    # ── Action buttons ────────────────────────────────────────────────────────
    col_accept, col_edit, col_decline = st.columns(3)

    with col_accept:
        if st.button("✅ Accept & Save", type="primary", use_container_width=True):
            exercises = [ex.get("name", "") for ex in suggestion.get("exercises", [])]
            template_data = {
                "name": suggestion.get("workout_name", "AI Workout"),
                "description": suggestion.get("description", ""),
                "work_time": suggestion.get("work_time", 20),
                "rest_time": suggestion.get("rest_time", 10),
                "rounds": suggestion.get("rounds", 6),
                "rest_between_rounds": suggestion.get("rest_between_rounds", 60),
                "equipment_type": suggestion.get("equipment_type", "bodyweight"),
                "exercises": exercises,
                "workout_type": suggestion.get("workout_type", "custom"),
                "is_ai_generated": 1,
            }
            tid = db.insert_template(template_data)
            sid = st.session_state.get("ai_suggestion_id")
            if sid:
                db.update_ai_suggestion_status(sid, "accepted", tid)
            st.session_state.pop("ai_suggestion", None)
            st.session_state.pop("ai_suggestion_id", None)
            st.success(f"Workout '{template_data['name']}' saved!")
            st.session_state["page"] = "home"
            st.rerun()

    with col_edit:
        if st.button("✏️ Modify", use_container_width=True):
            st.session_state["ai_editing"] = not st.session_state.get("ai_editing", False)
            st.rerun()

    with col_decline:
        if st.button("✕ Decline", use_container_width=True):
            sid = st.session_state.get("ai_suggestion_id")
            if sid:
                db.update_ai_suggestion_status(sid, "declined")
            st.session_state.pop("ai_suggestion", None)
            st.session_state.pop("ai_suggestion_id", None)
            st.session_state.pop("ai_editing", None)
            st.session_state.pop("ai_edit_exercises", None)
            st.info("Suggestion declined. Enter a new request above.")
            st.rerun()
