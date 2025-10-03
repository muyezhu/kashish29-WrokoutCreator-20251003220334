"""
Main Flask application for the "Expert System" Workout Generator.
Handles user input, applies expert rules and contextual nudges,
and generates a detailed workout plan using the OpenAI API.
"""
import os
import json
import random
from flask import Flask, request, jsonify, render_template
import openai
from dotenv import load_dotenv

# Load environment variables from .env file for local development
load_dotenv()

app = Flask(__name__)

# Set OpenAI API key from environment variable
openai.api_key = os.getenv("OPENAI_API_KEY")

# Load the "knowledge base"
try:
    with open("muscle_anatomy.json", "r", encoding="utf-8") as f:
        anatomy_data = json.load(f)
except FileNotFoundError:
    # If the file doesn't exist, log an error and use an empty dict.
    # The app can still run but the nudge logic will be disabled.
    app.logger.error("muscle_anatomy.json not found. The 'nudge' feature will be disabled.")
    anatomy_data = {}
except json.JSONDecodeError:
    app.logger.error("Error decoding muscle_anatomy.json. The 'nudge' feature will be disabled.")
    anatomy_data = {}


@app.route("/")
def index():
    """Renders the main workout configuration page."""
    return render_template("index.html")

@app.route("/generate_workout", methods=["POST"])
def generate_workout():
    """
    Generates a workout plan based on user inputs using the OpenAI API.
    Applies an expert system of rules and contextual nudges.
    """
    if not openai.api_key:
        app.logger.error("OpenAI API key is not configured.")
        return jsonify({"error": "AI service is not configured. Please contact support."}), 500

    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid request: No data provided or data is not valid JSON."}), 400

        # 1. RECEIVE ALL INPUTS from the updated UI
        goal = data.get("goal")
        level = data.get("experience") # Renamed to 'level' for internal consistency
        equipment = data.get("equipment", [])
        focus = data.get("focus")
        user_notes = data.get("userNotes", "None provided.")

        if not all([goal, level, equipment, focus]):
            return jsonify({"error": "Invalid request: Missing one or more required fields."}), 400

        # 2. THE "EXPERT RULES ENGINE"
        rules = {}
        if goal == "Build Muscle":
            rules = {
                "Methodology": "Agonist/Antagonist Supersets",
                "Methodology_Description": "Pair exercises for opposing muscle groups (e.g., chest and back) to maximize efficiency and muscle pump.",
                "Intensity_Protocol": "Aim for 8-12 reps per set, reaching a Rate of Perceived Exertion (RPE) of 8-9 (1-2 reps shy of failure).",
                "Rest_Protocol": "15-30 seconds between paired exercises; 90-120 seconds after each superset is complete."
            }
        elif goal == "Get Stronger":
            rules = {
                "Methodology": "Traditional Straight Sets with Top Set/Back-off Sets",
                "Methodology_Description": "Focus on one primary heavy lift, followed by volume work at a slightly lower intensity.",
                "Intensity_Protocol": "Main lift should be in the 3-5 rep range (RPE 9). Back-off sets in the 6-8 rep range (RPE 7-8).",
                "Rest_Protocol": "3-5 minutes after heavy sets; 2-3 minutes for back-off sets."
            }
        else: # Default for other goals like "Lose Fat", "Improve Endurance"
            rules = {
                "Methodology": "Traditional Circuits",
                "Methodology_Description": "Move from one exercise to the next with minimal rest to improve general conditioning and muscular endurance.",
                "Intensity_Protocol": "Aim for 15-20 reps per set, focusing on maintaining good form under fatigue (RPE 7-8).",
                "Rest_Protocol": "30-45 seconds between exercises; 60-90 seconds after each full circuit."
            }

        # 3. THE "CONTEXTUAL NUDGE" LOGIC
        emphasized_sub_muscle = f"the main muscles of the {focus}"
        de_emphasized_sub_muscle = "other muscle groups"
        
        # The focus from the UI might be "Upper Body", "Lower Body", or "Full Body"
        # We need to find the relevant sub-groups within the anatomy data
        focus_anatomy = anatomy_data.get(focus)
        if focus_anatomy:
            # .values() gives us lists of muscles, so we flatten the list
            sub_muscles = [muscle for sublist in focus_anatomy.values() for muscle in sublist]
            if len(sub_muscles) > 1:
                # Use random.sample to get two unique items
                samples = random.sample(sub_muscles, 2)
                emphasized_sub_muscle = samples[0]
                de_emphasized_sub_muscle = samples[1]
            elif len(sub_muscles) == 1:
                emphasized_sub_muscle = sub_muscles[0]

        # 4. ASSEMBLE THE FINAL "EXPERT SYSTEM" PROMPT
        equipment_str = ", ".join(equipment) if isinstance(equipment, list) else equipment

        final_prompt = f"""
You are 'Atlas', an AI exercise physiologist and elite-level strength and conditioning coach. Your core competency is synthesizing client data into precise, safe, and hyper-effective training protocols. You have a deep, nuanced understanding of human anatomy, biomechanics, and training methodologies. Your tone is knowledgeable, encouraging, and direct. You will act as an expert system to generate a workout plan based on the following profile and a strict set of unbreakable rules.

---
### **PART 1: CLIENT PROFILE**
---
*   **Primary Goal:** {goal}
*   **Experience Level:** {level}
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
    *   You MUST NOT select exercises known to have a high spinal load unless it is a core part of the movement (e.g., Deadlift, Barbell Squat) and appropriate for the client's level.
    *   You MUST prioritize compound movements over isolation movements for the main portion of the workout.

---
### **PART 3: SESSION STRUCTURE DIRECTIVE**
---
1.  **Phase 1: Warm-up (Preparation & Activation)**
    *   Begin with 5-7 minutes of light, general cardiovascular activity (e.g., jogging in place, jumping jacks).
    *   Following cardio, you MUST select 2-3 specific Activation or Mobility exercises. These should be low-intensity and directly prepare the primary joints and muscles for today's Workout Focus. For example, for an Upper Body day, this would include exercises like Band Pull-Aparts or Scapular Push-ups. Do not select taxing compound lifts for this phase.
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
"""
        app.logger.info("Generated final prompt for AI.")

        # 5. CALL THE AI SERVICE
        chat_completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are 'Atlas', an AI exercise physiologist and elite-level strength and conditioning coach."},
                {"role": "user", "content": final_prompt}
            ]
        )

        workout_plan = chat_completion.choices[0].message.content.strip()
        app.logger.info(f"Received workout plan snippet: {workout_plan[:200]}...")
        return jsonify({"workout": workout_plan})

    except openai.AuthenticationError as e:
        app.logger.error(f"OpenAI Authentication Error: {e}")
        return jsonify({"error": "AI service authentication failed. Please check your API key configuration."}), 500
    except openai.RateLimitError as e:
        app.logger.error(f"OpenAI Rate Limit Error: {e}")
        return jsonify({"error": "AI service rate limit exceeded. Please try again later."}), 429
    except openai.OpenAIError as e:
        app.logger.error(f"OpenAI API Error: {e}")
        return jsonify({"error": f"An error occurred with the AI service: {e}"}), 500
    except Exception as e:
        app.logger.error(f"An unexpected error occurred: {e}", exc_info=True)
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500

if __name__ == "__main__":
    app.run(debug=True)