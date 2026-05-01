# apps.py
import os
import subprocess
import tempfile
import json
import datetime
from typing import List, Dict, Any

import whisper
import openai
openai.api_key = "sk-..."  # replace with your real API key

import srt
from dotenv import load_dotenv

# Azure TTS
import azure.cognitiveservices.speech as speechsdk

# Optional S3
import boto3

# ------------------ CONFIG ------------------
load_dotenv()
# Set FFmpeg path for Whisper and subprocess
FFMPEG_PATH = "/opt/homebrew/bin/ffmpeg"  # Replace with output of `which ffmpeg`
os.environ["FFMPEG_BINARY"] = FFMPEG_PATH

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
AZURE_TTS_KEY = os.getenv("AZURE_TTS_KEY")
AZURE_TTS_REGION = os.getenv("AZURE_TTS_REGION")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
S3_PREFIX = os.getenv("S3_PREFIX", "videos/")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
TARGET_LANGUAGE = os.getenv("TARGET_LANGUAGE", "Hindi")
TARGET_LANG_CODE = os.getenv("TARGET_LANG_CODE", "hi-IN")
AZURE_VOICE = os.getenv("AZURE_VOICE", "hi-IN-SwaraNeural")



# FFmpeg path (replace with your `which ffmpeg`)
FFMPEG_PATH = "/opt/homebrew/bin/ffmpeg"

openai.api_key = OPENAI_API_KEY

# Initialize S3 client if configured
s3_client = None
if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY and S3_BUCKET_NAME:
    s3_client = boto3.client(
        "s3",
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY
    )

# ------------------ FUNCTIONS ------------------

def extract_audio_ffmpeg(video_path: str, out_wav: str):
    cmd = [
        FFMPEG_PATH, "-y", "-i", video_path,
        "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        out_wav
    ]
    print("🔹 Extracting audio from:", video_path)
    subprocess.run(cmd, check=True)
    print("✅ Audio extracted:", out_wav)

def load_whisper_model():
    print("🔹 Loading Whisper model:", WHISPER_MODEL)
    model = whisper.load_model(WHISPER_MODEL)
    print("✅ Whisper model loaded.")
    return model

def transcribe_whisper(model, audio_path: str) -> Dict[str, Any]:
    print("🔹 Transcribing audio:", audio_path)
    result = model.transcribe(audio_path, task="transcribe")
    print("✅ Transcription completed.")
    return result

def chunk_segments(segments: List[Dict[str, Any]], max_chars=3000):
    chunks, cur, cur_len = [], [], 0
    for seg in segments:
        text = seg.get("text", "").strip()
        l = len(text)
        if l > max_chars:
            if cur:
                chunks.append(cur)
                cur = []
                cur_len = 0
            chunks.append([seg])
            continue
        if cur_len + l > max_chars:
            chunks.append(cur)
            cur = [seg]
            cur_len = l
        else:
            cur.append(seg)
            cur_len += l
    if cur:
        chunks.append(cur)
    return chunks

def translate_segments_openai(segments: List[Dict[str, Any]], target_language: str = "Hindi"):
    print("🔹 Translating segments via OpenAI...")
    translated = []
    chunks = chunk_segments(segments, max_chars=2500)
    for chunk in chunks:
        prompt_lines = [f"[{seg['start']:.3f} --> {seg['end']:.3f}] {seg['text'].strip()}" for seg in chunk]
        prompt = "\n".join(prompt_lines)

        system_msg = (
            f"You are a translation assistant. Translate the following transcript into {target_language}. "
            "Return a JSON array of objects: [{\"start\": <float>, \"end\": <float>, \"translated\": \"...\"}]. Do not add anything else."
        )
        messages = [
            {"role":"system","content":system_msg},
            {"role":"user","content":prompt}
        ]
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.0,
            max_tokens=1500
        )
        content = resp["choices"][0]["message"]["content"]
        try:
            parsed = json.loads(content)
        except Exception:
            import re
            m = re.search(r"\[.*\]", content, flags=re.S)
            if not m:
                raise RuntimeError("OpenAI returned unparseable translation: " + content[:400])
            parsed = json.loads(m.group(0))
        for p in parsed:
            translated.append({
                "start": float(p["start"]),
                "end": float(p["end"]),
                "translated": p["translated"]
            })
    translated.sort(key=lambda x: x["start"])
    print("✅ Translation completed.")
    return translated

def create_srt_from_translations(translated_segments: List[Dict[str, Any]], out_srt: str):
    subs = []
    for i, seg in enumerate(translated_segments, start=1):
        subs.append(srt.Subtitle(
            index=i,
            start=datetime.timedelta(seconds=seg["start"]),
            end=datetime.timedelta(seconds=seg["end"]),
            content=seg["translated"].strip()
        ))
    srt_text = srt.compose(subs)
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write(srt_text)
    print("✅ SRT file created:", out_srt)
    return out_srt

def synthesize_azure_tts(full_text: str, out_audio: str):
    print("🔹 Generating voice-over with Azure TTS...")
    speech_config = speechsdk.SpeechConfig(subscription=AZURE_TTS_KEY, region=AZURE_TTS_REGION)
    speech_config.speech_synthesis_language = TARGET_LANG_CODE
    speech_config.speech_synthesis_voice_name = AZURE_VOICE
    audio_config = speechsdk.audio.AudioOutputConfig(filename=out_audio)
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
    result = synthesizer.speak_text_async(full_text).get()
    if result.reason == speechsdk.ResultReason.Canceled:
        raise RuntimeError("TTS canceled: " + str(result.cancellation_details.reason))
    print("✅ Voice-over created:", out_audio)
    return out_audio

def merge_audio_with_video(original_video: str, new_audio: str, out_video: str):
    print("🔹 Merging audio with video...")
    cmd = [
        FFMPEG_PATH, "-y",
        "-i", original_video,
        "-i", new_audio,
        "-c:v", "copy",
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-shortest",
        out_video
    ]
    subprocess.run(cmd, check=True)
    print("✅ Translated video saved as:", out_video)

# ------------------ MAIN ------------------
def main():
    VIDEO = "test.mp4"
    tmpdir = tempfile.mkdtemp(prefix="trans_demo_")
    print("Temporary directory:", tmpdir)

    audio_wav = os.path.join(tmpdir, "audio.wav")
    extract_audio_ffmpeg(VIDEO, audio_wav)

    model = load_whisper_model()
    result = transcribe_whisper(model, audio_wav)
    segments = result.get("segments", [])
    print("Total segments:", len(segments))

    translated_segments = translate_segments_openai(segments, TARGET_LANGUAGE)
    srt_path = os.path.join(tmpdir, "translated.srt")
    create_srt_from_translations(translated_segments, srt_path)

    full_text = "\n".join([seg["translated"] for seg in translated_segments])
    tts_audio = os.path.join(tmpdir, "tts_audio.mp3")
    synthesize_azure_tts(full_text, tts_audio)

    out_video = "translated_video.mp4"
    merge_audio_with_video(VIDEO, tts_audio, out_video)

    print("✅ All done! Output video:", out_video)

if __name__ == "__main__":
    main()

