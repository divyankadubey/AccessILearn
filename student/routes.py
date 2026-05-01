from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, make_response
from flask_login import login_required, current_user
from __init__ import db
from decorators import role_required
from models import User, Course, Module, StudentProfile, enrollments, Lesson, ModuleCompletion, CourseRating
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import datetime as dt 
from io import BytesIO
from reportlab.pdfgen import canvas 
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.colors import HexColor, black, blue, green, grey, white
from reportlab.lib.utils import ImageReader

student = Blueprint('student', __name__, template_folder='templates/student')

# Helper function definitions (omitted for brevity)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def handle_file_upload(request_file, path_attribute, user_id, UPLOAD_FOLDER):
    """Handles saving file and returns web-standard path."""
    file = request_file
    if file and file.filename != '' and allowed_file(file.filename):
        field_name = path_attribute.replace('_path', '').replace('profile_photo', 'photo')
        filename = secure_filename(f"{field_name}_{user_id}_{file.filename}")
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        db_path = os.path.join('uploads', str(user_id), filename)
        return db_path.replace(os.path.sep, '/') 
    return None

def calculate_completion(profile, user):
    """Calculates profile completion percentage."""
    fields = [profile.phone_number, profile.date_of_birth, profile.gender, profile.city, profile.country, profile.institution]
    completed_fields = sum(1 for field in fields if field)
    total_fields = len(fields)
    return int((completed_fields / total_fields) * 100) if total_fields else 0

def is_module_completed(user_id, module_id):
    """Checks the database for a module completion record."""
    return ModuleCompletion.query.filter_by(user_id=user_id, module_id=module_id).first()

def get_course_progress(course, user_id):
    """Calculates the percentage of modules completed for a given course."""
    total_modules = course.modules.count()
    if total_modules == 0:
        return 0
    
    completed_modules = ModuleCompletion.query.filter_by(
        user_id=user_id, 
        course_id=course.id
    ).count()
    
    progress = int((completed_modules / total_modules) * 100)
    return progress

def get_completed_status(course, user_id):
    """Checks if a course is 100% completed."""
    total_modules = course.modules.count()
    if total_modules == 0:
        return False
    
    completed_modules = ModuleCompletion.query.filter_by(
        user_id=user_id, 
        course_id=course.id
    ).count()
    
    return completed_modules == total_modules

def load_courses_with_progress(course_list, user_id, is_completed_view=False):
    """Utility to attach progress, completion, and rating status to a list of courses."""
    courses_data = []
    for course in course_list:
        progress = get_course_progress(course, user_id)
        
        # Check if rated
        rated = CourseRating.query.filter_by(user_id=user_id, course_id=course.id).first()
        is_completed = get_completed_status(course, user_id)

        courses_data.append({
            'course': course,
            'progress': 100 if is_completed_view and is_completed else progress,
            'is_enrolled': course in current_user.courses_enrolled,
            'is_completed': is_completed,
            'is_rated': rated is not None,
            'rating_value': rated.rating if rated else None
        })
    return courses_data

def generate_pdf_certificate(student_name, course_name, completion_date):
    """
    Creates a downloadable PDF certificate. (ReportLab drawing logic remains unchanged)
    """
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter 

    # --- Certificate PDF Drawing Logic ---
    DARK_BLUE = HexColor("#1E3F66")
    MID_BLUE = HexColor("#2A7DE1")
    LIGHT_BLUE = HexColor("#8CD7F7")
    TEAL = HexColor("#00BCD4")
    TEXT_GREY = HexColor("#555555")

    try:
        logo_path = os.path.join(current_app.root_path, 'static', 'images', 'accessilearn_logo.png')
        accessilearn_logo = ImageReader(logo_path)
    except Exception:
        accessilearn_logo = None

    try:
        badge_path = os.path.join(current_app.root_path, 'static', 'images', 'completion_badge.png')
        completion_badge = ImageReader(badge_path)
    except Exception:
        completion_badge = None

    p.setStrokeColor(LIGHT_BLUE)
    p.setLineWidth(2)
    p.rect(20, 20, width - 40, height - 40)
    p.setStrokeColor(MID_BLUE)
    p.setLineWidth(1)
    p.rect(25, 25, width - 50, height - 50)
    
    p.setFillColor(DARK_BLUE)
    path = p.beginPath()
    path.moveTo(0, height)
    path.curveTo(width * 0.3, height, width * 0.1, height * 0.7, 0, height * 0.8)
    path.lineTo(0, height)
    path.close()
    p.drawPath(path, fill=1, stroke=0)

    p.setFillColor(MID_BLUE)
    path = p.beginPath()
    path.moveTo(0, height)
    path.curveTo(width * 0.35, height, width * 0.15, height * 0.75, 0, height * 0.85)
    path.lineTo(0, height)
    path.close()
    p.drawPath(path, fill=1, stroke=0)

    p.setFillColor(TEAL)
    path = p.beginPath()
    path.moveTo(0, height)
    path.curveTo(width * 0.4, height, width * 0.2, height * 0.8, 0, height * 0.9)
    path.lineTo(0, height)
    path.close()
    p.drawPath(path, fill=1, stroke=0)

    p.setFillColor(DARK_BLUE)
    path = p.beginPath()
    path.moveTo(width, 0)
    path.curveTo(width * 0.7, 0, width * 0.9, height * 0.3, width, height * 0.2)
    path.lineTo(width, 0)
    path.close()
    p.drawPath(path, fill=1, stroke=0)

    p.setFillColor(MID_BLUE)
    path = p.beginPath()
    path.moveTo(width, 0)
    path.curveTo(width * 0.65, 0, width * 0.85, height * 0.25, width, height * 0.15)
    path.lineTo(width, 0)
    path.close()
    p.drawPath(path, fill=1, stroke=0)

    p.setFillColor(TEAL)
    path = p.beginPath()
    path.moveTo(width, 0)
    path.curveTo(width * 0.6, 0, width * 0.8, height * 0.2, width, height * 0.1)
    path.lineTo(width, 0)
    path.close()

    p.setFillColor(DARK_BLUE)
    p.setFont("Helvetica-Bold", 36)
    p.drawCentredString(width/2, height - 100, "CERTIFICATE OF COMPLETION")

    p.setStrokeColor(MID_BLUE)
    p.setDash([6, 3])
    p.line(width/2 - 100, height - 120, width/2 + 100, height - 120)
    p.setDash([])

    p.setFillColor(TEXT_GREY)
    p.setFont("Helvetica", 14)
    p.drawCentredString(width/2, height - 160, "This is presented to :")

    p.setFillColor(DARK_BLUE)
    p.setFont("Helvetica-BoldOblique", 36) 
    p.drawCentredString(width/2, height - 210, current_user.username)

    p.setStrokeColor(LIGHT_BLUE)
    p.setLineWidth(1)
    p.line(width/2 - 150, height - 230, width/2 + 150, height - 230)

    p.setFillColor(TEXT_GREY)
    p.setFont("Helvetica", 16)
    completion_text = f"completed the course as a student at AccessiLearn for"
    p.drawCentredString(width/2, height - 270, completion_text)

    p.setFillColor(DARK_BLUE)
    p.setFont("Helvetica-Bold", 24)
    p.drawCentredString(width/2, height - 300, course_name)
    
    p.setFillColor(TEXT_GREY)
    p.setFont("Helvetica", 12)
    p.drawCentredString(width/2, height - 325, f"on {completion_date.strftime('%B %d, %Y')}")

    p.setStrokeColor(DARK_BLUE)
    p.setLineWidth(1)
    p.line(width/2 - 150, height - 445, width/2 + 150, height - 445)

    p.setFillColor(DARK_BLUE)
    p.setFont("Helvetica-Bold", 12)
    p.drawCentredString(width/2, height - 460, "ACCESSILERN ADMINISTRATION")
    
    if completion_badge:
        badge_width = 70
        badge_height = 70
        badge_x = (width / 2) - (badge_width / 2)
        badge_y = height - 430 - (badge_height / 2)
        p.drawImage(completion_badge, badge_x, badge_y, width=badge_width, height=badge_height)
    
    if accessilearn_logo:
        logo_width = 80
        logo_height = 20 
        p.drawImage(accessilearn_logo, 40, height - 60, width=logo_width, height=logo_height)


    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer

# --- 1. Dashboard (Main Launchpad - UPDATED) ---
@student.route('/dashboard')
@login_required
@role_required('student')
def dashboard():
    enrolled_courses = current_user.courses_enrolled
    
    courses_with_progress = []
    for course in enrolled_courses:
        progress = get_course_progress(course, current_user.id)
        courses_with_progress.append({
            'course': course,
            'progress': progress
        })
    
    return render_template('student/dashboard.html', 
                           enrolled_courses=courses_with_progress, # Pass the new list
                           title='Student Dashboard')

# --- 2. Course Catalog Helper ---
def load_courses_with_progress(course_list, user_id, is_completed_view=False):
    """Utility to attach progress, completion, and rating status to a list of courses."""
    courses_data = []
    for course in course_list:
        progress = get_course_progress(course, user_id)
        
        # Check if rated
        rated = CourseRating.query.filter_by(user_id=user_id, course_id=course.id).first()
        is_completed = get_completed_status(course, user_id)

        courses_data.append({
            'course': course,
            'progress': 100 if is_completed_view and is_completed else progress,
            'is_enrolled': course in current_user.courses_enrolled,
            'is_completed': is_completed,
            'is_rated': rated is not None,
            'rating_value': rated.rating if rated else None
        })
    return courses_data

# --- 3. All Courses (Search and Browse) ---
@student.route('/courses/all')
@login_required
@role_required('student')
def browse_courses():
    all_courses = Course.query.all()
    enrolled_course_ids = [c.id for c in current_user.courses_enrolled]
    
    courses_data = load_courses_with_progress(all_courses, current_user.id)

    return render_template('student/course_catalog.html', 
                           page_title='All Courses',
                           active_tab='all',
                           courses=courses_data,
                           enrolled_ids=enrolled_course_ids)

# --- 4. Enrolled Courses ---
@student.route('/courses/enrolled')
@login_required
@role_required('student')
def enrolled_courses():
    enrolled_list = current_user.courses_enrolled
    courses_data = load_courses_with_progress(enrolled_list, current_user.id)

    return render_template('student/course_catalog.html', 
                           page_title='My Enrolled Courses',
                           active_tab='enrolled',
                           courses=courses_data,
                           enrolled_ids=[c.id for c in enrolled_list])


# --- 5. Recommended Courses (Placeholder) ---
@student.route('/courses/recommended')
@login_required
@role_required('student')
def recommended_courses():
    recommended_list = Course.query.limit(2).all()
    courses_data = load_courses_with_progress(recommended_list, current_user.id)
    
    return render_template('student/course_catalog.html', 
                           page_title='Recommended for You',
                           active_tab='recommended',
                           courses=courses_data,
                           enrolled_ids=[c.id for c in current_user.courses_enrolled])

# --- 6. Completed Courses ---
@student.route('/courses/completed')
@login_required
@role_required('student')
def completed_courses():
    all_enrolled = current_user.courses_enrolled
    completed_list = [c for c in all_enrolled if get_completed_status(c, current_user.id)]
    
    courses_data = load_courses_with_progress(completed_list, current_user.id, is_completed_view=True)
    
    return render_template('student/course_catalog.html', 
                           page_title='Completed Courses',
                           active_tab='completed',
                           courses=courses_data,
                           enrolled_ids=[])

# --- 7. Enroll in a Course (Action) ---
@student.route('/enroll/<int:course_id>', methods=['POST'])
@login_required
@role_required('student')
def enroll_course(course_id):
    course = Course.query.get_or_404(course_id)
    
    if course in current_user.courses_enrolled:
        flash(f'You are already enrolled in "{course.title}".', 'warning')
        return redirect(url_for('student.dashboard'))

    current_user.courses_enrolled.append(course)
    db.session.commit()
    
    flash(f'Successfully enrolled in "{course.title}"!', 'success')
    return redirect(url_for('student.dashboard'))

# --- 8. View Course Content ---
@student.route('/course/<int:course_id>')
@login_required
@role_required('student')
def view_course(course_id):
    course = Course.query.get_or_404(course_id)
    
    if course not in current_user.courses_enrolled:
        flash('You must be enrolled to view this course content.', 'danger')
        return redirect(url_for('student.browse_courses'))

    modules = course.modules.order_by(Module.id).all() 
    
    completion_statuses = {
        m.module_id: True for m in ModuleCompletion.query.filter_by(user_id=current_user.id, course_id=course.id).all()
    }
    
    total_modules = course.modules.count()
    completed_modules = len(completion_statuses)
    course_completed = total_modules > 0 and total_modules == completed_modules
    
    return render_template('student/view_course.html', 
                           course=course, 
                           modules=modules,
                           completion_statuses=completion_statuses, 
                           course_completed=course_completed,     
                           title=course.title,
                           Lesson=Lesson)

@student.route('/course/complete_module/<int:module_id>', methods=['POST'])
@login_required
@role_required('student')
def mark_module_complete(module_id):
    module = Module.query.get_or_404(module_id)
    course = module.course

    if is_module_completed(current_user.id, module_id):
        flash("Module already marked complete.", "warning")
        return redirect(url_for('student.view_course', course_id=course.id))

    previous_module = Module.query.filter_by(course_id=course.id, order=module.order - 1).first()
    if previous_module and not is_module_completed(current_user.id, previous_module.id):
        flash("Please complete the previous module first.", "danger")
        return redirect(url_for('student.view_course', course_id=course.id))

    completion_record = ModuleCompletion(user_id=current_user.id, module_id=module_id, course_id=course.id)
    db.session.add(completion_record)
    db.session.commit()
    flash(f'"{module.title}" completed!', 'success')
    
    total_modules = course.modules.count()
    completed_modules = ModuleCompletion.query.filter_by(user_id=current_user.id, course_id=course.id).count()

    next_module = Module.query.filter_by(course_id=course.id, order=module.order + 1).first()
    
    if next_module:
        return redirect(url_for('student.view_course', course_id=course.id, _anchor=f'module-{next_module.id}'))
    else:
        return redirect(url_for('student.view_course', course_id=course.id, _anchor='course-completed-section'))


@student.route('/course/generate_certificate/<int:course_id>')
@login_required
@role_required('student')
def generate_certificate(course_id):
    course = Course.query.get_or_404(course_id)
    
    total_modules = course.modules.count()
    completed_modules = ModuleCompletion.query.filter_by(user_id=current_user.id, course_id=course.id).count()

    if total_modules == 0 or completed_modules != total_modules:
        flash("Course not fully completed. Cannot generate certificate.", "danger")
        return redirect(url_for('student.view_course', course_id=course_id))

    completion_date = datetime.now()
    pdf_buffer = generate_pdf_certificate(current_user.username, course.title, completion_date)
    
    from flask import make_response
    response = make_response(pdf_buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=Certificate_{course.title.replace(" ", "_")}.pdf'
    return response

@student.route('/course/submit_rating/<string:course_id>', methods=['POST'])
@login_required
@role_required('student')
def submit_rating(course_id):
    
    # CRITICAL FIX: Manually convert course_id to integer here
    try:
        course_id = int(course_id)
    except ValueError:
        flash("Invalid course ID provided.", "danger")
        return redirect(url_for('student.browse_courses'))
        
    course = Course.query.get_or_404(course_id)
    
    # Check if the course is completed before allowing rating
    if not get_completed_status(course, current_user.id):
        flash("You must complete the course before submitting a rating.", "danger")
        return redirect(url_for('student.enrolled_courses'))
        
    rating_value = request.form.get('rating', type=int)
    feedback_text = request.form.get('feedback_text')

    if rating_value is None or rating_value < 1 or rating_value > 5:
        flash("Invalid rating submitted.", "danger")
        return redirect(url_for('student.enrolled_courses'))

    # Check for existing rating to prevent UniqueViolation
    existing_rating = CourseRating.query.filter_by(user_id=current_user.id, course_id=course.id).first()

    if existing_rating:
        existing_rating.rating = rating_value
        existing_rating.feedback_text = feedback_text
        flash(f"Rating for '{course.title}' updated!", "success")
    else:
        new_rating = CourseRating(
            user_id=current_user.id,
            course_id=course.id,
            rating=rating_value,
            feedback_text=feedback_text
        )
        db.session.add(new_rating)
        flash(f"Thank you for rating '{course.title}'!", "success")
    
    db.session.commit()
    return redirect(url_for('student.completed_courses'))
@student.route('/generate_dub/<int:lesson_id>/<string:lang>', methods=['POST'])
@login_required
@role_required('student')
def generate_dub_endpoint(lesson_id, lang):
    try:
        from ai.generate_dubs import generate_dubs

        success = generate_dubs(lesson_id, lang)

        if success:
            lesson = Lesson.query.get(lesson_id)

            file_path = ""

            if lang == "hi":
                file_path = lesson.hindi_path
            elif lang == "ta":
                file_path = lesson.tamil_path
            elif lang == "te":
                file_path = lesson.telugu_path

            return {"status": "success", "message": "Dub created!", 
                    "url": url_for('static', filename=file_path)}
        
        return {"status": "error", "message": "Dub generation failed"}

    except Exception as e:
        print("Dub Error:", e)
        return {"status": "error", "message": "Server error while generating dub"}


@student.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required('student')
def student_profile_management():
    profile = current_user.student_profile
    if profile is None:
        profile = StudentProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()
    
    user_id_str = str(current_user.id)
    UPLOAD_DIR = os.path.join(current_app.root_path, 'static', 'uploads')
    UPLOAD_FOLDER = os.path.join(UPLOAD_DIR, user_id_str)

    if request.method == 'POST':
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        
        profile.phone_number = request.form.get('phone_number')
        
        dob_str = request.form.get('date_of_birth')
        if dob_str:
            try:
                profile.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                profile.date_of_birth = None 
        else:
            profile.date_of_birth = None
            
        profile.gender = request.form.get('gender')
        profile.city = request.form.get('city')
        profile.country = request.form.get('country')
        profile.institution = request.form.get('institution')
        profile.course_program = request.form.get('course_program')
        profile.year_semester = request.form.get('year_semester')

        if 'profile_photo' in request.files:
            file = request.files['profile_photo']
            path = handle_file_upload(file, 'profile_photo_path', current_user.id, UPLOAD_FOLDER)
            if path:
                profile.profile_photo_path = path

        profile.completion_score = calculate_completion(profile, current_user)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('student.student_profile_management'))

    completion_score = calculate_completion(profile, current_user)
    
    return render_template('student/profile.html', 
                           profile=profile,
                           user=current_user,
                           completion_score=completion_score,
                           title='My Profile')
    # --- 9. View Single Lesson Page (REQUIRED FOR DUBBING) ---
@student.route('/lesson/<int:lesson_id>')
@login_required
@role_required('student')
def view_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)

    return render_template(
        "student/view_lesson.html",
        lesson=lesson
    )
