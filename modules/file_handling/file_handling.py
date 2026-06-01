from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, abort
import os
import sqlite3
from modules.database import get_db_connection

file_handling_bp = Blueprint('file_handling', __name__, template_folder='../../templates')

# Reports storage path in the root folder of the project
REPORTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'reports'))

def ensure_reports_dir():
    """Initializes the reports directory if missing."""
    if not os.path.exists(REPORTS_DIR):
        os.makedirs(REPORTS_DIR)

@file_handling_bp.route('/file-handling', methods=['GET'])
def files_page():
    """Renders the file management system, listing generated reports and backup status."""
    ensure_reports_dir()
    
    # 1. Fetch students list for report card generation dropdown
    conn = get_db_connection()
    students = conn.execute("SELECT student_id, name FROM students ORDER BY name").fetchall()
    conn.close()
    
    # 2. List all text files in reports/ folder
    files = [f for f in os.listdir(REPORTS_DIR) if f.endswith('.txt')]
    
    # 3. Read backup file if it exists
    backup_content = ""
    backup_path = os.path.join(REPORTS_DIR, "academic_records.txt")
    if os.path.exists(backup_path):
        try:
            with open(backup_path, 'r', encoding='utf-8') as f:
                backup_content = f.read()
        except Exception as e:
            backup_content = f"Error reading backup file: {str(e)}"
            
    # Check if we are viewing a specific report card inside the browser console
    view_filename = request.args.get('view')
    view_content = ""
    if view_filename:
        # Prevent Directory Traversal
        safe_path = os.path.join(REPORTS_DIR, os.path.basename(view_filename))
        if os.path.exists(safe_path):
            try:
                with open(safe_path, 'r', encoding='utf-8') as f:
                    view_content = f.read()
            except Exception as e:
                view_content = f"Error reading file '{view_filename}': {str(e)}"
        else:
            view_content = f"File '{view_filename}' not found."

    return render_template(
        'file_handling.html',
        students=students,
        files=files,
        backup_content=backup_content,
        view_filename=view_filename,
        view_content=view_content
    )

@file_handling_bp.route('/file-handling/backup', methods=['POST'])
def backup_database():
    """Writes all student academic records into a flat text backup file."""
    ensure_reports_dir()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    students = cursor.execute("SELECT student_id, name, email, grade, marks, remarks FROM students ORDER BY student_id").fetchall()
    conn.close()
    
    backup_path = os.path.join(REPORTS_DIR, "academic_records.txt")
    
    try:
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write("========================================================================\n")
            f.write("                 SMART CAMPUS ACADEMIC DATABASE BACKUP                 \n")
            f.write(f"              Generated automatically: 2026-05-26                       \n")
            f.write("========================================================================\n\n")
            f.write(f"{'ID':<15} | {'Name':<20} | {'Marks':<5} | {'Grade':<5} | {'Remarks'}\n")
            f.write("-" * 80 + "\n")
            for s in students:
                f.write(f"{s['student_id']:<15} | {s['name']:<20} | {s['marks']:<5} | {s['grade']:<5} | {s['remarks']}\n")
            f.write("\n========================================================================\n")
            
        flash("System backup 'academic_records.txt' generated successfully!", "success")
    except Exception as e:
        flash(f"File I/O Error writing backup: {str(e)}", "error")
        
    return redirect(url_for('file_handling.files_page'))

@file_handling_bp.route('/file-handling/report-card', methods=['POST'])
def generate_report_card():
    """Creates a custom report card file for a single student and saves it."""
    ensure_reports_dir()
    student_id = request.form.get('student_id', '')
    
    if not student_id:
        flash("Please select a student for report card generation!", "error")
        return redirect(url_for('file_handling.files_page'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 1. Fetch student info
        student = cursor.execute("SELECT * FROM students WHERE student_id = ?", (student_id,)).fetchone()
        if not student:
            flash(f"Error: Student profile '{student_id}' does not exist.", "error")
            return redirect(url_for('file_handling.files_page'))
            
        # 2. Fetch enrolled courses
        courses = cursor.execute('''
            SELECT c.course_code, c.course_name, c.credits
            FROM enrollments e
            JOIN courses c ON e.course_code = c.course_code
            WHERE e.student_id = ?
        ''', (student_id,)).fetchall()
        
        # 3. Fetch billing details
        fees = cursor.execute("SELECT * FROM fees WHERE student_id = ?", (student_id,)).fetchone()
        
        # Format Report Card content
        report_filename = f"report_{student_id}.txt"
        report_path = os.path.join(REPORTS_DIR, report_filename)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("========================================================================\n")
            f.write("                SMART CAMPUS - OFFICIAL REPORT CARD                    \n")
            f.write("========================================================================\n\n")
            f.write("STUDENT PROFILE:\n")
            f.write(f"  Student ID    : {student['student_id']}\n")
            f.write(f"  Full Name     : {student['name']}\n")
            f.write(f"  Email Address : {student['email']}\n")
            f.write(f"  Date of Birth : {student['dob']}\n")
            f.write(f"  Clubs Enrolled: {student['clubs'] or 'None'}\n\n")
            
            f.write("ACADEMIC PERFORMANCE:\n")
            f.write(f"  Overall Score : {student['marks']} / 100\n")
            f.write(f"  Assigned Grade: Grade {student['grade']}\n")
            f.write(f"  Tutor Remarks : {student['remarks']}\n\n")
            
            f.write("COURSE ENROLLMENTS:\n")
            if courses:
                total_credits = 0
                f.write(f"  {'Code':<10} | {'Course Name':<30} | {'Credits'}\n")
                f.write("  " + "-" * 50 + "\n")
                for c in courses:
                    f.write(f"  {c['course_code']:<10} | {c['course_name']:<30} | {c['credits']}\n")
                    total_credits += c['credits']
                f.write(f"  Total Active Load: {len(courses)} courses, {total_credits} credits.\n\n")
            else:
                f.write("  No active course enrollments on record.\n\n")
                
            f.write("FINANCIAL ACCOUNT DETAILS:\n")
            if fees:
                f.write(f"  Tuition Charges: ${fees['tuition_fee']:.2f}\n")
                f.write(f"  Hostel Charges : ${fees['hostel_fee']:.2f}\n")
                f.write(f"  Transport Bills: ${fees['transport_fee']:.2f}\n")
                f.write(f"  ---------------------------------\n")
                f.write(f"  Total Invoiced : ${fees['total_fee']:.2f}\n")
                f.write(f"  Payment Status : {fees['paid_status']}\n")
            else:
                f.write("  No billing records found.\n")
                
            f.write("\n========================================================================\n")
            f.write("                    End of Report Card Verification                     \n")
            f.write("========================================================================\n")
            
        flash(f"Report card 'report_{student_id}.txt' generated successfully!", "success")
        
    except Exception as e:
        flash(f"File error generating report card: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('file_handling.files_page'))

@file_handling_bp.route('/file-handling/download/<filename>', methods=['GET'])
def download_file(filename):
    """Securely downloads files from the reports directory."""
    # Safety Check: Prevent directory traversal
    filename = os.path.basename(filename)
    safe_path = os.path.join(REPORTS_DIR, filename)
    if os.path.exists(safe_path):
        return send_from_directory(REPORTS_DIR, filename, as_attachment=True)
    else:
        abort(404)

@file_handling_bp.route('/file-handling/delete/<filename>', methods=['POST'])
def delete_file(filename):
    """Deletes reports from disk."""
    filename = os.path.basename(filename)
    safe_path = os.path.join(REPORTS_DIR, filename)
    if os.path.exists(safe_path):
        try:
            os.remove(safe_path)
            flash(f"File '{filename}' deleted from storage.", "success")
        except Exception as e:
            flash(f"Error deleting file: {str(e)}", "error")
    else:
        flash("File not found on system.", "error")
        
    return redirect(url_for('file_handling.files_page'))
