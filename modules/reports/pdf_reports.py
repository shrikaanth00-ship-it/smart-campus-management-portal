from flask import Blueprint, send_file, flash, redirect, url_for, session
import io
import json
from datetime import datetime
from modules.database import get_db_connection
from modules.auth.auth import login_required

# ReportLab core imports
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

reports_bp = Blueprint('reports', __name__)

def create_pdf_layout(buffer, title, content_elements):
    """Utility helper to compile a consistent, premium branded PDF layout."""
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Brand Typography Styles
    title_style = ParagraphStyle(
        'BrandTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#1e1b4b'), # Deep Indigo
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'BrandSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b'), # Slate Grey
        spaceAfter=20
    )
    
    # Header Branding Elements
    header_story = []
    header_story.append(Paragraph("SMART CAMPUS INFORMATION SYSTEM", title_style))
    header_story.append(Paragraph(f"Official Document  |  Issued: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", subtitle_style))
    header_story.append(Spacer(1, 10))
    
    # Combined Story
    story = header_story + content_elements
    
    # Footer Decoration Function
    def add_footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#cbd5e1'))
        canvas.setLineWidth(1)
        canvas.line(54, 54, 558, 54) # footer rule line
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#94a3b8'))
        canvas.drawString(54, 38, "Smart Campus Portal © 2026. Confidential Academic Record.")
        canvas.drawRightString(558, 38, f"Page {doc.page}")
        canvas.restoreState()
        
    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)

@reports_bp.route('/reports/pdf/report-card/<student_id>', methods=['GET'])
@login_required()
def download_report_card(student_id):
    """Generates a professional academic report card PDF for a single student."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch Student
    student = cursor.execute("SELECT * FROM students WHERE student_id = ?", (student_id,)).fetchone()
    if not student:
        conn.close()
        flash("Student ID not found.", "error")
        return redirect(url_for('landing'))
        
    # Fetch Academic GPA
    academic = cursor.execute("SELECT gpa FROM academic_records WHERE student_id = ?", (student_id,)).fetchone()
    gpa = academic['gpa'] if academic else round(student['marks'] / 20.0, 2)
    
    # Fetch Courses enrolled
    courses = cursor.execute('''
        SELECT c.course_code, c.course_name, c.credits
        FROM enrollments e
        JOIN courses c ON e.course_code = c.course_code
        WHERE e.student_id = ?
    ''', (student_id,)).fetchall()
    
    conn.close()
    
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    
    # Styles
    section_title = ParagraphStyle(
        'SectionTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#1e1b4b'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'TableBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#1e293b')
    )
    
    bold_body_style = ParagraphStyle(
        'TableBodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    story = []
    
    # Title Section
    story.append(Paragraph(f"Academic Report Card: {student['name']}", section_title))
    story.append(Spacer(1, 10))
    
    # Student Info Table
    info_data = [
        [Paragraph("Student USN/ID:", bold_body_style), Paragraph(student['student_id'], body_style),
         Paragraph("DOB:", bold_body_style), Paragraph(student['dob'], body_style)],
        [Paragraph("Email Address:", bold_body_style), Paragraph(student['email'], body_style),
         Paragraph("Registered Clubs:", bold_body_style), Paragraph(student['clubs'] or "None", body_style)]
    ]
    t_info = Table(info_data, colWidths=[110, 140, 60, 194])
    t_info.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
    ]))
    story.append(t_info)
    story.append(Spacer(1, 15))
    
    # Assessment Table
    story.append(Paragraph("Evaluated Academic Performance", section_title))
    performance_data = [
        [Paragraph("Assessment Parameter", bold_body_style), Paragraph("Evaluation Value", bold_body_style)],
        [Paragraph("Total Subject Marks obtained:", body_style), Paragraph(f"{student['marks']} / 100", body_style)],
        [Paragraph("Calculated Letter Grade:", body_style), Paragraph(student['grade'], bold_body_style)],
        [Paragraph("Calculated Grade Point Average (GPA):", body_style), Paragraph(str(gpa), bold_body_style)],
        [Paragraph("Evaluator Feedback Remarks:", body_style), Paragraph(student['remarks'], body_style)]
    ]
    t_perf = Table(performance_data, colWidths=[230, 274])
    t_perf.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
    ]))
    story.append(t_perf)
    story.append(Spacer(1, 15))
    
    # Course Enrollment List
    story.append(Paragraph("Registered Academic Courses", section_title))
    course_rows = [[Paragraph("Course Code", bold_body_style), Paragraph("Course Title", bold_body_style), Paragraph("Credits", bold_body_style)]]
    for c in courses:
        course_rows.append([
            Paragraph(c['course_code'], body_style),
            Paragraph(c['course_name'], body_style),
            Paragraph(str(c['credits']), body_style)
        ])
    if len(course_rows) == 1:
        course_rows.append([Paragraph("No enrolled courses.", body_style), "", ""])
        
    t_course = Table(course_rows, colWidths=[100, 320, 84])
    t_course.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e1b4b')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    # For headers to be white, TableStyle TEXTCOLOR doesn't override ParagraphStyle. So let's make a header style:
    header_style = ParagraphStyle('HeadStyle', parent=bold_body_style, textColor=colors.white)
    # Re-apply paragraphs to headers
    course_rows[0] = [
        Paragraph("Course Code", header_style),
        Paragraph("Course Title", header_style),
        Paragraph("Credits", header_style)
    ]
    story.append(t_course)
    story.append(Spacer(1, 30))
    
    # Signature block
    sig_data = [
        [Paragraph("Verified By: Academic Registrar", body_style), Paragraph("Approved By: Dean of Studies", body_style)],
        [Spacer(1, 20), Spacer(1, 20)],
        [Paragraph("_____________________________", body_style), Paragraph("_____________________________", body_style)],
        [Paragraph("Registrar Office Stamp", body_style), Paragraph("Authorized Signature", body_style)]
    ]
    t_sig = Table(sig_data, colWidths=[250, 254])
    t_sig.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_sig)
    
    create_pdf_layout(buffer, f"Academic Report - {student['name']}", story)
    
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"ReportCard_{student_id}.pdf",
        mimetype='application/pdf'
    )

@reports_bp.route('/reports/pdf/attendance/<student_id>', methods=['GET'])
@login_required()
def download_attendance_pdf(student_id):
    """Generates a professional student attendance audit report PDF."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    student = cursor.execute("SELECT name FROM students WHERE student_id = ?", (student_id,)).fetchone()
    if not student:
        conn.close()
        flash("Student ID not found.", "error")
        return redirect(url_for('landing'))
        
    logs = cursor.execute('''
        SELECT date, status FROM attendance
        WHERE student_id = ?
        ORDER BY date DESC
    ''', (student_id,)).fetchall()
    
    conn.close()
    
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    
    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#1e1b4b'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'TBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    bold_style = ParagraphStyle('TBodyB', parent=body_style, fontName='Helvetica-Bold')
    header_style = ParagraphStyle('HStyle', parent=bold_style, textColor=colors.white)
    
    story = []
    
    story.append(Paragraph(f"Attendance Audit Report: {student['name']}", section_title))
    story.append(Spacer(1, 10))
    
    # Metrics
    total = len(logs)
    present = sum(1 for l in logs if l['status'] == 'Present')
    late = sum(1 for l in logs if l['status'] == 'Late')
    absent = sum(1 for l in logs if l['status'] == 'Absent')
    
    percentage = round(((present + 0.5 * late) * 100.0) / total, 1) if total > 0 else 100.0
    
    metrics_data = [
        [Paragraph("Total Marked Days:", bold_style), Paragraph(str(total), body_style),
         Paragraph("Present Count:", bold_style), Paragraph(str(present), body_style)],
        [Paragraph("Late Days (0.5 weight):", bold_style), Paragraph(str(late), body_style),
         Paragraph("Absent Days:", bold_style), Paragraph(str(absent), body_style)],
        [Paragraph("Final Attendance Percentage:", bold_style), 
         Paragraph(f"{percentage}%", ParagraphStyle('RedText', parent=bold_style, textColor=colors.HexColor('#ef4444') if percentage < 75 else colors.HexColor('#10b981'))),
         "", ""]
    ]
    t_met = Table(metrics_data, colWidths=[120, 130, 120, 134])
    t_met.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('SPAN', (1,2), (3,2)),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
    ]))
    story.append(t_met)
    story.append(Spacer(1, 15))
    
    # Detailed logs table
    story.append(Paragraph("Chronological Attendance History", section_title))
    log_rows = [[Paragraph("Academic Date", header_style), Paragraph("Marked Status", header_style)]]
    for l in logs:
        status_color = colors.HexColor('#10b981') if l['status'] == 'Present' else (colors.HexColor('#f59e0b') if l['status'] == 'Late' else colors.HexColor('#ef4444'))
        log_rows.append([
            Paragraph(l['date'], body_style),
            Paragraph(l['status'], ParagraphStyle('StatStyle', parent=bold_style, textColor=status_color))
        ])
    if len(log_rows) == 1:
        log_rows.append([Paragraph("No marked attendance history found.", body_style), ""])
        
    t_logs = Table(log_rows, colWidths=[250, 254])
    t_logs.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e1b4b')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(t_logs)
    
    create_pdf_layout(buffer, f"Attendance Audit - {student_id}", story)
    
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"AttendanceReport_{student_id}.pdf",
        mimetype='application/pdf'
    )

@reports_bp.route('/reports/pdf/fee-receipt/<identifier>', methods=['GET'])
@login_required()
def download_fee_receipt(identifier):
    """Generates an official detailed fee payment receipt PDF for a student or a transaction."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    is_txn = identifier.startswith('TXN')
    amount_paid_txn = None
    txn_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    payment_method = "N/A"
    txn_id = f"REC-{identifier}-2026"
    
    if is_txn:
        tx = cursor.execute("SELECT * FROM payments WHERE transaction_id = ?", (identifier,)).fetchone()
        if not tx:
            tx = cursor.execute("SELECT * FROM fee_transactions WHERE transaction_id = ?", (identifier,)).fetchone()
            
        if tx:
            student_id = tx['student_id']
            amount_paid_txn = tx['amount']
            txn_date = tx['timestamp']
            payment_method = tx['payment_method']
            txn_id = tx['transaction_id']
        else:
            conn.close()
            flash("Transaction not found.", "error")
            return redirect(url_for('landing'))
    else:
        student_id = identifier
        
    student = cursor.execute("SELECT name FROM students WHERE student_id = ?", (student_id,)).fetchone()
    if not student:
        conn.close()
        flash("Student ID not found.", "error")
        return redirect(url_for('landing'))
        
    fee = cursor.execute("SELECT * FROM fees WHERE student_id = ?", (student_id,)).fetchone()
    conn.close()
    
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    
    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#1e1b4b'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'TBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    bold_style = ParagraphStyle('TBodyB', parent=body_style, fontName='Helvetica-Bold')
    header_style = ParagraphStyle('HStyle', parent=bold_style, textColor=colors.white)
    
    story = []
    
    story.append(Paragraph(f"Official Tuition Fee Receipt", section_title))
    story.append(Spacer(1, 10))
    
    # Billing Info Table
    status_label = fee['paid_status'] if fee else 'Unpaid'
    status_color = colors.HexColor('#10b981') if status_label in ['Paid', 'Fully Paid'] else (colors.HexColor('#f59e0b') if status_label == 'Partially Paid' else colors.HexColor('#ef4444'))
    
    billing_data = [
        [Paragraph("Receipt Issued To:", bold_style), Paragraph(student['name'], body_style),
         Paragraph("Receipt ID / Txn:", bold_style), Paragraph(txn_id, body_style)],
        [Paragraph("Student USN/ID:", bold_style), Paragraph(student_id, body_style),
         Paragraph("Payment Status:", bold_style), 
         Paragraph(status_label, ParagraphStyle('StatusStyle', parent=bold_style, textColor=status_color))]
    ]
    t_bill = Table(billing_data, colWidths=[120, 130, 120, 134])
    t_bill.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
    ]))
    story.append(t_bill)
    story.append(Spacer(1, 20))
    
    # Billing Breakdown Items Table
    tuition = fee['tuition_fee'] if fee else 0.0
    hostel = fee['hostel_fee'] if fee else 0.0
    transport = fee['transport_fee'] if fee else 0.0
    total = fee['total_fee'] if fee else 0.0
    amount_paid = fee['amount_paid'] if fee else 0.0
    balance = max(0.0, round(total - amount_paid, 2))
    
    items_rows = [
        [Paragraph("Item Assessment Description", header_style), Paragraph("Billed Amount", header_style)],
        [Paragraph("Tuition and Registration Assessment Fee", body_style), Paragraph(f"${tuition:.2f}", body_style)],
        [Paragraph("Hostel and Residential Facility Billing", body_style), Paragraph(f"${hostel:.2f}", body_style)],
        [Paragraph("Campus Commuting and Transport Services", body_style), Paragraph(f"${transport:.2f}", body_style)],
        [Paragraph("Total Invoice Dues Statement", bold_style), Paragraph(f"${total:.2f}", bold_style)]
    ]
    
    if is_txn:
        # Append specific transaction amount and details to items
        items_rows.append([Paragraph(f"Transaction Payment (Method: {payment_method} | Date: {txn_date})", bold_style), Paragraph(f"-${amount_paid_txn:.2f}", bold_style)])
        items_rows.append([Paragraph("Current Remaining Balance", bold_style), Paragraph(f"${balance:.2f}", bold_style)])
    else:
        items_rows.append([Paragraph("Total Cumulative Amount Paid", bold_style), Paragraph(f"-${amount_paid:.2f}", bold_style)])
        items_rows.append([Paragraph("Outstanding Invoice Balance", bold_style), Paragraph(f"${balance:.2f}", bold_style)])
        
    t_items = Table(items_rows, colWidths=[350, 154])
    t_items.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e1b4b')),
        ('BACKGROUND', (0,4), (-1,4), colors.HexColor('#e2e8f0')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
    ]))
    story.append(t_items)
    story.append(Spacer(1, 40))
    
    # Declaration Stamp
    dec_data = [
        [Paragraph("Thank you for choosing Smart Campus. Payments are processed securely via the College Finance Division. For queries contact support@campus.edu.", ParagraphStyle('Dec', parent=body_style, fontSize=8, textColor=colors.HexColor('#94a3b8'))), 
         Paragraph("Finance Auditor Stamp:\n\n\n[APPROVED & CLEARED]", ParagraphStyle('Stamp', parent=bold_style, alignment=1, textColor=status_color))]
    ]
    t_dec = Table(dec_data, colWidths=[320, 184])
    t_dec.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (1,0), (1,0), 1, colors.HexColor('#cbd5e1')),
    ]))
    story.append(t_dec)
    
    create_pdf_layout(buffer, f"Fee Assessment - {student_id}", story)
    
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"FeeReceipt_{identifier}.pdf",
        mimetype='application/pdf'
    )

@reports_bp.route('/reports/pdf/payment-summary', methods=['GET'])
@login_required('admin')
def download_payment_summary():
    """Generates an official detailed financial performance summary PDF for administrators."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    billing = cursor.execute('''
        SELECT f.student_id, s.name, f.total_fee, f.amount_paid, f.paid_status
        FROM fees f
        JOIN students s ON f.student_id = s.student_id
        ORDER BY f.student_id
    ''').fetchall()
    
    transactions = cursor.execute('''
        SELECT p.transaction_id, p.student_id, s.name as student_name, p.amount, p.payment_method, p.timestamp, p.status
        FROM payments p
        JOIN students s ON p.student_id = s.student_id
        ORDER BY p.timestamp DESC
        LIMIT 15
    ''').fetchall()
    
    total_collected = cursor.execute("SELECT SUM(amount_paid) FROM fees").fetchone()[0] or 0.0
    total_outstanding = cursor.execute("SELECT SUM(total_fee - amount_paid) FROM fees").fetchone()[0] or 0.0
    
    conn.close()
    
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    
    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#1e1b4b'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'TBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    bold_style = ParagraphStyle('TBodyB', parent=body_style, fontName='Helvetica-Bold')
    header_style = ParagraphStyle('HStyle', parent=bold_style, textColor=colors.white)
    
    story = []
    
    story.append(Paragraph("Smart Campus Financial Performance Summary", section_title))
    story.append(Spacer(1, 10))
    
    # Financial indicators Table
    finance_indicators = [
        [Paragraph("Total Collected Fees:", bold_style), Paragraph(f"${total_collected:.2f}", body_style),
         Paragraph("Total Outstanding Fees:", bold_style), Paragraph(f"${total_outstanding:.2f}", body_style)]
    ]
    t_fin = Table(finance_indicators, colWidths=[140, 110, 140, 114])
    t_fin.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
    ]))
    story.append(t_fin)
    story.append(Spacer(1, 20))
    
    # Outstanding accounts list
    story.append(Paragraph("Outstanding Student Accounts Balance", section_title))
    bill_rows = [[
        Paragraph("USN / ID", header_style),
        Paragraph("Student Name", header_style),
        Paragraph("Total Billed", header_style),
        Paragraph("Total Paid", header_style),
        Paragraph("Outstanding", header_style),
        Paragraph("Status", header_style)
    ]]
    for b in billing:
        bal = max(0.0, round(b['total_fee'] - b['amount_paid'], 2))
        bill_rows.append([
            Paragraph(b['student_id'], body_style),
            Paragraph(b['name'], body_style),
            Paragraph(f"${b['total_fee']:.2f}", body_style),
            Paragraph(f"${b['amount_paid']:.2f}", body_style),
            Paragraph(f"${bal:.2f}", bold_style),
            Paragraph(b['paid_status'], bold_style)
        ])
    t_bill = Table(bill_rows, colWidths=[80, 130, 75, 75, 75, 69])
    t_bill.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e1b4b')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(t_bill)
    story.append(Spacer(1, 20))
    
    # Recent Payments List
    story.append(Paragraph("Recent Payments Log History", section_title))
    txn_rows = [[
        Paragraph("Txn ID", header_style),
        Paragraph("Student", header_style),
        Paragraph("Amount Paid", header_style),
        Paragraph("Method", header_style),
        Paragraph("Timestamp", header_style)
    ]]
    for t in transactions:
        txn_rows.append([
            Paragraph(t['transaction_id'], body_style),
            Paragraph(t['student_name'], body_style),
            Paragraph(f"${t['amount']:.2f}", bold_style),
            Paragraph(t['payment_method'], body_style),
            Paragraph(t['timestamp'], body_style)
        ])
    if len(txn_rows) == 1:
        txn_rows.append([Paragraph("No recent payments logged.", body_style), "", "", "", ""])
    t_txn = Table(txn_rows, colWidths=[90, 130, 80, 80, 124])
    t_txn.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e1b4b')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(t_txn)
    
    create_pdf_layout(buffer, "Financial Audit Summary Report", story)
    
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="CampusFinancialSummary.pdf",
        mimetype='application/pdf'
    )

@reports_bp.route('/reports/pdf/performance-summary', methods=['GET'])
@login_required('admin')
def download_performance_summary():
    """Generates an official detailed academic performance summary PDF for all students."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    students = cursor.execute("SELECT * FROM students ORDER BY student_id").fetchall()
    
    # General metrics
    total_students = len(students)
    avg_marks = cursor.execute("SELECT AVG(marks) FROM students").fetchone()[0] or 0.0
    top_performer = cursor.execute("SELECT name, marks FROM students ORDER BY marks DESC LIMIT 1").fetchone()
    
    conn.close()
    
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    
    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#1e1b4b'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'TBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    bold_style = ParagraphStyle('TBodyB', parent=body_style, fontName='Helvetica-Bold')
    header_style = ParagraphStyle('HStyle', parent=bold_style, textColor=colors.white)
    
    story = []
    
    story.append(Paragraph("Academic Performance Analytics Summary", section_title))
    story.append(Spacer(1, 10))
    
    # Metrics Grid
    top_perf_name = top_performer['name'] if top_performer else "N/A"
    top_perf_marks = top_performer['marks'] if top_performer else 0
    
    metrics_data = [
        [Paragraph("Total Registered Students:", bold_style), Paragraph(str(total_students), body_style),
         Paragraph("Class Average Marks:", bold_style), Paragraph(f"{avg_marks:.1f}%", body_style)],
        [Paragraph("Top Campus Performer:", bold_style), Paragraph(f"{top_perf_name} ({top_perf_marks} marks)", body_style),
         "", ""]
    ]
    t_met = Table(metrics_data, colWidths=[140, 140, 120, 104])
    t_met.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('SPAN', (1,1), (3,1)),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
    ]))
    story.append(t_met)
    story.append(Spacer(1, 15))
    
    # Student Registry performance summary table
    story.append(Paragraph("Student Performance Directory", section_title))
    list_rows = [[
        Paragraph("USN / ID", header_style),
        Paragraph("Student Name", header_style),
        Paragraph("Marks", header_style),
        Paragraph("Grade", header_style),
        Paragraph("Remarks Summary", header_style)
    ]]
    for s in students:
        list_rows.append([
            Paragraph(s['student_id'], body_style),
            Paragraph(s['name'], body_style),
            Paragraph(str(s['marks']), body_style),
            Paragraph(s['grade'], bold_style),
            Paragraph(s['remarks'], body_style)
        ])
        
    t_list = Table(list_rows, colWidths=[80, 110, 50, 50, 214])
    t_list.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e1b4b')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(t_list)
    
    create_pdf_layout(buffer, "Academic Performance Directory Summary", story)
    
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="CampusPerformanceSummary.pdf",
        mimetype='application/pdf'
    )
