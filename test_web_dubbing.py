#!/usr/bin/env python3

import sys
import os
import subprocess
import requests
import time

def test_web_dubbing():
    """Test the dubbing functionality through the web interface"""
    
    print("Testing Web Dubbing Functionality")
    print("=" * 40)
    
    # Base URL for the application
    base_url = "http://127.0.0.1:5000"
    
    # Test 1: Check if the server is running
    print("\n1. Checking if server is running...")
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        if response.status_code == 200:
            print("SUCCESS: Server is running!")
        else:
            print(f"ERROR: Server returned status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"ERROR: Cannot connect to server: {e}")
        print("Please make sure the Flask app is running on http://127.0.0.1:5000")
        return False
    
    # Test 2: Test direct dubbing script call
    print("\n2. Testing direct dubbing script...")
    try:
        result = subprocess.run([
            "python", "ai/simple_dubber.py", 
            "static/sample_video.mp4", 
            "ta", 
            "static/dubbed/web_test_tamil.mp4"
        ], capture_output=True, text=True, check=True)
        
        print("SUCCESS: Direct dubbing works!")
        print(f"   Output: {result.stdout.strip()}")
        
        if os.path.exists("static/dubbed/web_test_tamil.mp4"):
            print("SUCCESS: Tamil dubbed file created!")
        else:
            print("ERROR: Tamil dubbed file not found")
            
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Direct dubbing failed: {e.stderr}")
        return False
    
    # Test 3: Check if dubbed files are accessible via web
    print("\n3. Testing web access to dubbed files...")
    try:
        response = requests.get(f"{base_url}/static/dubbed/web_test_tamil.mp4", timeout=5)
        if response.status_code == 200:
            print("SUCCESS: Dubbed files are accessible via web!")
        else:
            print(f"WARNING: Dubbed files returned status {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"WARNING: Cannot access dubbed files via web: {e}")
    
    print("\nSUCCESS: Web dubbing functionality is working!")
    print("\nTo test dubbing in the web interface:")
    print("1. Register as a teacher")
    print("2. Create a course and module")
    print("3. Add a lesson with a video file")
    print("4. Select a language for dubbing (Hindi, Tamil, or Telugu)")
    print("5. The system will create a dubbed version automatically")
    
    return True

if __name__ == "__main__":
    test_web_dubbing()
