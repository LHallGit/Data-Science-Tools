import json
from datetime import datetime
from typing import Optional

import anthropic

from utils.exercises_data import MUSCLE_RECOVERY_HOURS, MUSCLE_GROUPS


def _calculate_fatigue(recent_history: list, all_exercises: list) -> dict:
    """Return 0-100 fatigue score per muscle group based on recent workout history."""
    exercise_map = {e["name"]: e for e in all_exercises}
    fatigue = {mg: 0.0 for mg in MUSCLE_GROUPS}
    now = datetime.now()

    for workout in recent_history:
        completed_at = datetime.fromisoformat(workout["completed_at"])
        hours_ago = (now - completed_at).total_seconds() / 3600

        exercises_done = json.loads(workout.get("exercises_completed", "[]"))
        for ex_name in exercises_done:
            ex = exercise_map.get(ex_name)
            if not ex:
                continue
            primary = json.loads(ex.get("muscles_primary", "[]"))
            for muscle in primary:
                recovery = MUSCLE_RECOVERY_HOURS.get(muscle, 48)
                if hours_ago < recovery:
                    score = (1 - hours_ago / recovery) * 100
                    fatigue[muscle] = max(fatigue[muscle], score)

    return {k: round(v, 1) for k, v in fatigue.items() if v > 0}


def _build_exercise_library_text(exercises: list, equipment_type: str, owned_equipment: list = None) -> str:
    if equipment_type == "bodyweight":
        allowed = ["bodyweight"]
    elif owned_equipment:
        allowed = owned_equipment
    else:
        allowed = ["bodyweight", "dumbbell", "kettlebell"]

    lines = []
    for ex in exercises:
        if ex["equipment"] not in allowed:
            continue
        primary = json.loads(ex.get("muscles_primary", "[]"))
        lines.append(
            f"  ID {ex['id']}: {ex['name']} | {ex['equipment']} | "
            f"primary: {', '.join(primary)} | difficulty: {ex['difficulty']} | "
            f"MET: {ex['met_value']}"
        )
    return "\n".join(lines)


def _build_history_text(recent_history: list) -> str:
    if not recent_history:
        return "  No recent workouts recorded."
    lines = []
    for w in recent_history[:10]:
        lines.append(
            f"  {w['completed_at'][:10]}: {w['workout_name']} "
            f"({w['duration_seconds']//60} min, {w['rounds_completed']} rounds)"
        )
    return "\n".join(lines)


def generate_workout_suggestion(
    user_request: str,
    profile: dict,
    recent_history: list,
    all_exercises: list,
    equipment_type: str,
    api_key: str,
    owned_equipment: list = None,
) -> dict:
    """
    Call Claude to generate a structured workout suggestion.
    Returns parsed JSON dict or raises on failure.
    """
    fatigue = _calculate_fatigue(recent_history, all_exercises)
    fatigue_text = (
        "\n".join(f"  {mg}: {score:.0f}% fatigued" for mg, score in fatigue.items())
        if fatigue
        else "  All muscle groups fully recovered."
    )

    exercise_library_text = _build_exercise_library_text(all_exercises, equipment_type, owned_equipment)
    history_text = _build_history_text(recent_history)

    system_prompt = """You are an expert HIIT coach and sports scientist.
Design workouts that are safe, effective and evidence-based.
Always respond with valid JSON only — no markdown fences, no extra text."""

    user_prompt = f"""
USER PROFILE:
  Fitness level: {profile.get('fitness_level', 'intermediate')}
  Primary goal: {profile.get('primary_goal', 'fat_burning')}
  Preferred duration: {profile.get('preferred_duration', 20)} minutes
  Equipment: {equipment_type}
  Weight: {profile.get('weight_kg', 75)} kg

RECENT WORKOUT HISTORY (last 14 days):
{history_text}

CURRENT MUSCLE FATIGUE:
{fatigue_text}

AVAILABLE EXERCISE LIBRARY:
{exercise_library_text}

USER REQUEST:
{user_request}

Design a HIIT workout that:
1. Matches the request and goal
2. AVOIDS exercises that heavily stress muscles currently above 60% fatigue
3. Fits within the preferred duration
4. Uses ONLY exercises from the library above (use their exact IDs and names)
5. Has 4-8 exercises in the circuit

Respond with this exact JSON structure:
{{
  "workout_name": "string",
  "description": "string (1-2 sentences)",
  "workout_type": "fat_burning|athletic|upper_body|lower_body|core|deload|custom",
  "work_time": 20,
  "rest_time": 10,
  "rounds": 6,
  "rest_between_rounds": 60,
  "equipment_type": "bodyweight|weighted",
  "exercises": [
    {{"exercise_id": 1, "name": "Exercise Name"}}
  ],
  "reasoning": "string (2-3 sentences explaining the design choices, especially around muscle recovery)"
}}
"""

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": user_prompt}],
        system=system_prompt,
    )

    raw = message.content[0].text.strip()
    # Strip any accidental markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw)


def calculate_calories(exercises_done: list, all_exercises: list, duration_seconds: int, weight_kg: float) -> float:
    """Estimate kcal burned using MET values."""
    if not exercises_done or duration_seconds == 0:
        return 0.0

    exercise_map = {e["name"]: e for e in all_exercises}
    mets = [exercise_map[n]["met_value"] for n in exercises_done if n in exercise_map]
    avg_met = sum(mets) / len(mets) if mets else 6.0
    hours = duration_seconds / 3600
    return round(avg_met * weight_kg * hours, 1)
