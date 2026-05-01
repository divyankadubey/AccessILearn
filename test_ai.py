#!/usr/bin/env python3

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_whisper():
    try:
        import whisper
        print("✅ Whisper imported successfully")
        
        # Try to load a small model
        print("🔄 Loading Whisper model...")
        model = whisper.load_model("tiny")
        print("✅ Whisper model loaded successfully")
        return True
    except Exception as e:
        print(f"❌ Whisper error: {e}")
        return False

def test_googletrans():
    try:
        from googletrans import Translator
        print("✅ Google Translate imported successfully")
        
        translator = Translator()
        result = translator.translate("Hello", src="en", dest="hi")
        print(f"✅ Translation test: 'Hello' -> '{result.text}'")
        return True
    except Exception as e:
        print(f"❌ Google Translate error: {e}")
        return False

def test_gtts():
    try:
        from gtts import gTTS
        print("✅ gTTS imported successfully")
        
        tts = gTTS("Hello world", lang="en")
        tts.save("test_audio.mp3")
        print("✅ gTTS audio generation successful")
        
        # Clean up
        if os.path.exists("test_audio.mp3"):
            os.remove("test_audio.mp3")
        return True
    except Exception as e:
        print(f"❌ gTTS error: {e}")
        return False

def test_ffmpeg():
    try:
        import subprocess
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ FFmpeg is available")
            return True
        else:
            print("❌ FFmpeg not found or not working")
            return False
    except FileNotFoundError:
        print("❌ FFmpeg not installed")
        return False

if __name__ == "__main__":
    print("🧪 Testing AI Components for AccessILearn Dubbing")
    print("=" * 50)
    
    tests = [
        ("Whisper (Speech Recognition)", test_whisper),
        ("Google Translate", test_googletrans),
        ("gTTS (Text-to-Speech)", test_gtts),
        ("FFmpeg (Video Processing)", test_ffmpeg)
    ]
    
    results = []
    for name, test_func in tests:
        print(f"\n🔍 Testing {name}...")
        results.append((name, test_func()))
    
    print("\n" + "=" * 50)
    print("📊 SUMMARY:")
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {status} {name}")
    
    failed_count = sum(1 for _, success in results if not success)
    if failed_count > 0:
        print(f"\n⚠️  {failed_count} component(s) failed. Dubbing may not work properly.")
        if not any("FFmpeg" in name for name, success in results if success):
            print("\n🔧 To install FFmpeg:")
            print("   1. Download from: https://ffmpeg.org/download.html")
            print("   2. Add to system PATH")
            print("   3. Restart the application")
    else:
        print("\n🎉 All components working! Dubbing should work correctly.")
