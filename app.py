"""Main Flask application for the Expert System Prompt Context Builder."""
import json
import os
import random
from pathlib import Path
import textwrap

from flask import Flask, request, jsonify, render_template
import openai
from dotenv import load_dotenv

# Load environment variables from .env file for local development
load_dotenv()

app = Flask(__name__)

# Set OpenAI API key from environment variable
openai.api_key = os.getenv("OPENAI_API_KEY")

ANATOMY_DATA_PATH = Path(__file__).parent / "muscle_anatomy.json"
try:
    with ANATOMY_DATA_PATH.open("r", encoding="utf-8") as anatomy_file:
        ANATOMY_DATA = json.load(anatomy_file)
except FileNotFoundError:
    ANATOMY_DATA = {}
    app.logger.error("muscle_anatomy.json could not be found. Contextual nudges will be degraded.")
except json.JSONDecodeError as exc:
    ANATOMY_DATA = {}
    app.logger.error("muscle_anatomy.json is not valid JSON: %s", exc)


@app.route("/")
def index():
    """Render the main workout configuration page."""
    return render_template("index.html")


@app.route("/generate_workout", methods=["POST"])
def generate_workout():
    """Generate a workout plan based on user inputs using the OpenAI API."""
    if not openai.api_key:
        app.logger.error("OpenAI API key is not configured.")
        return jsonify({"error": "AI service is not configured. Please contact support."}), 500

    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid request: No data provided or data is not valid JSON."}), 400

        goal = data.get("goal")
        experience = data.get("experience")
        equipment = data.get("equipment")
        focus = data.get("focus")

        if not all([goal, experience, equipment, focus]):
            return jsonify({
                "error": "Invalid request: Missing one or more required fields (goal, experience, equipment, focus)."
            }), 400

        if not isinstance(equipment, list):
            equipment = [equipment]

        user_notes = (data.get("userNotes") or "").strip()
        equipment_str = ", ".join(equipment)

        # Expert rules engine
        if goal == "Build Muscle":
            rules = {
                "Methodology": "Agonist/Antagonist Supersets",
                "Methodology_Description": (
                    "Pair exercises for opposing muscle groups (e.g., chest and back) to maximize efficiency and muscle pump."
                ),
                "Intensity_Protocol": (
                    "Aim for 8-12 reps per set, reaching a Rate of Perceived Exertion (RPE) of 8-9 (1-2 reps shy of failure)."
                ),
                "Rest_Protocol": "15-30 seconds between paired exercises; 90-120 seconds after each superset is complete."
            }
        elif goal == "Get Stronger":
            rules = {
                "Methodology": "Traditional Straight Sets with Top Set/Back-off Sets",
                "Methodology_Description": (
                    "Focus on one primary heavy lift, followed by volume work at a slightly lower intensity."
                ),
                "Intensity_Protocol": (
                    "Main lift should be in the 3-5 rep range (RPE 9). Back-off sets in the 6-8 rep range (RPE 7-8)."
                ),
                "Rest_Protocol": "3-5 minutes after heavy sets; 2-3 minutes for back-off sets."
            }
        else:
            rules = {
                "Methodology": "Traditional Circuits",
                "Methodology_Description": (
                    "Move from one exercise to the next with minimal rest to improve general conditioning and muscular endurance."
                ),
                "Intensity_Protocol": (
                    "Aim for 15-20 reps per set, focusing on maintaining good form under fatigue (RPE 7-8)."
                ),
                "Rest_Protocol": "30-45 seconds between exercises; 60-90 seconds after each full circuit."
            }

        emphasized_sub_muscle = f"the main muscles of the {focus}"
        de_emphasized_sub_muscle = "other muscle groups"

        focus_structure = ANATOMY_DATA.get(focus)
        sub_muscles = []

        if isinstance(focus_structure, dict):
            for muscle_group in focus_structure.values():
                sub_muscles.extend(muscle_group)
        elif isinstance(focus_structure, list):
            sub_muscles.extend(focus_structure)
        else:
            for category in ANATOMY_DATA.values():
                if isinstance(category, dict) and focus in category:
                    sub_muscles.extend(category[focus])

        if sub_muscles:
            emphasized_sub_muscle = random.choice(sub_muscles)
            remaining_choices = [m for m in sub_muscles if m != emphasized_sub_muscle]
            if remaining_choices:
                de_emphasized_sub_muscle = random.choice(remaining_choices)
            else:
                de_emphasized_sub_muscle = "supporting muscle groups"

        final_prompt = textwrap.dedent(f"""
            You are 'Atlas', an AI exercise physiologist and elite-level strength and conditioning coach. Your core competency is synthesizing client data into precise, safe, and hyper-effective training protocols. You have a deep, nuanced understanding of human anatomy, biomechanics, and training methodologies. Your tone is knowledgeable, encouraging, and direct. You will act as an expert system to generate a workout plan based on the following profile and a strict set of unbreakable rules.

            ---
            ### **PART 1: CLIENT PROFILE**
            ---
            *   **Primary Goal:** {goal}
            *   **Experience Level:** {experience}
            *   **Available Equipment:** {equipment_str}
            *   **Workout Focus for Today:** {focus}
            *   **Client's Self-Reported Notes (Consider carefully):** {user_notes or "None provided."}

            ---
            ### **PART 2: EXPERT SYSTEM RULES (MANDATORY & UNBREAKABLE)**
            ---
            *   **Governing Training Methodology:** You MUST structure the main workout using the **"{rules['Methodology']}"** principle. {rules['Methodology_Description']}
            *   **Intensity and Rep Range Protocol:** All primary working sets must adhere to this protocol: {rules['Intensity_Protocol']}
            *   **Rest Period Protocol:** All rest periods must be prescribed exactly as follows: {rules['Rest_Protocol']}
            *   **Exercise Selection Constraints:**
                *   You MUST only select exercises that can be performed with the Available Equipment.
                *   You MUST NOT select exercises known to have a highSpinalLoad unless it is a core part of the movement (e.g., Deadlift, Barbell Squat) and appropriate for the client's level.
                *   You MUST prioritize compound movements over isolation movements for the main portion of the workout.

            ---
            ### **PART 3: SESSION STRUCTURE DIRECTIVE**
            ---
            1.  **Phase 1: Warm-up (Preparation & Activation)**
                *   Begin with 5-7 minutes of light, general cardiovascular activity (e.g., jogging in place, jumping jacks).
                *   Following cardio, you MUST select 2-3 specific Activation or Mobility exercises. These should be low-intensity and directly prepare the primary joints and muscles for today's Workout Focus. Do not select taxing compound lifts for this phase.
            2.  **Phase 2: Main Workout (Stimulus)**
                *   Design the main block of the workout using 4-6 primary exercises.
                *   You MUST organize these exercises according to the Governing Training Methodology defined in PART 2.
                *   **CRITICAL EMPHASIS (The Nudge):** Based on recent training patterns, the client needs specific focus. You MUST choose exercises and variations that place a primary stimulus on the **{emphasized_sub_muscle}** while giving less direct volume to the **{de_emphasized_sub_muscle}**. This is the most important variable for today's session.
            3.  **Phase 3: Cool-down (Recovery)**
                *   Conclude the session with a brief period of low-intensity movement (e.g., 3-5 minute walk).
                *   Follow this with 2-3 static stretches, holding each for 30-45 seconds. The stretches must target the primary muscles worked during the session.

            ---
            ### **PART 4: OUTPUT FORMATTING**
            ---
            *   Generate the entire workout plan using clean and clear markdown.
            *   Use headings (##) for each phase (Warm-up, Main Workout, Cool-down).
            *   Use bullet points (*) or numbered lists for exercises.
            *   Clearly label any supersets or circuits (e.g., "Superset A:").
            *   For each exercise, provide the sets, reps, and the exact rest period as defined in your rules.
            *   For each exercise, include a single, impactful "Coach's Cue" focusing on the most critical aspect of its form or execution.
        """)

        app.logger.debug("Final prompt constructed for Atlas expert system.")

        chat_completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are Atlas, an elite exercise physiologist and strength coach that produces detailed markdown workout sessions."
                },
                {"role": "user", "content": final_prompt}
            ]
        )

        workout_plan = chat_completion.choices[0].message.content.strip()
        app.logger.info("Received workout plan response from Atlas expert system.")
        return jsonify({"workout": workout_plan})

    except openai.AuthenticationError as error:
        app.logger.error("OpenAI Authentication Error: %s", error)
        return jsonify({"error": "AI service authentication failed. Please check your API key configuration."}), 500
    except openai.RateLimitError as error:
        app.logger.error("OpenAI Rate Limit Error: %s", error)
        return jsonify({"error": "AI service rate limit exceeded. Please try again later."}), 429
    except openai.OpenAIError as error:
        app.logger.error("OpenAI API Error: %s", error)
        return jsonify({"error": f"An error occurred with the AI service: {error}"}), 500
    except Exception as error:  # pylint: disable=broad-except
        app.logger.error("An unexpected error occurred: %s", error, exc_info=True)
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500


if __name__ == "__main__":
    # Note: For production, use a proper WSGI server like Gunicorn
    app.run(debug=True)
