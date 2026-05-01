from flask import redirect, url_for, flash
from flask_login import current_user
from functools import wraps

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                # Redirect to login if not authenticated
                return redirect(url_for('auth.login'))
            
            # Allow Admin access to all restricted areas
            if current_user.role == 'admin':
                return f(*args, **kwargs)

            if current_user.role != role:
                # Redirect unauthorized users to their own dashboard
                flash("You do not have permission to view this page.", "danger")
                return redirect(url_for(f'{current_user.role}.dashboard')) 

            return f(*args, **kwargs)
        return decorated_function
    return decorator