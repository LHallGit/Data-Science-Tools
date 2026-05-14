"""
HIIT Workout AI App
Run with: streamlit run app.py
"""

import json
import streamlit as st

from database import db
from utils.exercises_data import DEFAULT_EXERCISES, DEFAULT_TEMPLATES, DEFAULT_INVENTORY

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="HIIT Workout AI",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global dark theme CSS ──────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Dark background */
    .stApp { background-color: #0e1117; }

    /* Sidebar */
    section[data-testid="stSidebar"] { background-color: #1a1a2e; }
    section[data-testid="stSidebar"] .stRadio label { font-size: 15px; }

    /* Cards */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 12px !important;
        border: 1px solid #2a2a3e !important;
    }

    /* Buttons */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #e74c3c, #c0392b);
        border: none;
        border-radius: 8px;
        color: white;
        font-weight: 700;
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #c0392b, #a93226);
    }

    /* Metric cards */
    [data-testid="stMetric"] { background: #1a1a2e; border-radius: 8px; padding: 10px; }

    /* Hide Streamlit branding */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Password protection (only active when APP_PASSWORD secret is set) ─────────

def _check_password() -> bool:
    """Return True if the user is authenticated or no password is configured."""
    try:
        app_password = st.secrets.get("APP_PASSWORD", "")
    except Exception:
        return True  # Local mode — no secrets file, skip auth

    if not app_password:
        return True  # Cloud mode but no password configured

    if st.session_state.get("_authenticated"):
        return True

    # Centre the login form
    _, col, _ = st.columns([1, 2, 1])
    with col:
        st.markdown("## 🏋️ HIIT Workout AI")
        st.markdown("---")
        with st.form("auth_form"):
            pwd = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Open App", type="primary", use_container_width=True)
        if submitted:
            if pwd == app_password:
                st.session_state["_authenticated"] = True
                st.rerun()
            else:
                st.error("Incorrect password. Try again.")
    return False


if not _check_password():
    st.stop()

# ── Database init ──────────────────────────────────────────────────────────────
db.init_db()

# Seed exercises and default templates on first run
if not db.exercises_seeded():
    for ex in DEFAULT_EXERCISES:
        try:
            db.insert_exercise(ex)
        except Exception:
            pass  # duplicate name, skip

    all_ex = db.get_all_exercises()
    ex_name_to_id = {e["name"]: e["id"] for e in all_ex}

    for tmpl in DEFAULT_TEMPLATES:
        valid_exercises = [n for n in tmpl["exercises"] if n in ex_name_to_id]
        tmpl_copy = dict(tmpl)
        tmpl_copy["exercises"] = valid_exercises
        try:
            db.insert_template(tmpl_copy)
        except Exception:
            pass
else:
    # Add any new exercises that weren't in the original seed (equipment update)
    existing_names = {e["name"] for e in db.get_all_exercises()}
    for ex in DEFAULT_EXERCISES:
        if ex["name"] not in existing_names:
            try:
                db.insert_exercise(ex)
            except Exception:
                pass

# Seed equipment inventory on first run (or if new items were added)
if not db.inventory_seeded():
    db.seed_inventory(DEFAULT_INVENTORY)
else:
    # Add any new equipment types not yet in the inventory
    existing_inv = {item["equipment_name"] for item in db.get_inventory()}
    new_items = [item for item in DEFAULT_INVENTORY if item[0] not in existing_inv]
    if new_items:
        db.seed_inventory(new_items)

# ── Navigation ────────────────────────────────────────────────────────────────
if "page" not in st.session_state:
    st.session_state["page"] = "home"

with st.sidebar:
    st.markdown("## 🏋️ HIIT Workout AI")
    st.divider()

    pages = {
        "home":             "🏠  Workouts",
        "workout_editor":   "✏️  Workout Editor",
        "exercise_library": "📚  Exercise Library",
        "ai_planner":       "🤖  AI Planner",
        "statistics":       "📊  Statistics",
        "profile":          "👤  Profile & Settings",
    }

    for page_key, label in pages.items():
        # During an active workout, lock navigation away from the timer
        if st.session_state.get("page") == "workout_timer" and page_key != "workout_timer":
            continue  # hide other nav items during workout
        if st.button(label, key=f"nav_{page_key}", use_container_width=True):
            if page_key != "workout_editor":
                st.session_state.pop("editing_template_id", None)
                st.session_state.pop("current_exercises", None)
                st.session_state.pop("_editor_template_id", None)
            st.session_state["page"] = page_key
            st.rerun()

    st.divider()
    profile = db.get_profile()
    st.caption(f"👤 {profile.get('name', 'User')}")
    st.caption(f"🎯 {profile.get('primary_goal', 'fat_burning').replace('_', ' ').title()}")
    st.caption(f"💪 {profile.get('fitness_level', 'intermediate').title()}")

# ── Mobile-friendly top navigation bar ───────────────────────────────────────
# Renders in the main content area so it is always accessible on iOS/mobile
# where the sidebar is collapsed and invisible.
if st.session_state.get("page") != "workout_timer":
    st.markdown(
        """
        <style>
        /* Compact top-nav buttons */
        div[data-testid="stHorizontalBlock"]:has(button[data-testid^="baseButton-"][key^="mnav_"]) button {
            padding: 6px 2px !important;
            font-size: 12px !important;
            line-height: 1.2 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    _nav_items = [
        ("home",             "🏠", "Home"),
        ("workout_editor",   "✏️", "Editor"),
        ("exercise_library", "📚", "Library"),
        ("ai_planner",       "🤖", "AI"),
        ("statistics",       "📊", "Stats"),
        ("profile",          "👤", "Profile"),
    ]
    _nav_cols = st.columns(len(_nav_items))
    for _col, (_page_key, _icon, _label) in zip(_nav_cols, _nav_items):
        with _col:
            _active = st.session_state.get("page") == _page_key
            if st.button(
                f"{_icon} {_label}",
                key=f"mnav_{_page_key}",
                use_container_width=True,
                type="primary" if _active else "secondary",
            ):
                if _page_key != "workout_editor":
                    st.session_state.pop("editing_template_id", None)
                    st.session_state.pop("current_exercises", None)
                    st.session_state.pop("_editor_template_id", None)
                st.session_state["page"] = _page_key
                st.rerun()
    st.divider()

# ── Page routing ──────────────────────────────────────────────────────────────
page = st.session_state["page"]

if page == "home":
    from pages_content import home
    home.render()

elif page == "workout_editor":
    from pages_content import workout_editor
    workout_editor.render()

elif page == "workout_timer":
    from pages_content import workout_timer
    workout_timer.render()

elif page == "exercise_library":
    from pages_content import exercise_library
    exercise_library.render()

elif page == "ai_planner":
    from pages_content import ai_planner
    ai_planner.render()

elif page == "statistics":
    from pages_content import statistics
    statistics.render()

elif page == "profile":
    from pages_content import profile
    profile.render()
