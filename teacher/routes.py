from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from __init__ import db

from decorators import role_required
from models import Course, Module, User, TeacherProfile, LearningOutcome, Lesson
from werkzeug.utils import secure_filename
import os

teacher = Blueprint('teacher', __name__, template_folder='templates/teacher')

# Define the allowed file types for uploads
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
VIDEO_EXTENSIONS = {'mp4', 'mov', 'avi'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def allowed_video(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in VIDEO_EXTENSIONS

# --- Helper function for file uploads (FIXED PATH SEPARATOR ISSUE) ---
def handle_file_upload(request_file, path_attribute, user_id, UPLOAD_FOLDER, is_video=False):
    """
    Handles saving a single file and returns the relative path for the database, 
    ensuring web-standard forward slashes are used.
    """
    file = request_file
    if file and file.filename != '' and (allowed_video(file.filename) if is_video else allowed_file(file.filename)):
        field_name = path_attribute.replace('_path', '').replace('display_', 'photo')
        filename = secure_filename(f"{field_name}_{user_id}_{file.filename}")
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # FINAL FIX: Convert all OS-specific separators (\ on Windows) to web standard separators (/)
        db_path = os.path.join('uploads', str(user_id), filename)
        return db_path.replace(os.path.sep, '/') 
    return None

# --- 1. Dashboard ---
@teacher.route('/dashboard')
@login_required
@role_required('teacher')
def dashboard():
    courses = current_user.courses_taught.all() 
    return render_template('teacher/dashboard.html', 
                           courses=courses, 
                           title='Teacher Dashboard')

# --- 2. Course Builder (New Complex Route for CRUD) ---
@teacher.route('/course/builder/<int:course_id>', methods=['GET', 'POST'])
@teacher.route('/course/new', methods=['GET', 'POST'])
@login_required
@role_required('teacher')
def course_builder(course_id=None):
    if course_id:
        course = Course.query.get_or_404(course_id)
        if course.teacher != current_user:
            flash('You are not authorized to edit this course.', 'danger')
            return redirect(url_for('teacher.dashboard'))
    else:
        course = Course(teacher=current_user)

    user_id_str = str(current_user.id)
    UPLOAD_DIR = os.path.join(current_app.root_path, 'static', 'uploads')
    UPLOAD_FOLDER = os.path.join(UPLOAD_DIR, user_id_str)
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    if request.method == 'POST':
        is_new_course = (course.id is None)
        new_title = request.form.get('course_title')

        # --- CRITICAL FIX: Ensure title is set before initial commit ---
        if is_new_course:
            if not new_title:
                flash('Course Title is required to start a new course.', 'danger')
                return redirect(url_for('teacher.course_builder')) 
            
            course.title = new_title 
            db.session.add(course)
            db.session.commit()
            flash(f'New course draft "{course.title}" created.', 'info')
        else:
            course.title = new_title
        
        # --- 1. Course Identity & Marketing (Update non-mandatory fields) ---
        course.subtitle = request.form.get('course_subtitle')
        course.target_audience = request.form.get('target_audience')
        course.prerequisites = request.form.get('prerequisites')
        course.category = ','.join(request.form.getlist('course_category'))

        # Handle Cover Image Upload
        cover_image = request.files.get('course_cover_image')
        if cover_image and cover_image.filename != '':
            path = handle_file_upload(cover_image, 'cover_image_path', current_user.id, UPLOAD_FOLDER)
            if path:
                course.cover_image_path = path

        # --- 2. Learning Outcomes ---
        LearningOutcome.query.filter_by(course_id=course.id).delete()
        outcomes = request.form.getlist('key_takeaways[]')
        for description in outcomes:
            if description.strip():
                db.session.add(LearningOutcome(course=course, description=description))
                
        course.difficulty = request.form.get('course_difficulty')
        
        # --- 4. Assessment, Resources & Pricing ---
        course.final_assignment_description = request.form.get('final_assignment_description')
        course.certification_requirements = ','.join(request.form.getlist('certification_requirements'))
        course.pricing_tier = request.form.get('pricing_tier')
        course.price_in_inr = request.form.get('final_price', type=float)

        db.session.commit()
        
        # --- Provide explicit success message based on button press ---
        save_action = request.form.get('save_action')
        
        if save_action == 'submit':
            # This is where you would update course status to 'Pending Review'
            flash('Course successfully submitted for Admin Review! We will review it shortly.', 'success')
        else:
            flash('Course draft saved successfully!', 'draft-success') # Triggers pop-up modal
            
        return redirect(url_for('teacher.course_builder', course_id=course.id))

    # GET Request Logic
    # FIX: Safely set total_estimated_time to 0 if None in Python
    if course.total_estimated_time is None:
        course.total_estimated_time = 0
        
    course_data = {
        'course': course,
        'modules': course.modules.order_by(Module.order).all() if course.id else [],
        'outcomes': course.outcomes.all() if course.id else [],
        'Lesson': Lesson
    }
    return render_template('teacher/course_builder.html', **course_data, title='Course Builder')

# --- Curriculum Endpoints (Includes add_module/add_lesson logic) ---
@teacher.route('/curriculum/add_module/<int:course_id>', methods=['POST'])
@login_required
@role_required('teacher')
def add_module(course_id):
    course = Course.query.get_or_404(course_id)
    if course.teacher != current_user: return redirect(url_for('teacher.dashboard'))
    max_order = db.session.query(db.func.max(Module.order)).filter(Module.course_id == course_id).scalar()
    new_order = (max_order or 0) + 1
    new_module_title = request.form.get('new_module_title', f'Section {new_order}')
    new_module = Module(title=new_module_title, course=course, order=new_order)
    db.session.add(new_module)
    db.session.commit()
    flash(f'Section "{new_module_title}" added.', 'info')
    return redirect(url_for('teacher.course_builder', course_id=course_id))

@teacher.route('/curriculum/add_lesson/<int:module_id>', methods=['POST'])
@login_required
@role_required('teacher')
def add_lesson(module_id):
    module = Module.query.get_or_404(module_id)
    if module.course.teacher != current_user: return redirect(url_for('teacher.dashboard'))
    max_order = db.session.query(db.func.max(Lesson.order)).filter(Lesson.module_id == module_id).scalar()
    new_order = (max_order or 0) + 1
    new_lesson_title = request.form.get('new_lesson_title', f'Lesson {new_order}')
    new_lesson = Lesson(title=new_lesson_title, module=module, order=new_order)
    db.session.add(new_lesson)
    db.session.commit()
    flash(f'Lesson "{new_lesson_title}" added.', 'info')
    return redirect(url_for('teacher.course_builder', course_id=module.course.id))

@teacher.route('/lesson/edit/<int:lesson_id>', methods=['GET', 'POST'])
@login_required
@role_required('teacher')
def edit_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)

    # Permission check
    if lesson.module.course.teacher != current_user:
        return redirect(url_for('teacher.dashboard'))

    user_id_str = str(current_user.id)
    UPLOAD_DIR = os.path.join(current_app.root_path, 'static', 'uploads')
    UPLOAD_FOLDER = os.path.join(UPLOAD_DIR, user_id_str)

    if request.method == 'POST':
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

        # -----------------------------
        # 1. VIDEO UPLOAD
        # -----------------------------
        video_file = request.files.get('video_upload')
        video_path = handle_file_upload(video_file, 'video', current_user.id, UPLOAD_FOLDER, is_video=True)

        if video_path:
            lesson.video_path = video_path

            # Build full absolute path for dubbing script
            full_video_path = os.path.join(current_app.root_path, 'static', video_path)

            # Trigger AI Dubbing (only if language selected)
            try:
                from ai.dubber import generate_dubs
                lang = request.form.get("dub_lang")

                if lang:
                    generate_dubs(lesson.id, lang)

            except Exception as e:
                print("Dubbing Error:", e)
                flash("⚠️ Video saved, but dubbing failed. Check console.", "danger")

        # -----------------------------
        # 2. RESOURCE UPLOAD
        # -----------------------------
        resource_file = request.files.get('resource_upload')
        resource_path = handle_file_upload(resource_file, 'resource', current_user.id, UPLOAD_FOLDER, is_video=False)

        if resource_path:
            lesson.resource_path = resource_path

        # -----------------------------
        # 3. TITLE UPDATE
        # -----------------------------
        lesson.title = request.form.get('lesson_title')

        # -----------------------------
        # SAVE CHANGES
        # -----------------------------
        db.session.commit()

        flash('Lesson updated successfully!', 'success')
        return redirect(url_for('teacher.course_builder', course_id=lesson.module.course.id))

    # -----------------------------
    # GET REQUEST
    # -----------------------------
    return render_template(
        'teacher/edit_lesson.html',
        lesson=lesson,
        course_id=lesson.module.course.id,
        title=f'Edit Lesson: {lesson.title}'
    )

@teacher.route('/lesson/view/<int:lesson_id>')
@login_required
@role_required('teacher')
def view_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    if lesson.module.course.teacher != current_user: 
        flash('You are not authorized to view this lesson.', 'danger')
        return redirect(url_for('teacher.dashboard'))
    return render_template('teacher/view_lesson.html', lesson=lesson, title=f'View Lesson: {lesson.title}')

@teacher.route('/course/edit/<int:course_id>')
@login_required
@role_required('teacher')
def edit_course(course_id):
    return redirect(url_for('teacher.course_builder', course_id=course_id))
    
@teacher.route('/course/new')
@login_required
@role_required('teacher')
def create_course_redirect():
    return redirect(url_for('teacher.course_builder'))

@teacher.route('/course/delete/<int:course_id>', methods=['POST'])
@login_required
@role_required('teacher')
def delete_course_final(course_id):
    course = Course.query.get_or_404(course_id)
    if course.teacher != current_user:
        flash('You are not authorized to delete this course.', 'danger')
        return redirect(url_for('teacher.dashboard'))
    db.session.delete(course)
    db.session.commit()
    flash(f'Course "{course.title}" and all associated data deleted.', 'success')
    return redirect(url_for('teacher.dashboard'))


# --- Profile Management and Settings (Omitted for brevity) ---
@teacher.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required('teacher')
def profile_management():
    profile = current_user.profile
    if profile is None:
        profile = TeacherProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()
    
    user_id_str = str(current_user.id)
    UPLOAD_DIR = os.path.join(current_app.root_path, 'static', 'uploads')
    UPLOAD_FOLDER = os.path.join(UPLOAD_DIR, user_id_str)

    if request.method == 'POST':
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        
        # --- 1. Public Profile Data ---
        profile.professional_headline = request.form.get('professional_headline')
        profile.teaching_bio = request.form.get('teaching_bio')
        profile.teaching_specialities = request.form.get('teaching_specialities')
        profile.years_experience = request.form.get('years_experience', type=int)
        profile.languages_taught = ','.join(request.form.getlist('languages_taught'))
        
        # --- 2. Credentials Data ---
        profile.highest_qualification = request.form.get('highest_qualification')
        
        # --- Handle File Uploads (Public Profile & Credentials ONLY) ---
        files_to_handle = [
            ('display_photo', 'display_photo'),
            ('degree_certificate', 'certificate_path'),
            ('proof_of_identity', 'identity_proof_path'),
            ('industry_proof', 'industry_proof_path'),
            ('cv_resume', 'resume_path'),
        ]

        for field_name, path_attribute in files_to_handle:
            path = handle_file_upload(request.files.get(field_name), path_attribute, current_user.id, UPLOAD_FOLDER)
            if path:
                setattr(profile, path_attribute, path) 

        db.session.commit()
        flash('Public Profile and Credentials saved successfully!', 'success')
        return redirect(url_for('teacher.profile_management'))

    return render_template('teacher/profile.html', 
                           profile=profile, 
                           title='Professional Profile')

# --- Settings Management (NEW ROUTE) ---
@teacher.route('/settings', methods=['GET', 'POST'])
@login_required
@role_required('teacher')
def settings_management():
    profile = current_user.profile
    if profile is None:
        profile = TeacherProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()

    if request.method == 'POST':
        # --- Payout & Tax Information ---
        profile.payout_method = request.form.get('payout_method')
        profile.payout_account_name = request.form.get('payout_account_name')
        profile.tax_id_number = request.form.get('tax_id_number')

        # --- Notification Preferences ---
        profile.notify_email_courses = 'notify_email_courses' in request.form
        profile.notify_dashboard_courses = 'notify_dashboard_courses' in request.form
        profile.notify_email_payouts = 'notify_email_payouts' in request.form
        profile.notify_dashboard_payouts = 'notify_dashboard_payouts' in request.form
        
        # --- Setup & Preferences ---
        profile.default_timezone = request.form.get('default_timezone')
        profile.allow_messaging = 'allow_messaging' in request.form
        profile.enable_qa_forum = 'enable_qa_forum' in request.form
        profile.send_reports = 'send_reports' in request.form
        
        db.session.commit()
        flash('Account settings updated successfully!', 'success')
        return redirect(url_for('teacher.settings_management'))

    return render_template('teacher/settings.html',
                           profile=profile,
                           title='Account Settings')