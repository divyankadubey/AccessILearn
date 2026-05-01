#!/usr/bin/env python3

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from __init__ import create_app, db
from models import User, Course, Module, Lesson, TeacherProfile

def create_test_data():
    app = create_app()
    
    with app.app_context():
        # Create a test teacher
        teacher = User.query.filter_by(email='teacher@test.com').first()
        if not teacher:
            teacher = User(
                username='testteacher',
                email='teacher@test.com',
                role='teacher'
            )
            teacher.set_password('password123')
            db.session.add(teacher)
            db.session.commit()
            
            # Create teacher profile
            profile = TeacherProfile(
                user_id=teacher.id,
                professional_headline='Test Teacher',
                teaching_bio='I am a test teacher for demo purposes',
                verification_status='Approved'
            )
            db.session.add(profile)
            db.session.commit()
        
        # Create a test course
        course = Course.query.filter_by(title='Test Course for Dubbing').first()
        if not course:
            course = Course(
                title='Test Course for Dubbing',
                subtitle='Learn how dubbing works',
                teacher_id=teacher.id,
                category='Technology',
                difficulty='Beginner',
                total_estimated_time=30
            )
            db.session.add(course)
            db.session.commit()
        
        # Create a test module
        module = Module.query.filter_by(title='Introduction to Dubbing').first()
        if not module:
            module = Module(
                title='Introduction to Dubbing',
                content='This is a test module for dubbing functionality',
                course_id=course.id,
                order=1
            )
            db.session.add(module)
            db.session.commit()
        
        # Create a test lesson with video
        lesson = Lesson.query.filter_by(title='Test Video Lesson').first()
        if not lesson:
            lesson = Lesson(
                title='Test Video Lesson',
                module_id=module.id,
                video_path='sample_video.mp4',
                duration_minutes=5.0,
                order=1
            )
            db.session.add(lesson)
            db.session.commit()
        
        print("✅ Test data created successfully!")
        print(f"   Teacher ID: {teacher.id}")
        print(f"   Course ID: {course.id}")
        print(f"   Module ID: {module.id}")
        print(f"   Lesson ID: {lesson.id}")
        print(f"   Video path: {lesson.video_path}")

if __name__ == "__main__":
    create_test_data()
