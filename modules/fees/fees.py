from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
import random
import string
from datetime import datetime
from modules.database import get_db_connection
from modules.auth.auth import login_required

fees_bp = Blueprint('fees', __name__, template_folder='../../templates')

@fees_bp.route('/fees', methods=['GET'])
@login_required('admin')
def calculate_fees():
    """Renders the college billing system, reports, and payments directory for Admins."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch registered students for selection drop-down
    students = cursor.execute("SELECT student_id, name FROM students ORDER BY name").fetchall()
    
    # Fetch full billing details (ledger)
    billing_records = cursor.execute('''
        SELECT f.student_id, s.name, f.tuition_fee, f.hostel_fee, f.transport_fee, f.total_fee, f.amount_paid, f.paid_status
        FROM fees f
        JOIN students s ON f.student_id = s.student_id
        ORDER BY f.student_id
    ''').fetchall()
    
    # Fetch all payments/transactions list
    payments_list = cursor.execute('''
        SELECT p.transaction_id, p.student_id, s.name as student_name, p.amount, p.payment_method, p.timestamp, p.status
        FROM payments p
        JOIN students s ON p.student_id = s.student_id
        ORDER BY p.timestamp DESC
    ''').fetchall()
    
    # Calculate Admin fee statistics
    total_collected = cursor.execute("SELECT SUM(amount_paid) FROM fees").fetchone()[0] or 0.0
    total_outstanding = cursor.execute("SELECT SUM(total_fee - amount_paid) FROM fees").fetchone()[0] or 0.0
    
    paid_count = cursor.execute("SELECT COUNT(*) FROM fees WHERE paid_status = 'Fully Paid' OR paid_status = 'Paid'").fetchone()[0] or 0
    partially_paid_count = cursor.execute("SELECT COUNT(*) FROM fees WHERE paid_status = 'Partially Paid'").fetchone()[0] or 0
    unpaid_count = cursor.execute("SELECT COUNT(*) FROM fees WHERE paid_status = 'Unpaid'").fetchone()[0] or 0
    
    conn.close()
    
    admin_stats = {
        'total_collected': round(total_collected, 2),
        'total_outstanding': round(total_outstanding, 2),
        'paid_count': paid_count,
        'partially_paid_count': partially_paid_count,
        'unpaid_count': unpaid_count
    }
    
    return render_template(
        'fees.html', 
        students=students, 
        billing_records=billing_records,
        payments_list=payments_list,
        stats=admin_stats
    )

@fees_bp.route('/fees/calculate', methods=['POST'])
@login_required('admin')
def save_fees():
    """Updates fees in the database, evaluating totals on the backend as a safety guardrail."""
    student_id = request.form.get('student_id', '')
    tuition_str = request.form.get('tuition_fee', '0')
    hostel_str = request.form.get('hostel_fee', '0')
    transport_str = request.form.get('transport_fee', '0')
    paid_status = request.form.get('paid_status', 'Unpaid')
    
    if not student_id:
        flash("Please select a student for fee evaluation!", "error")
        return redirect(url_for('fees.calculate_fees'))
        
    try:
        tuition = float(tuition_str)
        hostel = float(hostel_str)
        transport = float(transport_str)
        
        if tuition < 0 or hostel < 0 or transport < 0:
            flash("Fees values cannot be negative numbers!", "error")
            return redirect(url_for('fees.calculate_fees'))
            
        total_fee = tuition + hostel + transport
    except ValueError:
        flash("Invalid numerical values entered for fees fields!", "error")
        return redirect(url_for('fees.calculate_fees'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check if student exists
        student_exists = cursor.execute(
            "SELECT COUNT(*) FROM students WHERE student_id = ?",
            (student_id,)
        ).fetchone()[0]
        
        if student_exists == 0:
            flash("Error: Student profile does not exist!", "error")
            return redirect(url_for('fees.calculate_fees'))
            
        # Get current amount_paid
        current_data = cursor.execute("SELECT amount_paid FROM fees WHERE student_id = ?", (student_id,)).fetchone()
        current_paid = current_data['amount_paid'] if current_data else 0.0
        
        if paid_status == 'Paid' or paid_status == 'Fully Paid':
            amount_paid = total_fee
            paid_status = 'Fully Paid'
        elif paid_status == 'Unpaid':
            amount_paid = 0.0
        else:
            amount_paid = current_paid
            
        # Update fees table
        cursor.execute('''
            UPDATE fees
            SET tuition_fee = ?, hostel_fee = ?, transport_fee = ?, total_fee = ?, amount_paid = ?, paid_status = ?
            WHERE student_id = ?
        ''', (tuition, hostel, transport, total_fee, amount_paid, paid_status, student_id))
        conn.commit()
        flash(f"Invoice for Student '{student_id}' saved successfully. Total: ${total_fee:.2f}", "success")
    except Exception as e:
        flash(f"Database error saving invoice: {str(e)}", "error")
    finally:
        conn.close()
        
    return redirect(url_for('fees.calculate_fees'))

@fees_bp.route('/fees/pay', methods=['POST'])
@login_required()
def process_payment():
    """Processes student simulated payments, updating invoice balance and logging transactions."""
    if session.get('role') != 'student':
        return jsonify({'success': False, 'message': 'Unauthorized: Student account required.'}), 403
        
    student_id = session.get('student_id')
    
    # Support both JSON and Form data
    if request.is_json:
        data = request.get_json() or {}
        amount_str = str(data.get('amount', '0'))
        payment_method = data.get('payment_method', '').strip()
    else:
        amount_str = request.form.get('amount', '0')
        payment_method = request.form.get('payment_method', '').strip()
        
    try:
        amount = float(amount_str)
    except ValueError:
        return jsonify({'success': False, 'message': 'Payment validation failed: Amount must be a valid number.'}), 400
        
    if amount <= 0:
        return jsonify({'success': False, 'message': 'Payment validation failed: Amount must be greater than zero.'}), 400
        
    if payment_method not in ['UPI', 'Credit Card', 'Debit Card', 'Net Banking']:
        return jsonify({'success': False, 'message': 'Payment validation failed: Invalid payment method selected.'}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Check current balance
        fee = cursor.execute("SELECT total_fee, amount_paid FROM fees WHERE student_id = ?", (student_id,)).fetchone()
        if not fee:
            conn.close()
            return jsonify({'success': False, 'message': 'Invoice not found for this student ID.'}), 404
            
        total_fee = fee['total_fee']
        amount_paid = fee['amount_paid']
        pending_amount = round(total_fee - amount_paid, 2)
        
        # Validation checks
        if amount > pending_amount:
            conn.close()
            return jsonify({'success': False, 'message': f'Payment validation failed: Amount exceeds outstanding balance of ${pending_amount:.2f}.'}), 400
            
        # Generate unique transaction ID: TXN + 8 digits
        txn_id = "TXN" + "".join(random.choices(string.digits, k=8))
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 1. Log transaction in payments table
        cursor.execute('''
            INSERT INTO payments (transaction_id, student_id, amount, payment_method, timestamp, status)
            VALUES (?, ?, ?, ?, ?, 'Success')
        ''', (txn_id, student_id, amount, payment_method, timestamp))
        
        # 2. Log in fee_transactions table
        cursor.execute('''
            INSERT INTO fee_transactions (transaction_id, student_id, amount, payment_method, timestamp, status)
            VALUES (?, ?, ?, ?, ?, 'Success')
        ''', (txn_id, student_id, amount, payment_method, timestamp))
        
        # 3. Create entry in receipts table
        cursor.execute('''
            INSERT INTO receipts (receipt_id, transaction_id, student_id, generated_at)
            VALUES (?, ?, ?, ?)
        ''', (f"REC-{txn_id}", txn_id, student_id, timestamp))
        
        # 4. Update fees totals
        new_paid = round(amount_paid + amount, 2)
        if new_paid >= total_fee:
            new_status = 'Fully Paid'
        elif new_paid > 0:
            new_status = 'Partially Paid'
        else:
            new_status = 'Unpaid'
            
        cursor.execute('''
            UPDATE fees
            SET amount_paid = ?, paid_status = ?
            WHERE student_id = ?
        ''', (new_paid, new_status, student_id))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Payment Successful',
            'transaction_id': txn_id,
            'amount_paid': amount,
            'new_balance': round(total_fee - new_paid, 2),
            'status': new_status
        })
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': f'Database error processing transaction: {str(e)}'}), 500
    finally:
        conn.close()
