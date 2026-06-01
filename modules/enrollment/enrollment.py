from flask import Blueprint, render_template, request, redirect, url_for, flash
import sqlite3
from modules.database import get_db_connection

enrollment_bp = Blueprint('enrollment', __name__, template_folder='../../templates')

@enrollment_bp.route('/enrollment', methods=['GET'])
def enroll_page():
    """Renders the course administration and enrollment console."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch all students for drop-downs
    students = cursor.execute("SELECT student_id, name FROM students ORDER BY name").fetchall()
    
    # Fetch all courses
    courses = cursor.execute("SELECT course_code, course_name, credits FROM courses ORDER BY course_code").fetchall()
    
    # Fetch active enrollments with student and course details
    enrollments = cursor.execute('''
        SELECT e.id, e.student_id, s.name as student_name, e.course_code, c.course_name, c.credits
        FROM enrollments e
        JOIN students s ON e.student_id = s.student_id
        JOIN courses c ON e.course_code = c.course_code
        ORDER BY e.enrollment_date DESC
    ''').fetchall()
    
    conn.close()
    return render_template('enrollment.html', students=students, courses=courses, enrollments=enrollments)

@enrollment_bp.route('/enrollment/course/add', methods=['POST'])
def add_course():
    """Processes course creation, validating alphanumeric codes and numeric credit bounds."""
    course_code = request.form.get('course_code', '').strip().upper()
    course_name = request.form.get('course_name', '').strip()
    credits_str = request.form.get('credits', '').strip()
    
    if not course_code or not course_name or not credits_str:
        flash("All course fields are required!", "error")
        return redirect(url_for('enrollment.enroll_page'))
        
    try:
        credits = int(credits_str)
        if not (1 <= credits <= 6):
            flash("Course credits must be between 1 and 6!", "error")
            return redirect(url_for('enrollment.enroll_page'))
    except ValueError:
        flash("Credits must be a valid integer!", "error")
        return redirect(url_for('enrollment.enroll_page'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO courses (course_code, course_name, credits) VALUES (?, ?, ?)",
            (course_code, course_name, credits)
        )
        conn.commit()
        flash(f"Course '{course_name}' ({course_code}) created successfully!", "success")
    except sqlite3.IntegrityError:
        flash(f"Error: Course Code '{course_code}' already exists!", "error")
    except Exception as e:
        flash(f"Database Error: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('enrollment.enroll_page'))

@enrollment_bp.route('/enrollment/student/enroll', methods=['POST'])
def enroll_student():
    """Enrolls a student in a course, validating maximum credits (16) and course caps (5)."""
    student_id = request.form.get('student_id', '')
    course_code = request.form.get('course_code', '')
    
    if not student_id or not course_code:
        flash("Please select both a student and a course!", "error")
        return redirect(url_for('enrollment.enroll_page'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Check if already enrolled
        existing = cursor.execute(
            "SELECT COUNT(*) FROM enrollments WHERE student_id = ? AND course_code = ?",
            (student_id, course_code)
        ).fetchone()[0]
        
        if existing > 0:
            flash("Error: Student is already enrolled in this course!", "error")
            return redirect(url_for('enrollment.enroll_page'))
            
        # Get target course credits
        target_course = cursor.execute(
            "SELECT course_name, credits FROM courses WHERE course_code = ?",
            (course_code,)
        ).fetchone()
        
        if not target_course:
            flash("Error: Target course does not exist!", "error")
            return redirect(url_for('enrollment.enroll_page'))
            
        course_name, target_credits = target_course['course_name'], target_course['credits']
        
        # Calculate current enrollment load
        load_info = cursor.execute('''
            SELECT COUNT(e.course_code) as course_count, SUM(c.credits) as total_credits
            FROM enrollments e
            JOIN courses c ON e.course_code = c.course_code
            WHERE e.student_id = ?
        ''', (student_id,)).fetchone()
        
        current_courses = load_info['course_count'] or 0
        current_credits = load_info['total_credits'] or 0
        
        # Enforce maximum validations
        if current_courses >= 5:
            flash(f"Validation Failed: Student is already enrolled in {current_courses} courses (Maximum cap: 5).", "error")
            return redirect(url_for('enrollment.enroll_page'))
            
        if current_credits + target_credits > 16:
            flash(f"Validation Failed: Enrolling in this course would push the student to {current_credits + target_credits} credits (Maximum cap: 16 credits. Current: {current_credits} credits).", "error")
            return redirect(url_for('enrollment.enroll_page'))
            
        # Write enrollment
        cursor.execute(
            "INSERT INTO enrollments (student_id, course_code) VALUES (?, ?)",
            (student_id, course_code)
        )
        conn.commit()
        flash(f"Success: Student enrolled in '{course_name}' ({course_code}) successfully!", "success")
        
    except Exception as e:
        flash(f"Enrollment failed: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('enrollment.enroll_page'))

@enrollment_bp.route('/enrollment/delete/<int:enrollment_id>', methods=['POST'])
def drop_enrollment(enrollment_id):
    """Drops an active student enrollment."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM enrollments WHERE id = ?", (enrollment_id,))
        conn.commit()
        flash("Enrollment dropped successfully.", "success")
    except Exception as e:
        flash(f"Error dropping enrollment: {str(e)}", "error")
    finally:
        conn.close()
    return redirect(url_for('enrollment.enroll_page'))
