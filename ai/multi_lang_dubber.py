import sys
import whisper
from googletrans import Translator
from gtts import gTTS
import os
import subprocess

if len(sys.argv) < 4:
    print("Usage: python multi_lang_dubber.py <input_video> <lang> <output_video>")
    sys.exit(1)

video_path = sys.argv[1]
lang = sys.argv[2]
output_file = sys.argv[3]

SUPPORTED = ["hi", "ta", "te"]

if lang not in SUPPORTED:
    print("Unsupported language:", lang)
    sys.exit(1)

print("🚀 Loading Whisper...")
model = whisper.load_model("small")

print("🎙 Transcribing...")
result = model.transcribe(video_path)
english_text = result["text"]

print("🌐 Translating...")
translator = Translator()
translated = translator.translate(english_text, src="en", dest=lang)
translated_text = translated.text

print("🔊 Generating TTS audio...")
tts_file = f"tts_{lang}.mp3"
tts = gTTS(translated_text, lang=lang)
tts.save(tts_file)

print("🎬 Merging audio + video...")
cmd = [
    "ffmpeg", "-i", video_path, "-i", tts_file,
    "-c:v", "copy", "-map", "0:v:0", "-map", "1:a:0",
    "-shortest", output_file, "-y"
]

subprocess.run(cmd, check=True)

print("✅ Completed:", output_file)
