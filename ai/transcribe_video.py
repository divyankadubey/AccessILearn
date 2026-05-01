import whisper

model = whisper.load_model("small")
result = model.transcribe("your_input_video.mp4")
print(result["text"])



