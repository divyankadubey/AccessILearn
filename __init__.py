from flask import Flask 
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user # <--- current_user MUST be imported here
from datetime import datetime
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'

def create_app(config_class=Config):
    # CRITICAL FIX: Only import components from flask itself. 
    # current_user must NOT be in this list.
    from flask import render_template, redirect, url_for, flash, request 
    
    app = Flask(__name__)
    app.config.from_object(config_class)


    db.init_app(app)
    login_manager.init_app(app)
    
    # Import Models (required for Flask-SQLAlchemy)
    import models
    
    # Register Blueprints
    from auth.routes import auth as auth_bp
    from admin.routes import admin as admin_bp
    from teacher.routes import teacher as teacher_bp
    from student.routes import student as student_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(student_bp, url_prefix='/student')
    
    # Inject current time function into Jinja context
    @app.context_processor
    def inject_now():
        return {'now': datetime.utcnow()}

    # Main Route
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for(f'{current_user.role}.dashboard'))
        return render_template('index.html', title='Welcome to AccessiLearn')

    return app