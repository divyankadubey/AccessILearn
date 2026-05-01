import subprocess
import os
from flask import current_app
from models import Lesson, db

def generate_dubs(lesson_id, lang):
    """
    Create dubbed video in selected language using multi_lang_dubber.py
    """

    lesson = Lesson.query.get(lesson_id)
    if not lesson or not lesson.video_path:
        return False

    # Full path of original video
    full_video_path = os.path.join(current_app.root_path, "static", lesson.video_path)

    # Output folder
    output_dir = os.path.join(current_app.root_path, "static", "dubbed")
    os.makedirs(output_dir, exist_ok=True)

    # Output file
    out_file = os.path.join(output_dir, f"lesson_{lesson_id}_{lang}.mp4")

    # Run dubbing
    cmd = [
        "python",
        "ai/simple_dubber.py",
        full_video_path,
        lang,
        out_file
    ]

    try:
        subprocess.run(cmd, check=True)
    except Exception as e:
        print("DUB ERROR:", e)
        return False

    # Save relative path to DB
    rel_path = f"dubbed/lesson_{lesson_id}_{lang}.mp4"

    if lang == "hi":
        lesson.hindi_path = rel_path
    elif lang == "ta":
        lesson.tamil_path = rel_path
    elif lang == "te":
        lesson.telugu_path = rel_path

    db.session.commit()
    return True
