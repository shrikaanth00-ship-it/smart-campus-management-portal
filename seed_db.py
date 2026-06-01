import sqlite3
import json
import os

# Use relative path from current workspace run directory to find database.db
DB_PATH = "database.db"

def seed_data():
    if not os.path.exists(DB_PATH):
        print("Database file not found. Seeder aborted.")
        return
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Clear existing entries to prevent duplication errors during seeding
    cursor.execute("DELETE FROM enrollments")
    cursor.execute("DELETE FROM fees")
    cursor.execute("DELETE FROM academic_records")
    cursor.execute("DELETE FROM students")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM attendance")
    cursor.execute("DELETE FROM payments")
    cursor.execute("DELETE FROM fee_transactions")
    cursor.execute("DELETE FROM receipts")
    
    # 2. Insert mock students
    students = [
        ("1RV22CS001", "Alice Johnson", "alice@campus.edu", "2004-03-12", 92, "A", "Outstanding academic performance. Keep it up!", "Sports,Coding"),
        ("1RV22CS002", "Bob Smith", "bob@campus.edu", "2003-08-20", 78, "C", "Good performance, with room for improvement in some areas.", "Sports"),
        ("1RV22CS003", "Charlie Davis", "charlie@campus.edu", "2004-11-05", 85, "B", "Strong academic record. Very good work.", "Coding,Drama"),
        ("1RV22CS004", "Diana Prince", "diana@campus.edu", "2004-01-30", 97, "A", "Outstanding academic performance. Keep it up!", "Drama"),
        ("1RV22CS005", "Evan Wright", "evan@campus.edu", "2003-05-15", 45, "F", "Unsatisfactory. Remedial classes recommended.", "")
    ]
    cursor.executemany(
        "INSERT INTO students (student_id, name, email, dob, marks, grade, remarks, clubs) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        students
    )
    
    # 3. Insert mock fees
    fees = [
        ("1RV22CS001", 2000.0, 800.0, 150.0, 2950.0, 2950.0, "2026-06-30", "Fully Paid"),
        ("1RV22CS002", 2000.0, 0.0, 150.0, 2150.0, 0.0, "2026-06-30", "Unpaid"),
        ("1RV22CS003", 2000.0, 800.0, 0.0, 2800.0, 2800.0, "2026-06-30", "Fully Paid"),
        ("1RV22CS004", 2000.0, 0.0, 0.0, 2000.0, 1000.0, "2026-06-30", "Partially Paid"),
        ("1RV22CS005", 2000.0, 800.0, 150.0, 2950.0, 0.0, "2026-06-30", "Unpaid")
    ]
    cursor.executemany(
        "INSERT INTO fees (student_id, tuition_fee, hostel_fee, transport_fee, total_fee, amount_paid, due_date, paid_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        fees
    )
    
    # 3b. Insert mock payments / fee transactions
    mock_payments = [
        ("TXN00000001", "1RV22CS001", 2950.0, "UPI", "2026-05-15 10:30:00", "Success"),
        ("TXN00000002", "1RV22CS003", 2800.0, "Credit Card", "2026-05-16 14:15:00", "Success"),
        ("TXN00000003", "1RV22CS004", 1000.0, "Debit Card", "2026-05-17 09:45:00", "Success")
    ]
    cursor.executemany(
        "INSERT INTO payments (transaction_id, student_id, amount, payment_method, timestamp, status) VALUES (?, ?, ?, ?, ?, ?)",
        mock_payments
    )
    cursor.executemany(
        "INSERT INTO fee_transactions (transaction_id, student_id, amount, payment_method, timestamp, status) VALUES (?, ?, ?, ?, ?, ?)",
        mock_payments
    )
    # Also add matching entries to receipts
    mock_receipts = [
        ("REC-TXN00000001", "TXN00000001", "1RV22CS001", "2026-05-15 10:30:00"),
        ("REC-TXN00000002", "TXN00000002", "1RV22CS003", "2026-05-16 14:15:00"),
        ("REC-TXN00000003", "TXN00000003", "1RV22CS004", "2026-05-17 09:45:00")
    ]
    cursor.executemany(
        "INSERT INTO receipts (receipt_id, transaction_id, student_id, generated_at) VALUES (?, ?, ?, ?)",
        mock_receipts
    )
    
    # 4. Insert mock academic records
    for sid, _, _, _, marks, _, _, _ in students:
        subject_marks = json.dumps({"Core Subjects": marks})
        gpa = round(marks / 20.0, 2)
        cursor.execute(
            "INSERT INTO academic_records (student_id, subject_marks, gpa) VALUES (?, ?, ?)",
            (sid, subject_marks, gpa)
        )
        
    # 5. Insert mock enrollments
    enrollments = [
        ("1RV22CS001", "CS101"),
        ("1RV22CS001", "CS102"),
        ("1RV22CS002", "CS101"),
        ("1RV22CS002", "PHY101"),
        ("1RV22CS003", "CS102"),
        ("1RV22CS003", "MAT101"),
        ("1RV22CS004", "ECE101"),
        ("1RV22CS004", "ENG101")
    ]
    cursor.executemany(
        "INSERT INTO enrollments (student_id, course_code) VALUES (?, ?)",
        enrollments
    )

    # 6. Insert mock users
    from werkzeug.security import generate_password_hash
    admin_pass = generate_password_hash("admin123")
    cursor.execute(
        "INSERT INTO users (username, password_hash, role, student_id) VALUES (?, ?, ?, ?)",
        ("admin", admin_pass, "admin", None)
    )
    
    for sid, name, _, _, _, _, _, _ in students:
        spass = generate_password_hash(sid)
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, student_id) VALUES (?, ?, ?, ?)",
            (sid, spass, "student", sid)
        )
                       
    # 7. Insert mock attendance
    attendance_dates = ["2026-05-12", "2026-05-13", "2026-05-14", "2026-05-15", 
                        "2026-05-18", "2026-05-19", "2026-05-20", "2026-05-21", 
                        "2026-05-22", "2026-05-25"]
    
    attendance_map = {
        "1RV22CS001": ["Present"] * 10,
        "1RV22CS002": ["Present", "Present", "Absent", "Present", "Present", "Present", "Absent", "Present", "Present", "Present"],
        "1RV22CS003": ["Present", "Present", "Absent", "Present", "Late", "Present", "Absent", "Present", "Present", "Present"],
        "1RV22CS004": ["Present", "Present", "Present", "Present", "Present", "Late", "Present", "Present", "Present", "Present"],
        "1RV22CS005": ["Present", "Absent", "Absent", "Late", "Present", "Absent", "Late", "Present", "Absent", "Present"]
    }
    
    for sid, statuses in attendance_map.items():
        for i, status in enumerate(statuses):
            date = attendance_dates[i]
            cursor.execute(
                "INSERT INTO attendance (student_id, date, status) VALUES (?, ?, ?)",
                (sid, date, status)
            )
    
    conn.commit()
    print("Database seeded successfully.")
    conn.close()

if __name__ == '__main__':
    seed_data()
