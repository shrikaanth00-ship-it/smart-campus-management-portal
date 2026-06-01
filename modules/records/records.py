from flask import Blueprint, render_template, request, redirect, url_for, flash
import sqlite3
import json
from modules.database import get_db_connection
from modules.registration.registration import evaluate_grade

records_bp = Blueprint('records', __name__, template_folder='../../templates')

@records_bp.route('/records', methods=['GET'])
def manage_records():
    """Renders the student records directory and the event set analysis dashboard."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch all students
    students = cursor.execute("SELECT * FROM students ORDER BY student_id").fetchall()
    
    # Calculate Club Sets
    sports_members = []
    coding_members = []
    drama_members = []
    
    for student in students:
        clubs_str = student['clubs'] or ""
        clubs_list = [c.strip() for c in clubs_str.split(",") if c.strip()]
        if "Sports" in clubs_list:
            sports_members.append(student['student_id'])
        if "Coding" in clubs_list:
            coding_members.append(student['student_id'])
        if "Drama" in clubs_list:
            drama_members.append(student['student_id'])
            
    sports_set = set(sports_members)
    coding_set = set(coding_members)
    drama_set = set(drama_members)
    
    # Determine operation if requested
    op = request.args.get('op')
    set_a_name = request.args.get('set_a')
    set_b_name = request.args.get('set_b')
    
    result_ids = set()
    op_label = ""
    
    if op and set_a_name and set_b_name:
        # Resolve sets
        set_map = {
            'sports': (sports_set, "Sports Club"),
            'coding': (coding_set, "Coding Club"),
            'drama': (drama_set, "Drama Club")
        }
        
        sa, label_a = set_map.get(set_a_name, (set(), ""))
        sb, label_b = set_map.get(set_b_name, (set(), ""))
        
        if op == 'union':
            result_ids = sa | sb
            op_label = f"Union ({label_a} ∪ {label_b})"
        elif op == 'intersection':
            result_ids = sa & sb
            op_label = f"Intersection ({label_a} ∩ {label_b})"
        elif op == 'difference':
            result_ids = sa - sb
            op_label = f"Difference ({label_a} - {label_b})"
        elif op == 'sym_difference':
            result_ids = sa ^ sb
            op_label = f"Symmetric Difference ({label_a} Δ {label_b})"
            
    # Retrieve student details for result set
    result_students = []
    if result_ids:
        placeholders = ",".join("?" for _ in result_ids)
        result_students = cursor.execute(
            f"SELECT student_id, name, grade, clubs FROM students WHERE student_id IN ({placeholders})",
            list(result_ids)
        ).fetchall()
        
    conn.close()
    
    return render_template(
        'records.html',
        students=students,
        sports_count=len(sports_set),
        coding_count=len(coding_set),
        drama_count=len(drama_set),
        result_students=result_students,
        op_label=op_label,
        active_op=op,
        active_a=set_a_name,
        active_b=set_b_name
    )

@records_bp.route('/records/edit/<student_id>', methods=['POST'])
def edit_student(student_id):
    """Processes student profile modifications, re-evaluating academic performance scores."""
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    dob = request.form.get('dob', '').strip()
    marks_str = request.form.get('marks', '').strip()
    clubs_list = request.form.getlist('clubs')
    
    if not name or not email or not dob or not marks_str:
        flash("All fields are required for editing!", "error")
        return redirect(url_for('records.manage_records'))
        
    try:
        marks = int(marks_str)
        if not (0 <= marks <= 100):
            flash("Marks must be between 0 and 100!", "error")
            return redirect(url_for('records.manage_records'))
    except ValueError:
        flash("Marks must be a valid integer!", "error")
        return redirect(url_for('records.manage_records'))
        
    grade, remark = evaluate_grade(marks)
    clubs = ",".join(clubs_list) if clubs_list else ""
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Update Student
        cursor.execute('''
            UPDATE students 
            SET name = ?, email = ?, dob = ?, marks = ?, grade = ?, remarks = ?, clubs = ?
            WHERE student_id = ?
        ''', (name, email, dob, marks, grade, remark, clubs, student_id))
        
        # Update Academic Records GPA and core subject marks
        subject_marks = json.dumps({"Core Subjects": marks})
        gpa = round(marks / 20.0, 2)
        cursor.execute('''
            UPDATE academic_records
            SET subject_marks = ?, gpa = ?
            WHERE student_id = ?
        ''', (subject_marks, gpa, student_id))
        
        conn.commit()
        flash(f"Student '{student_id}' updated successfully!", "success")
    except sqlite3.IntegrityError:
        flash("Failed to update: Email is already in use by another student.", "error")
    except Exception as e:
        flash(f"Database error while updating: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('records.manage_records'))

@records_bp.route('/records/delete/<student_id>', methods=['POST'])
def delete_student(student_id):
    """Deletes a student record from the SQLite database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.commit()
        flash(f"Student '{student_id}' has been deleted.", "success")
    except Exception as e:
        flash(f"Error deleting student: {str(e)}", "error")
    finally:
        conn.close()
    return redirect(url_for('records.manage_records'))

@records_bp.route('/records/lookup/<student_id>', methods=['GET'])
def lookup_student(student_id):
    """API endpoint to fetch full student record, courses, and fees for Student Mode lookup."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch student
    student = cursor.execute("SELECT * FROM students WHERE student_id = ?", (student_id,)).fetchone()
    if not student:
        conn.close()
        return {"success": False, "message": "Student ID not found"}, 404
        
    # Fetch courses
    courses = cursor.execute('''
        SELECT c.course_code, c.course_name, c.credits
        FROM enrollments e
        JOIN courses c ON e.course_code = c.course_code
        WHERE e.student_id = ?
    ''', (student_id,)).fetchall()
    
    # Fetch fees
    fees = cursor.execute("SELECT * FROM fees WHERE student_id = ?", (student_id,)).fetchone()
    
    # Fetch academic records (GPA)
    academic = cursor.execute("SELECT gpa FROM academic_records WHERE student_id = ?", (student_id,)).fetchone()
    
    student_data = {
        "student_id": student["student_id"],
        "name": student["name"],
        "email": student["email"],
        "dob": student["dob"],
        "marks": student["marks"],
        "grade": student["grade"],
        "remarks": student["remarks"],
        "clubs": student["clubs"] or "",
        "gpa": academic["gpa"] if academic else round(student["marks"] / 20.0, 2),
        "courses": [{"course_code": c["course_code"], "course_name": c["course_name"], "credits": c["credits"]} for c in courses],
        "fees": {
            "tuition_fee": fees["tuition_fee"] if fees else 0.0,
            "hostel_fee": fees["hostel_fee"] if fees else 0.0,
            "transport_fee": fees["transport_fee"] if fees else 0.0,
            "total_fee": fees["total_fee"] if fees else 0.0,
            "paid_status": fees["paid_status"] if fees else "Unpaid"
        } if fees else None
    }
    
    conn.close()
    return {"success": True, "student": student_data}

