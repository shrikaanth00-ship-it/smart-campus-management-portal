from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from modules.database import get_db_connection
from modules.auth.auth import login_required
import datetime

attendance_bp = Blueprint('attendance', __name__, template_folder='../../templates')

@attendance_bp.route('/attendance', methods=['GET'])
@login_required('admin')
def view_attendance():
    """Renders the comprehensive Attendance Management panel (Admin only)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Fetch search & filters
    filter_date = request.args.get('date', '').strip()
    filter_student = request.args.get('student_id', '').strip()
    filter_status = request.args.get('status', '').strip()
    
    # Default filter_date to today if not provided for marking panel
    today_str = datetime.date.today().isoformat()
    if not filter_date:
        marking_date = today_str
    else:
        marking_date = filter_date
        
    # 2. Compile Individual Student Attendance Summaries
    students_query = '''
        SELECT s.student_id, s.name,
               COUNT(a.id) as total_days,
               SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) as present_count,
               SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) as late_count,
               SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) as absent_count
        FROM students s
        LEFT JOIN attendance a ON s.student_id = a.student_id
        GROUP BY s.student_id
        ORDER BY s.student_id
    '''
    student_rows = cursor.execute(students_query).fetchall()
    
    students_summary = []
    defaulters = []
    
    for row in student_rows:
        total = row['total_days']
        present = row['present_count']
        late = row['late_count']
        absent = row['absent_count']
        
        # Calculate percentage: (Present + 0.5 * Late) * 100 / Total
        if total > 0:
            percentage = round(((present + 0.5 * late) * 100.0) / total, 1)
        else:
            percentage = 100.0  # assume clean record initially
            
        student_data = {
            'student_id': row['student_id'],
            'name': row['name'],
            'total_days': total,
            'present_count': present,
            'late_count': late,
            'absent_count': absent,
            'percentage': percentage
        }
        students_summary.append(student_data)
        
        # Attendance under 75% marks as defaulter
        if percentage < 75.0:
            defaulters.append(student_data)
            
    # 3. Fetch status mappings for marking panel on chosen date
    marked_statuses = {}
    marked_rows = cursor.execute("SELECT student_id, status FROM attendance WHERE date = ?", (marking_date,)).fetchall()
    for row in marked_rows:
        marked_statuses[row['student_id']] = row['status']
        
    # 4. Fetch filtered logs
    log_query = '''
        SELECT a.id, a.student_id, s.name, a.date, a.status
        FROM attendance a
        JOIN students s ON a.student_id = s.student_id
        WHERE 1=1
    '''
    params = []
    if filter_date:
        log_query += " AND a.date = ?"
        params.append(filter_date)
    if filter_student:
        log_query += " AND (a.student_id LIKE ? OR s.name LIKE ?)"
        params.extend([f"%{filter_student}%", f"%{filter_student}%"])
    if filter_status:
        log_query += " AND a.status = ?"
        params.append(filter_status)
        
    log_query += " ORDER BY a.date DESC, a.student_id ASC LIMIT 100"
    logs = cursor.execute(log_query, params).fetchall()
    
    # 5. Fetch statistics for charts
    stats_rows = cursor.execute(
        "SELECT status, COUNT(*) as count FROM attendance GROUP BY status"
    ).fetchall()
    
    status_stats = {'Present': 0, 'Late': 0, 'Absent': 0}
    for r in stats_rows:
        if r['status'] in status_stats:
            status_stats[r['status']] = r['count']
            
    # Compile trend by date
    trend_rows = cursor.execute('''
        SELECT date,
               SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present,
               SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) as late,
               SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent
        FROM attendance
        GROUP BY date
        ORDER BY date DESC
        LIMIT 10
    ''').fetchall()
    
    trend_dates = [r['date'] for r in reversed(trend_rows)]
    trend_present = [r['present'] for r in reversed(trend_rows)]
    trend_absent = [r['absent'] for r in reversed(trend_rows)]
    
    # 6. Fetch list of basic student ID & Name for selectors
    all_students_list = cursor.execute("SELECT student_id, name FROM students ORDER BY student_id").fetchall()
    
    conn.close()
    
    return render_template(
        'attendance.html',
        students=students_summary,
        defaulters=defaulters,
        logs=logs,
        marked_statuses=marked_statuses,
        marking_date=marking_date,
        today=today_str,
        filters={'date': filter_date, 'student': filter_student, 'status': filter_status},
        all_students=all_students_list,
        stats_status=status_stats,
        trend_dates=trend_dates,
        trend_present=trend_present,
        trend_absent=trend_absent
    )

@attendance_bp.route('/attendance/mark', methods=['POST'])
@login_required('admin')
def mark_attendance():
    """Processes attendance markings (Present/Absent/Late) for a class on a specific date."""
    date_str = request.form.get('date', '').strip()
    if not date_str:
        flash("Please provide a valid date for attendance markings.", "error")
        return redirect(url_for('attendance.view_attendance'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch all registered student IDs to process inputs
    student_ids = [row[0] for row in cursor.execute("SELECT student_id FROM students").fetchall()]
    
    marked_count = 0
    try:
        for sid in student_ids:
            # Look for status parameter named status_[student_id]
            status = request.form.get(f'status_{sid}', '').strip()
            if status in ['Present', 'Absent', 'Late']:
                # Save status in database (overwrite if existing conflict)
                cursor.execute('''
                    INSERT OR REPLACE INTO attendance (student_id, date, status)
                    VALUES (?, ?, ?)
                ''', (sid, date_str, status))
                marked_count += 1
                
        conn.commit()
        flash(f"Successfully saved attendance logs for {marked_count} students on {date_str}.", "success")
    except Exception as e:
        flash(f"Database error while saving attendance: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('attendance.view_attendance', date=date_str))
