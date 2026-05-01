import subprocess
import os
from models import Lesson, db
from flask import current_app

def generate_dubs(lesson_id, lang):
    try:
        lesson = Lesson.query.get(lesson_id)
        if not lesson or not lesson.video_path:
            return {"status": "error", "message": "Lesson or video not found"}

        input_path = os.path.join(current_app.root_path, "static", lesson.video_path)
        
        # Check if input video exists
        if not os.path.exists(input_path):
            return {"status": "error", "message": "Input video file not found"}

        output_rel = f"dubbed/lesson_{lesson_id}_{lang}.mp4"
        output_full = os.path.join(current_app.root_path, "static", output_rel)

        # Create output directory
        os.makedirs(os.path.dirname(output_full), exist_ok=True)

        cmd = [
            "python", "ai/simple_dubber.py",
            input_path,
            lang,
            output_full
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        # Check if output file was created
        if not os.path.exists(output_full):
            return {"status": "error", "message": "Dubbed video not created"}

        # Save DB Field
        if lang == "hi":
            lesson.hindi_path = output_rel
        elif lang == "ta":
            lesson.tamil_path = output_rel
        elif lang == "te":
            lesson.telugu_path = output_rel

        db.session.commit()

        return {"status": "success", "filepath": output_rel}
    
    except subprocess.CalledProcessError as e:
        return {"status": "error", "message": f"Dubbing failed: {e.stderr}"}
    except Exception as e:
        return {"status": "error", "message": f"Unexpected error: {str(e)}"}
