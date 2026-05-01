# AccessILearn Dubbing Setup Guide

## **Current Status**
✅ **WORKING** - Basic dubbing functionality is operational using mock implementation

## **What's Working**
1. ✅ Web server running on http://127.0.0.1:5000
2. ✅ Video upload and storage
3. ✅ Mock dubbing (copies original video as placeholder)
4. ✅ Multi-language support structure (Hindi, Tamil, Telugu)
5. ✅ Database integration for dubbed video paths
6. ✅ Web interface for dubbing triggers

## **Current Implementation**
The dubbing system uses a **mock implementation** that:
- Copies the original video file to create "dubbed" versions
- Maintains the proper file structure and database records
- Supports all three target languages (hi, ta, te)
- Integrates with the web interface

## **How to Test Dubbing**

### **Method 1: Through Web Interface**
1. Navigate to http://127.0.0.1:5000
2. Register as a **teacher**
3. Create a new course
4. Add a module to the course
5. Create a lesson and upload a video file
6. Select a dubbing language (Hindi/Tamil/Telugu)
7. The system will automatically create a dubbed version

### **Method 2: Direct Script Testing**
```bash
# Test dubbing directly
python ai/simple_dubber.py input_video.mp4 hi output_dubbed.mp4

# Test web integration
python test_web_dubbing.py
```

## **File Structure**
```
static/
├── uploads/           # Original uploaded videos
├── dubbed/           # Generated dubbed videos
│   ├── lesson_1_hi.mp4  # Hindi version
│   ├── lesson_1_ta.mp4  # Tamil version
│   └── lesson_1_te.mp4  # Telugu version
└── sample_video.mp4   # Test video file
```

## **To Enable Real AI Dubbing**

### **Required Dependencies**
1. **FFmpeg** (Video processing)
   - Download from: https://ffmpeg.org/download.html
   - Add to system PATH
   - Restart application

2. **Network Access** (For AI models)
   - Internet connection for Whisper model download
   - Access to Google Translate API

### **Installation Steps**
```bash
# Install FFmpeg (after download and PATH setup)
ffmpeg -version

# Install AI dependencies
pip install openai-whisper googletrans==4.0.0rc1 gTTS

# Test real AI components
python test_ai.py
```

### **Enable Real AI Dubbing**
Replace the mock dubber with the real one:
```python
# In ai/dubber.py, change:
"python", "ai/simple_dubber.py",
# To:
"python", "ai/multi_lang_dubber.py",
```

## **Database Schema**
The `Lesson` model includes fields for dubbed videos:
- `hindi_path` - Path to Hindi dubbed version
- `tamil_path` - Path to Tamil dubbed version  
- `telugu_path` - Path to Telugu dubbed version

## **API Endpoints**
- `POST /teacher/create_lesson` - Creates lesson with dubbing
- `POST /student/generate_dub/<lesson_id>/<lang>` - Generate dub on demand

## **Troubleshooting**

### **Server Errors**
- Check that all imports are fixed (no `app.` prefixes)
- Ensure virtual environment is activated
- Verify database is accessible

### **Dubbing Failures**
- Check if input video file exists
- Verify output directory permissions
- Ensure FFmpeg is installed (for real dubbing)

### **Network Issues**
- For real AI: Check internet connection
- Whisper model downloads on first use (~150MB)
- Google Translate may have rate limits

## **Development Notes**
- Current implementation uses mock dubbing for immediate functionality
- Real AI dubbing requires additional setup and dependencies
- System is designed to easily switch between mock and real implementations
- All file paths are relative to static directory for web access

## **Next Steps**
1. ✅ Basic functionality working
2. 🔄 Install FFmpeg for video processing
3. 🔄 Configure real AI models
4. 🔄 Add progress tracking for long dubbing jobs
5. 🔄 Add quality controls and validation

## **Support**
For issues:
1. Check this guide first
2. Run `python test_web_dubbing.py` for diagnostics
3. Check server logs for detailed error messages
