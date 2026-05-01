from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from __init__ import db
from decorators import role_required
# Import all required models and SQLAlchemy functions
from models import User, Course, Module, TeacherProfile, StudentProfile, CourseRating, ModuleCompletion, enrollments 
from sqlalchemy import func, case

# CRITICAL FIX 1: Set template_folder to the parent directory (app/templates)
admin = Blueprint('admin', __name__, template_folder='../templates')

# FIX 2: Use the full relative path for rendering
TEMPLATE_NAME = 'admin/dashboard.html'

# --- Helper Functions for Data Retrieval ---

def get_teacher_data():
    """Fetches all teachers with their associated profile data and stats."""
    
    # Calculate Average Rating and Course Count, ensuring we only query teacher roles
    teachers_data = db.session.query(
        User,
        TeacherProfile,
        func.count(Course.id).label('courses_taught_count')
    ).filter(User.role == 'teacher').outerjoin(
        TeacherProfile, User.id == TeacherProfile.user_id
    ).outerjoin(
        Course, User.id == Course.teacher_id
    ).group_by(User.id, TeacherProfile.id).all()
    
    teacher_list = []
    # Calculate average rating globally for template display consistency
    global_avg_rating = db.session.query(func.avg(CourseRating.rating)).scalar()
    
    for user, profile, courses_taught_count in teachers_data:
        teacher_list.append({
            'id': user.id,
            'name': user.username,
            'email': user.email,
            'status': profile.verification_status if profile else 'Incomplete',
            'subject': profile.teaching_specialities if profile else 'N/A',
            'rating': round(global_avg_rating, 1) if global_avg_rating else 'N/A',
            'courses': courses_taught_count,
            'docs': profile.identity_proof_path is not None if profile else False
        })
    return teacher_list

def get_student_data():
    """Fetches all students and attaches enrollment count and profile progress."""
    # Query to count enrolled courses for each student
    students_data = db.session.query(
        User,
        StudentProfile,
        func.count(enrollments.c.course_id).label('enrolled_count')
    ).filter(User.role == 'student').outerjoin(
        StudentProfile, User.id == StudentProfile.user_id
    ).outerjoin(
        enrollments, User.id == enrollments.c.student_id
    ).group_by(User.id, StudentProfile.id).all()
    
    student_list = []
    for user, profile, enrolled_count in students_data:
        student_list.append({
            'id': user.id,
            'name': user.username,
            'email': user.email,
            'courses': enrolled_count,
            'status': 'Active' if enrolled_count > 0 else 'Inactive',
            'progress': profile.completion_score if profile else 0
        })
    return student_list

def get_course_data():
    """Fetches all courses for management view."""
    return Course.query.all()

def get_course_category_counts():
    """Returns a list of tuples: (category_name, count)."""
    categories = db.session.query(
        Course.category, func.count(Course.id)
    ).filter(Course.category.isnot(None), Course.category != '').group_by(Course.category).all()
    return categories

# --- Route Definitions ---

@admin.route('/dashboard')
@login_required 
@role_required('admin') 
def dashboard():
    return redirect(url_for('admin.overview'))

@admin.route('/overview')
@login_required 
@role_required('admin') 
def overview():
    # Calculate core analytics (using func.count)
    total_students = User.query.filter_by(role='student').count()
    total_teachers = User.query.filter_by(role='teacher').count()
    active_courses = Course.query.count()
    
    pending_approvals = TeacherProfile.query.filter_by(verification_status='Pending Review').count() 
    
    analytics = {
        'totalStudents': total_students,
        'totalTeachers': total_teachers,
        'activeCourses': active_courses,
        'pendingApprovals': pending_approvals,
        'revenue_monthly': '₹12,45,000',
        'revenue_weekly': '₹3,10,000'
    }
    
    categories = get_course_category_counts()
    
    return render_template(TEMPLATE_NAME, active_view='overview', analytics=analytics, categories=categories)

@admin.route('/manage_teachers')
@login_required
@role_required('admin')
def manage_teachers():
    teachers = get_teacher_data()
    return render_template(TEMPLATE_NAME, active_view='teachers', teachers=teachers)

@admin.route('/manage_students')
@login_required
@role_required('admin')
def manage_students():
    students = get_student_data()
    return render_template(TEMPLATE_NAME, active_view='students', students=students)
                           
@admin.route('/manage_courses')
@login_required
@role_required('admin')
def manage_courses():
    courses = get_course_data()
    return render_template(TEMPLATE_NAME, active_view='courses', courses=courses)
                           
@admin.route('/manage_categories')
@login_required
@role_required('admin')
def manage_categories():
    categories = get_course_category_counts()
    return render_template(TEMPLATE_NAME, active_view='categories', categories=categories)


# --- Teacher Details and Approval Routes ---

@admin.route('/review_teacher/<int:user_id>')
@login_required
@role_required('admin')
def review_teacher(user_id):
    """Displays detailed teacher profile and documents for approval."""
    user = User.query.get_or_404(user_id)
    profile = TeacherProfile.query.filter_by(user_id=user.id).first_or_404()
    courses = user.courses_taught.all()
    
    return render_template('admin/teacher_details.html',
                           user=user,
                           profile=profile,
                           courses=courses,
                           title=f"Review: {user.username}")

@admin.route('/approve_teacher/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def approve_teacher(user_id):
    """Marks teacher as 'Approved'."""
    profile = TeacherProfile.query.filter_by(user_id=user_id).first_or_404()
    profile.verification_status = 'Approved'
    db.session.commit()
    flash(f"Teacher {profile.user.username} successfully approved.", 'success')
    return redirect(url_for('admin.manage_teachers'))

@admin.route('/reject_teacher/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def reject_teacher(user_id):
    """Marks teacher as 'Rejected' and removes their content visibility."""
    profile = TeacherProfile.query.filter_by(user_id=user_id).first_or_404()
    profile.verification_status = 'Rejected'
    profile.admin_notes = request.form.get('admin_notes') or "Profile rejected due to missing or inadequate credentials."
    
    db.session.commit()
    flash(f"Teacher {profile.user.username} rejected. Courses will be hidden from students.", 'danger')
    return redirect(url_for('admin.manage_teachers'))


# Placeholder routes remain unchanged
@admin.route('/reports')
@login_required
@role_required('admin')
def reports():
    return render_template(TEMPLATE_NAME, active_view='reports')

@admin.route('/settings')
@login_required
@role_required('admin')
def settings():
    return render_template(TEMPLATE_NAME, active_view='settings')