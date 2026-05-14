import json
from datetime import datetime, timedelta
from collections import defaultdict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import db
from utils.exercises_data import MUSCLE_GROUPS


def render():
    st.title("Statistics & History")

    history = db.get_history(limit=200)
    all_exercises = db.get_all_exercises()
    ex_map = {e["name"]: e for e in all_exercises}

    if not history:
        st.info("No workout history yet. Complete a workout to see your stats here.")
        return

    # ── Summary metrics ────────────────────────────────────────────────────────
    total_workouts = len(history)
    total_minutes = sum(h["duration_seconds"] for h in history) // 60
    total_calories = sum(h.get("calories_burned", 0) for h in history)

    recent_30 = [
        h for h in history
        if datetime.fromisoformat(h["completed_at"]) >= datetime.now() - timedelta(days=30)
    ]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Workouts", total_workouts)
    col2.metric("Total Minutes", f"{total_minutes:,}")
    col3.metric("Total Calories", f"{total_calories:,.0f} kcal")
    col4.metric("Workouts (30d)", len(recent_30))

    st.divider()

    # ── Workout frequency heatmap ──────────────────────────────────────────────
    st.subheader("Workout Frequency (last 90 days)")

    today = datetime.now().date()
    start_date = today - timedelta(days=89)
    date_counts = defaultdict(int)
    for h in history:
        d = datetime.fromisoformat(h["completed_at"]).date()
        if d >= start_date:
            date_counts[d] += 1

    # Build 13-week grid (7 rows = days, 13 cols = weeks)
    weeks = []
    current = start_date - timedelta(days=start_date.weekday())  # Monday
    while current <= today:
        week = []
        for day_offset in range(7):
            d = current + timedelta(days=day_offset)
            week.append({"date": d, "count": date_counts.get(d, 0)})
        weeks.append(week)
        current += timedelta(weeks=1)

    z = [[w[day]["count"] if w[day]["date"] <= today else None for w in weeks] for day in range(7)]
    x_labels = [(weeks[i][0]["date"].strftime("%b %d") if i % 2 == 0 else "") for i in range(len(weeks))]
    y_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    fig_heat = go.Figure(
        go.Heatmap(
            z=z,
            x=x_labels,
            y=y_labels,
            colorscale=[[0, "#1a1a2e"], [0.5, "#e74c3c"], [1, "#f39c12"]],
            showscale=False,
            hovertemplate="%{text}<extra></extra>",
            text=[
                [
                    weeks[col][row]["date"].strftime("%b %d") + f": {weeks[col][row]['count']} workout(s)"
                    for col in range(len(weeks))
                ]
                for row in range(7)
            ],
        )
    )
    fig_heat.update_layout(
        height=180, margin=dict(l=40, r=10, t=10, b=10),
        plot_bgcolor="#0e1117", paper_bgcolor="#0e1117",
        font_color="white",
        yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    # ── Muscle group balance radar ─────────────────────────────────────────────
    st.subheader("Muscle Group Balance (last 30 days)")

    muscle_counts = defaultdict(int)
    for h in recent_30:
        exercises_done = json.loads(h.get("exercises_completed", "[]"))
        for ex_name in exercises_done:
            ex = ex_map.get(ex_name)
            if ex:
                primary = json.loads(ex.get("muscles_primary", "[]"))
                for m in primary:
                    muscle_counts[m] += 1

    radar_muscles = [m for m in MUSCLE_GROUPS if m not in ("Full Body", "Cardio")]
    radar_values = [muscle_counts.get(m, 0) for m in radar_muscles]

    if any(v > 0 for v in radar_values):
        fig_radar = go.Figure(
            go.Scatterpolar(
                r=radar_values + [radar_values[0]],
                theta=radar_muscles + [radar_muscles[0]],
                fill="toself",
                fillcolor="rgba(231, 76, 60, 0.3)",
                line=dict(color="#e74c3c", width=2),
                name="Muscle Usage",
            )
        )
        fig_radar.update_layout(
            polar=dict(
                radialaxis=dict(showticklabels=False, gridcolor="#333"),
                angularaxis=dict(gridcolor="#333"),
                bgcolor="#0e1117",
            ),
            height=420,
            margin=dict(l=60, r=60, t=40, b=40),
            paper_bgcolor="#0e1117",
            font_color="white",
            showlegend=False,
        )
        st.plotly_chart(fig_radar, use_container_width=True)
    else:
        st.info("Not enough data for muscle balance chart yet.")

    # ── Duration & calories trend ──────────────────────────────────────────────
    st.subheader("Duration & Calories Trend")

    df = pd.DataFrame([
        {
            "date": datetime.fromisoformat(h["completed_at"]).date(),
            "duration_min": h["duration_seconds"] / 60,
            "calories": h.get("calories_burned", 0),
            "workout": h["workout_name"],
        }
        for h in history
    ])
    df = df.sort_values("date")

    fig_trend = go.Figure()
    fig_trend.add_trace(go.Bar(
        x=df["date"], y=df["duration_min"],
        name="Duration (min)", marker_color="#3498db", opacity=0.7,
    ))
    fig_trend.add_trace(go.Scatter(
        x=df["date"], y=df["calories"],
        name="Calories (kcal)", mode="lines+markers",
        line=dict(color="#e74c3c", width=2),
        yaxis="y2",
    ))
    fig_trend.update_layout(
        height=350,
        margin=dict(l=40, r=40, t=20, b=40),
        paper_bgcolor="#0e1117", plot_bgcolor="#0e1117",
        font_color="white",
        yaxis=dict(title="Duration (min)", gridcolor="#222"),
        yaxis2=dict(title="Calories", overlaying="y", side="right", gridcolor="#222"),
        legend=dict(bgcolor="#0e1117"),
        barmode="group",
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    # ── Recent workout list ────────────────────────────────────────────────────
    st.subheader("Recent Workouts")
    for h in history[:20]:
        completed = datetime.fromisoformat(h["completed_at"])
        exercises_done = json.loads(h.get("exercises_completed", "[]"))
        unique_ex = list(dict.fromkeys(exercises_done))
        with st.expander(
            f"**{h['workout_name']}** — {completed.strftime('%a %d %b %Y, %H:%M')}"
        ):
            col1, col2, col3 = st.columns(3)
            col1.metric("Duration", f"{h['duration_seconds'] // 60}m {h['duration_seconds'] % 60}s")
            col2.metric("Rounds", h.get("rounds_completed", "?"))
            col3.metric("Calories", f"{h.get('calories_burned', 0):.0f} kcal")
            if unique_ex:
                st.write("**Exercises:** " + ", ".join(unique_ex))
            if h.get("notes"):
                st.write(f"**Notes:** {h['notes']}")
