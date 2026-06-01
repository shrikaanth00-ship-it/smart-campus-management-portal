from flask import Blueprint, render_template, request, redirect, url_for, flash
import sqlite3
import json
from modules.database import get_db_connection
from werkzeug.security import generate_password_hash

registration_bp = Blueprint('registration', __name__, template_folder='../../templates')

def evaluate_grade(marks):
    """Calculates letter grade and qualitative performance remarks based on marks."""
    if marks >= 90:
        return 'A', "Outstanding academic performance. Keep it up!"
    elif marks >= 80:
        return 'B', "Strong academic record. Very good work."
    elif marks >= 70:
        return 'C', "Good performance, with room for improvement in some areas."
    elif marks >= 60:
        return 'D', "Satisfactory. Needs more consistency."
    elif marks >= 50:
        return 'E', "Passed. Needs significant improvement and effort."
    else:
        return 'F', "Unsatisfactory. Remedial classes recommended."

@registration_bp.route('/registration', methods=['GET'])
def register_student():
    """Renders the student registration form page."""
    return render_template('registration.html')

@registration_bp.route('/registration/add', methods=['POST'])
def add_student():
    """Validates and processes registration forms, updating SQLite tables."""
    student_id = request.form.get('student_id', '').strip().upper()
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    dob = request.form.get('dob', '').strip()
    marks_str = request.form.get('marks', '').strip()
    clubs_list = request.form.getlist('clubs')
    
    # 1. Validation
    if not student_id or not name or not email or not dob or not marks_str:
        flash("All fields are required!", "error")
        return redirect(url_for('registration.register_student'))
        
    try:
        marks = int(marks_str)
        if not (0 <= marks <= 100):
            flash("Marks must be between 0 and 100!", "error")
            return redirect(url_for('registration.register_student'))
    except ValueError:
        flash("Marks must be a valid integer!", "error")
        return redirect(url_for('registration.register_student'))
        
    # 2. Grade and Remark Evaluation
    grade, remark = evaluate_grade(marks)
    
    # Comma-separated list for sets event analysis
    clubs = ",".join(clubs_list) if clubs_list else ""
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Insert into students table
        cursor.execute(
            "INSERT INTO students (student_id, name, email, dob, marks, grade, remarks, clubs) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (student_id, name, email, dob, marks, grade, remark, clubs)
        )
        
        # Initialize Fees record (Tuition default $2000.0)
        cursor.execute(
            "INSERT INTO fees (student_id, tuition_fee, hostel_fee, transport_fee, total_fee, paid_status) VALUES (?, 2000.0, 0.0, 0.0, 2000.0, 'Unpaid')",
            (student_id,)
        )
        
        # Initialize Academic record
        subject_marks = json.dumps({"Core Subjects": marks})
        gpa = round(marks / 20.0, 2)  # GPA out of 5.0
        cursor.execute(
            "INSERT INTO academic_records (student_id, subject_marks, gpa) VALUES (?, ?, ?)",
            (student_id, subject_marks, gpa)
        )
        
        # Create corresponding student user account
        password_hash = generate_password_hash(student_id)
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, student_id) VALUES (?, ?, 'student', ?)",
            (student_id, password_hash, student_id)
        )
        
        conn.commit()
        flash(
            f"Student Registered Successfully<br><br>"
            f"<strong>Login Credentials:</strong><br>"
            f"Username: {student_id}<br>"
            f"Default Password: {student_id}",
            "success"
        )
    except sqlite3.IntegrityError as e:
        conn.rollback()
        flash(f"Integrity Error: Student ID or Email already exists on record! Details: {str(e)}", "error")
    except Exception as e:
        conn.rollback()
        flash(f"Database Error: Could not save records. Details: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('registration.register_student'))
