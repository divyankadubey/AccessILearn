from __init__ import db, login_manager
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

# User loader function for Flask-Login (Required)
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper table for many-to-many relationship (Courses <-> Students)
enrollments = db.Table('enrollments',
    db.Column('student_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('course_id', db.Integer, db.ForeignKey('course.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True, nullable=False)
    email = db.Column(db.String(120), index=True, unique=True, nullable=False)
    password_hash = db.Column(db.String(256)) 
    role = db.Column(db.String(20), nullable=False, default='student') 
    courses_taught = db.relationship('Course', backref='teacher', lazy='dynamic', foreign_keys='Course.teacher_id')
    courses_enrolled = db.relationship('Course', secondary=enrollments, backref=db.backref('students_enrolled', lazy='dynamic'))
    
    # Relationships to profile models (One-to-One)
    student_profile = db.relationship('StudentProfile', backref='user', uselist=False, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # --- Course Identity & Marketing ---
    title = db.Column(db.String(100), index=True, nullable=False)
    subtitle = db.Column(db.String(120))
    target_audience = db.Column(db.Text)
    prerequisites = db.Column(db.Text)
    category = db.Column(db.String(50))
    cover_image_path = db.Column(db.String(256))
    
    # --- Learning Outcomes & Structure ---
    difficulty = db.Column(db.String(20))
    total_estimated_time = db.Column(db.Integer, default=0) # Stored in minutes
    
    # --- Assessment, Resources & Pricing ---
    final_assignment_description = db.Column(db.Text)
    certification_requirements = db.Column(db.Text)
    pricing_tier = db.Column(db.String(20))
    price_in_inr = db.Column(db.Float, default=0.0)
    
    # --- Relationships ---
    modules = db.relationship('Module', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    outcomes = db.relationship('LearningOutcome', backref='course', lazy='dynamic', cascade='all, delete-orphan')

class LearningOutcome(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    description = db.Column(db.String(256), nullable=False)

class Module(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text) 
    order = db.Column(db.Integer, default=0) # To maintain module sequence
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    
    # Relationship to Lessons
    lessons = db.relationship('Lesson', backref='module', lazy='dynamic', cascade='all, delete-orphan')

class Lesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    module_id = db.Column(db.Integer, db.ForeignKey('module.id'), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    order = db.Column(db.Integer, default=1)

    video_path = db.Column(db.String(300))
    duration_minutes = db.Column(db.Float, default=0.0)
     
    resource_path = db.Column(db.String(300))

    # ADD THESE ↓↓↓
    hindi_path = db.Column(db.String(300))
    tamil_path = db.Column(db.String(300))
    telugu_path = db.Column(db.String(300))

   
class Grade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    feedback = db.Column(db.Text)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    student = db.relationship('User', foreign_keys=[student_id])
    course = db.relationship('Course', foreign_keys=[course_id])

# --- Module Completion Tracking ---
class ModuleCompletion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    module_id = db.Column(db.Integer, db.ForeignKey('module.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Constraint to prevent duplicate completion records
    __table_args__ = (
        db.UniqueConstraint('user_id', 'module_id', name='_user_module_uc'),
    )

# --- Course Ratings ---
class CourseRating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False) # 1 to 5 stars
    feedback_text = db.Column(db.Text)
    rated_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (
        db.UniqueConstraint('user_id', 'course_id', name='_user_course_rating_uc'),
    )

class TeacherProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True)
    display_photo = db.Column(db.String(256)) 
    professional_headline = db.Column(db.String(100))
    teaching_bio = db.Column(db.Text)
    teaching_specialities = db.Column(db.String(256))
    years_experience = db.Column(db.Integer, default=0)
    languages_taught = db.Column(db.String(256))
    highest_qualification = db.Column(db.String(100))
    certificate_path = db.Column(db.String(256))
    identity_proof_path = db.Column(db.String(256))
    resume_path = db.Column(db.String(256))
    verification_status = db.Column(db.String(20), default='Pending Review')
    admin_notes = db.Column(db.Text)
    payout_method = db.Column(db.String(30)) 
    payout_account_name = db.Column(db.String(120))
    tax_id_number = db.Column(db.String(50))
    notify_email_courses = db.Column(db.Boolean, default=True)
    notify_dashboard_courses = db.Column(db.Boolean, default=True)
    notify_email_payouts = db.Column(db.Boolean, default=True)
    notify_dashboard_payouts = db.Column(db.Boolean, default=True)
    default_timezone = db.Column(db.String(50))
    allow_messaging = db.Column(db.Boolean, default=True)
    enable_qa_forum = db.Column(db.Boolean, default=True)
    send_reports = db.Column(db.Boolean, default=False)
    user = db.relationship("User", backref=db.backref("profile", uselist=False))

# --- Student Profile ---
class StudentProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True)
    profile_photo_path = db.Column(db.String(256))
    phone_number = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(20))
    city = db.Column(db.String(50))
    country = db.Column(db.String(50))
    institution = db.Column(db.String(100))
    course_program = db.Column(db.String(100))
    year_semester = db.Column(db.String(50))
    completion_score = db.Column(db.Integer, default=0)
    certificate_path = db.Column(db.String(256))
    
    
    hindi_path = db.Column(db.String(255), nullable=True)
    tamil_path = db.Column(db.String(255), nullable=True)
    telugu_path = db.Column(db.String(255), nullable=True)
