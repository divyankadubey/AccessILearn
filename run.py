from AccessILearn_master import create_app, db
from AccessILearn_master.models import User, Course, Module, Lesson, LearningOutcome, Grade, ModuleCompletion, CourseRating, TeacherProfile, StudentProfile

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Course': Course,
        'Module': Module,
        'Lesson': Lesson,
        'LearningOutcome': LearningOutcome,
        'Grade': Grade,
        'ModuleCompletion': ModuleCompletion,
        'CourseRating': CourseRating,
        'TeacherProfile': TeacherProfile,
        'StudentProfile': StudentProfile
    }

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
