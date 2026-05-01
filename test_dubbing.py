#!/usr/bin/env python3

import sys
import os
import subprocess

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_dubbing_functionality():
    """Test the dubbing functionality directly"""
    
    print("Testing Dubbing Functionality")
    print("=" * 40)
    
    # Test 1: Test the simple dubber directly
    print("\n1. Testing Simple Dubber...")
    try:
        result = subprocess.run([
            "python", "ai/simple_dubber.py", 
            "static/sample_video.mp4", 
            "hi", 
            "static/dubbed/test_dub.mp4"
        ], capture_output=True, text=True, check=True)
        
        print("SUCCESS: Simple dubber works!")
        print(f"   Output: {result.stdout.strip()}")
        
        # Check if file was created
        if os.path.exists("static/dubbed/test_dub.mp4"):
            print("SUCCESS: Dubbed file created successfully!")
        else:
            print("ERROR: Dubbed file not found")
            
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Simple dubber failed: {e.stderr}")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False
    
    # Test 2: Test the dubber.py module
    print("\n2. Testing Dubber Module...")
    try:
        # Create a mock lesson object
        class MockLesson:
            def __init__(self):
                self.id = 1
                self.video_path = "sample_video.mp4"
                self.hindi_path = None
                self.tamil_path = None
                self.telugu_path = None
        
        # Mock database session
        class MockDB:
            def __init__(self):
                self.session = self
            def commit(self):
                pass
        
        # Mock Flask app
        class MockApp:
            def __init__(self):
                self.root_path = os.getcwd()
        
        # Import and test the dubber
        from ai.dubber import generate_dubs
        
        # Temporarily replace the imports
        import ai.dubber as dubber_module
        dubber_module.current_app = MockApp()
        dubber_module.db = MockDB()
        
        # Test the dubbing
        result = generate_dubs(1, "hi")
        
        if result["status"] == "success":
            print("SUCCESS: Dubber module works!")
            print(f"   Result: {result}")
        else:
            print(f"ERROR: Dubber module failed: {result}")
            return False
            
    except Exception as e:
        print(f"ERROR: Error testing dubber module: {e}")
        return False
    
    print("\nSUCCESS: All dubbing tests passed!")
    return True

def create_minimal_test():
    """Create minimal test data without importing the full app"""
    
    print("\nCreating Minimal Test Setup...")
    
    # Create test directories
    os.makedirs("static/dubbed", exist_ok=True)
    
    # Create a test video file (dummy)
    test_video = "static/sample_video.mp4"
    if not os.path.exists(test_video):
        with open(test_video, 'w') as f:
            f.write("# This is a dummy video file for testing\n")
        print(f"SUCCESS: Created test video: {test_video}")
    
    return True

if __name__ == "__main__":
    # Create minimal test setup
    if create_minimal_test():
        # Test dubbing functionality
        test_dubbing_functionality()
    else:
        print("ERROR: Failed to create test setup")
