import os
import whisper
import srt
import datetime
import ffmpeg
import tempfile
from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer

LANG_CODES = {
    "hindi": "hi",
    "tamil": "ta",
    "telugu": "te",
    "bengali": "bn"
}

def pipeline_translate(video_path, language):
    # Load models inside the function
    print("🔹 Loading Whisper model...")
    whisper_model = whisper.load_model("base")

    print("🔹 Loading M2M100 model...")
    m2m_model_name = "facebook/m2m100_418M"
    tokenizer = M2M100Tokenizer.from_pretrained(m2m_model_name)
    m2m_model = M2M100ForConditionalGeneration.from_pretrained(m2m_model_name)

    # -----------------------------
    # Audio Extraction
    # -----------------------------
    tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    ffmpeg.input(video_path).output(tmp_wav, acodec='pcm_s16le', ac=1, ar='16000').run(quiet=True, overwrite_output=True)

    # -----------------------------
    # Transcription
    # -----------------------------
    result = whisper_model.transcribe(tmp_wav)
    os.remove(tmp_wav)
    segments = result["segments"]

    # -----------------------------
    # Translation
    # -----------------------------
    target_lang = LANG_CODES[language.lower()]
    translated_segments = []
    tokenizer.src_lang = "en"
    for seg in segments:
        encoded = tokenizer(seg["text"], return_tensors="pt", truncation=True)
        generated_tokens = m2m_model.generate(**encoded, forced_bos_token_id=tokenizer.get_lang_id(target_lang))
        translated_text = tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)[0]
        translated_segments.append({
            "start": seg["start"],
            "end": seg["end"],
            "translated": translated_text
        })

    # -----------------------------
    # Create SRT
    # -----------------------------
    subs = []
    for i, seg in enumerate(translated_segments, start=1):
        subs.append(srt.Subtitle(
            index=i,
            start=datetime.timedelta(seconds=seg["start"]),
            end=datetime.timedelta(seconds=seg["end"]),
            content=seg["translated"]
        ))

    out_srt = tempfile.NamedTemporaryFile(suffix=f"_{language}.srt", delete=False).name
    srt_text = srt.compose(subs)
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write(srt_text)

    return {"srt": out_srt}
