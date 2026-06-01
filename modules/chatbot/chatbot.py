from flask import Blueprint, request, jsonify, session
import re
from modules.database import get_db_connection

chatbot_bp = Blueprint('chatbot', __name__)

@chatbot_bp.route('/chatbot/query', methods=['POST'])
def query_bot():
    """Endpoint for floating AI Assistant queries. Performs keyword analysis and SQLite queries."""
    data = request.get_json() or {}
    message = data.get('message', '').strip().lower()
    
    if not message:
        return jsonify({"response": "I didn't catch that. Could you please type something?"})
        
    student_id = session.get('student_id')
    role = session.get('role')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # ==============================================
    # ROLE-BASED STUDENT ACTION INTERCEPTS
    # ==============================================
    if role == 'student' and student_id:
        # 1. My Grades / GPA query
        if 'my grades' in message or 'my marks' in message or 'my gpa' in message:
            row = cursor.execute("SELECT name, marks, grade, remarks FROM students WHERE student_id = ?", (student_id,)).fetchone()
            if row:
                acad = cursor.execute("SELECT gpa FROM academic_records WHERE student_id = ?", (student_id,)).fetchone()
                gpa = acad['gpa'] if acad else round(row['marks']/20.0, 2)
                conn.close()
                return jsonify({
                    "response": f"🎓 **Your Academic Grades:**\n\n"
                                f"- **Average Marks obtained:** `{row['marks']}%`\n"
                                f"- **Evaluated Letter Grade:** **Grade {row['grade']}**\n"
                                f"- **Calculated GPA:** `{gpa}` / 5.0\n"
                                f"- **Academic Feedback:** *\"{row['remarks']}\"*"
                })
                
        # 2. My Attendance query
        if 'my attendance' in message:
            all_att = cursor.execute("SELECT status FROM attendance WHERE student_id = ?", (student_id,)).fetchall()
            total = len(all_att)
            present = sum(1 for r in all_att if r['status'] == 'Present')
            late = sum(1 for r in all_att if r['status'] == 'Late')
            absent = sum(1 for r in all_att if r['status'] == 'Absent')
            pct = round(((present + 0.5 * late) * 100.0) / total, 1) if total > 0 else 100.0
            conn.close()
            status_icon = "✅" if pct >= 75.0 else "⚠️"
            status_text = "Satisfactory" if pct >= 75.0 else "Low Attendance Alert"
            return jsonify({
                "response": f"📅 **Your Cumulative Attendance:**\n\n"
                            f"- **Total Marked Days:** `{total} Days`\n"
                            f"- **Present:** `{present} Days`  |  **Late:** `{late} Days`  |  **Absent:** `{absent} Days`\n"
                            f"- **Attendance Percentage:** **{pct}%**\n"
                            f"- **Status:** {status_icon} **{status_text}**"
            })
            
        # 3. Class average comparative analytics query
        if 'compare with class average' in message or 'class average' in message:
            student_marks = cursor.execute("SELECT marks FROM students WHERE student_id = ?", (student_id,)).fetchone()
            avg_marks = cursor.execute("SELECT AVG(marks) FROM students").fetchone()[0] or 0.0
            conn.close()
            if student_marks:
                my_m = student_marks['marks']
                avg_m = round(avg_marks, 1)
                diff = round(abs(my_m - avg_m), 1)
                status_word = "above" if my_m >= avg_m else "below"
                return jsonify({
                    "response": f"📊 **Class Average Comparison:**\n\n"
                                f"- **Your Score:** `{my_m}%`\n"
                                f"- **Class Average Score:** `{avg_m}%`\n"
                                f"- **Status:** You are scoring **{diff}%** **{status_word}** the class average."
                })
                
        # 4. My Fee Dues query
        if 'my fee status' in message or 'my fees' in message or 'my balance' in message:
            fee = cursor.execute("SELECT * FROM fees WHERE student_id = ?", (student_id,)).fetchone()
            conn.close()
            if fee:
                outstanding = round(fee['total_fee'] - fee['amount_paid'], 2)
                return jsonify({
                    "response": f"💵 **Your Tuition Dues & Fees Status:**\n\n"
                                f"- **Total Dues Billed:** `${fee['total_fee']:.2f}`\n"
                                f"- **Amount Paid:** `${fee['amount_paid']:.2f}`\n"
                                f"- **Pending Outstanding:** `${outstanding:.2f}`\n"
                                f"- **Payment Status:** **{fee['paid_status']}**\n"
                                f"- **Due Date:** `{fee['due_date']}`"
                })
                
        # 5. My Courses list query
        if 'my courses' in message or 'my enrollments' in message:
            courses = cursor.execute('''
                SELECT c.course_code, c.course_name, c.credits
                FROM enrollments e
                JOIN courses c ON e.course_code = c.course_code
                WHERE e.student_id = ?
            ''', (student_id,)).fetchall()
            conn.close()
            if courses:
                list_str = "\n".join([f"- `{c['course_code']}`: **{c['course_name']}** ({c['credits']} credits)" for c in courses])
                return jsonify({
                    "response": f"📚 **Your Enrolled Academic Courses:**\n\n{list_str}"
                })
            else:
                return jsonify({"response": "You are not currently enrolled in any academic courses."})
                
        # 6. Generate report card link
        if 'generate my report card' in message or 'my report card' in message:
            conn.close()
            return jsonify({
                "response": f"📄 Your official printable **Academic Report Card PDF** is ready for download:\n\n"
                            f"[Download Report Card PDF](/reports/pdf/report-card/{student_id})"
            })

    # ==============================================
    # ADMINISTRATIVE ACTION INTERCEPTS
    # ==============================================
    # 1. Action: Show Top Performer
    if 'top performer' in message or 'highest marks' in message or 'best student' in message:
        row = cursor.execute(
            "SELECT name, student_id, marks, grade FROM students ORDER BY marks DESC LIMIT 1"
        ).fetchone()
        conn.close()
        if row:
            return jsonify({
                "response": f"🏆 The **top performer** on campus is **{row['name']}** (ID: `{row['student_id']}`).\n\n"
                            f"They scored **{row['marks']}%** and evaluated to a letter grade of **{row['grade']}**. Excellent performance!"
            })
        else:
            return jsonify({"response": "No student records found in database to evaluate."})
            
    # 2. Action: Show Attendance Defaulters
    if 'defaulter' in message or 'low attendance' in message or 'attendance warning' in message:
        query = '''
            SELECT s.student_id, s.name,
                   COUNT(a.id) as total,
                   SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) as present,
                   SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) as late
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id
        '''
        rows = cursor.execute(query).fetchall()
        conn.close()
        
        defaulters = []
        for r in rows:
            tot = r['total']
            pres = r['present']
            lat = r['late']
            if tot > 0:
                pct = round(((pres + 0.5 * lat) * 100.0) / tot, 1)
            else:
                pct = 100.0
                
            if pct < 75.0:
                defaulters.append(f"- **{r['name']}** (`{r['student_id']}`): **{pct}%** attendance")
                
        if defaulters:
            list_str = "\n".join(defaulters)
            return jsonify({
                "response": f"⚠️ **Attendance Defaulters List (< 75%):**\n\n{list_str}\n\n"
                            f"These students require immediate counseling and warnings."
            })
        else:
            return jsonify({"response": "✅ Clean Record! No student currently falls below 75% attendance."})
            
    # 3. Action: Fee collections queries / statistics
    if 'fee collection statistics' in message or 'collection statistics' in message or 'total fee' in message or 'fees collected' in message or 'billing summary' in message:
        collected = cursor.execute("SELECT SUM(amount_paid) FROM fees").fetchone()[0] or 0.0
        pending = cursor.execute("SELECT SUM(total_fee - amount_paid) FROM fees").fetchone()[0] or 0.0
        conn.close()
        return jsonify({
            "response": f"💵 **Campus Fees Collection Summary:**\n\n"
                        f"- **Total Fees Collected:** `${collected:,.2f}`\n"
                        f"- **Total Outstanding/Pending Dues:** `${pending:,.2f}`"
        })
        
    # 4. Action: Show Pending Payments Dues List
    if 'pending payments' in message or 'outstanding payments' in message:
        rows = cursor.execute('''
            SELECT f.student_id, s.name, (f.total_fee - f.amount_paid) as balance, f.paid_status
            FROM fees f
            JOIN students s ON f.student_id = s.student_id
            WHERE f.paid_status != 'Fully Paid' AND f.paid_status != 'Paid'
            ORDER BY balance DESC
        ''').fetchall()
        conn.close()
        if rows:
            list_str = "\n".join([f"- **{r['name']}** (`{r['student_id']}`): Outstanding balance of `${r['balance']:.2f}` ({r['paid_status']})" for r in rows])
            return jsonify({
                "response": f"💵 **Outstanding Tuition Dues Ledger:**\n\n{list_str}"
            })
        else:
            return jsonify({"response": "✅ Clean Ledger! All students have fully paid their tuition fee invoices."})

    # 5. Action: Search student records helper
    # 5. Action: Specific Student Search (looks for alphanumeric ID like 1RV22CS001, USN101, etc.)
    match = re.search(r'(?:search|student|find|lookup|usn)\s+(?:student\s+)?([a-z0-9]+)', message)
    if not match:
        match = re.search(r'\b(1rv\d{2}[a-z]{2}\d{3}|usn\d{2,3})\b', message)
        
    if match:
        sid = match.group(1).upper()
        row = cursor.execute("SELECT * FROM students WHERE student_id = ?", (sid,)).fetchone()
        
        if row:
            c_count = cursor.execute("SELECT COUNT(*) FROM enrollments WHERE student_id = ?", (sid,)).fetchone()[0] or 0
            fee_row = cursor.execute("SELECT total_fee, amount_paid, paid_status FROM fees WHERE student_id = ?", (sid,)).fetchone()
            fee_status = f"${fee_row['amount_paid']:.2f} paid / ${fee_row['total_fee']:.2f} total ({fee_row['paid_status']})" if fee_row else "No record"
            acad = cursor.execute("SELECT gpa FROM academic_records WHERE student_id = ?", (sid,)).fetchone()
            gpa = acad['gpa'] if acad else round(row['marks']/20.0, 2)
            
            conn.close()
            return jsonify({
                "response": f"🔍 **Record found for Student '{row['name']}'** (ID: `{row['student_id']}`):\n\n"
                            f"- **Email:** {row['email']}\n"
                            f"- **GPA:** `{gpa}` (Marks: {row['marks']}%)\n"
                            f"- **Evaluated Grade:** **{row['grade']}** ({row['remarks']})\n"
                            f"- **Clubs:** {row['clubs'] or 'None'}\n"
                            f"- **Enrolled Courses:** `{c_count}` courses\n"
                            f"- **Fees Balance:** `{fee_status}`"
            })

    # 6. Action: Search student records helper
    if 'search student records' in message or 'search student' in message:
        conn.close()
        return jsonify({
            "response": "🔍 **Student Records Lookup:**\n\n"
                        "Please type `search student <student_id>` (e.g. `search student 1RV22CS001`) to look up a student's database profile."
        })

    # 7. Action: Generate analytics report helper
    if 'generate analytics report' in message or 'analytics report' in message:
        conn.close()
        return jsonify({
            "response": "📊 **Campus Analytics Directory:**\n\n"
                        "- View the interactive [Pandas Analytics Dashboard](/analytics) in your browser.\n"
                        "- Download the printable [Class Performance Summary PDF](/reports/pdf/performance-summary) document."
        })
            
    # 8. Action: Navigation Directory Helper
    if 'navigate' in message or 'open' in message or 'go to' in message or 'menu' in message or 'where is' in message:
        conn.close()
        return jsonify({
            "response": "🧭 **Smart Campus Navigation Directory:**\n\n"
                        "- [Home Portal Page](/) - Student Lookups\n"
                        "- [Management Dashboard](/dashboard) - Analytical Visualizations\n"
                        "- [Student Registration](/registration) - Register new entries\n"
                        "- [Course Enrollment](/enrollment) - Manage course lists\n"
                        "- [Record CRUD Management](/records) - Edit profiles & Set operations\n"
                        "- [ID Sort & Search Visualizer](/sorting-searching) - Sorting execution trace\n"
                        "- [Fee Tuition Calculator](/fees) - Calculation sheets\n"
                        "- [Academic File System](/file-handling) - Report cards & flat backups\n"
                        "- [System Dir Scanner](/directory-scan) - File scanner\n"
                        "- [Performance Analytics](/analytics) - Pandas spreadsheet reports\n"
                        "- [Attendance System](/attendance) - Daily logs, marking & defaulters"
        })
        
    conn.close()
    
    # 9. Fallback response
    return jsonify({
        "response": "🤖 **Smart Campus Assistant:** I can help you query database records directly! Please select one of the suggested actions below or type your query in the input box."
    })
