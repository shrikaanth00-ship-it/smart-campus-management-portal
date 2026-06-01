from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from werkzeug.security import check_password_hash
from modules.database import get_db_connection

auth_bp = Blueprint('auth', __name__, template_folder='../../templates')

def login_required(role=None):
    """Decorator to protect routes and enforce role-based authorization."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'username' not in session:
                flash("Please log in to access the system.", "error")
                return redirect(url_for('auth.login'))
            if role and session.get('role') != role:
                flash("Unauthorized access: Restricted to administrators.", "error")
                return redirect(url_for('landing'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Renders the secure login portal and manages authentication sessions."""
    if 'username' in session:
        return redirect(url_for('landing'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        selected_role = request.form.get('role', 'student') # 'admin' or 'student'
        
        if not username or not password:
            flash("Please enter both username/ID and password.", "error")
            return render_template('login.html', selected_role=selected_role)
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check users database
        user = cursor.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            # Verify role selection matches database role to prevent privilege spoofing
            if user['role'] != selected_role:
                flash(f"Incorrect role selection for user '{username}'.", "error")
                return render_template('login.html', selected_role=selected_role)
                
            # Initialize Session variables
            session['username'] = user['username']
            session['role'] = user['role']
            session['student_id'] = user['student_id']

                
            flash(f"Welcome back, {username}! Login successful.", "success")
            return redirect(url_for('landing'))
        else:
            flash("Invalid credentials. Please verify your ID and password.", "error")
            
    return render_template('login.html', selected_role='student')

@auth_bp.route('/logout')
def logout():
    """Destroys session context and redirects to login portal."""
    session.clear()
    flash("You have been successfully logged out.", "success")
    return redirect(url_for('auth.login'))
