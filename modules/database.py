import sqlite3
import os

# Database path in the root folder of the project
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'database.db'))

def get_db_connection():
    """Establishes a connection to the SQLite database with Row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initializes the database schema and seeds default courses if empty."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Students Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            dob TEXT NOT NULL,
            marks INTEGER NOT NULL,
            grade TEXT NOT NULL,
            remarks TEXT NOT NULL,
            clubs TEXT
        )
    ''')

    # 2. Courses Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            course_code TEXT PRIMARY KEY,
            course_name TEXT NOT NULL,
            credits INTEGER NOT NULL
        )
    ''')

    # 3. Enrollments Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            course_code TEXT NOT NULL,
            enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY(course_code) REFERENCES courses(course_code) ON DELETE CASCADE,
            UNIQUE(student_id, course_code)
        )
    ''')

    # 4. Fees Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fees (
            student_id TEXT PRIMARY KEY,
            tuition_fee REAL DEFAULT 0.0,
            hostel_fee REAL DEFAULT 0.0,
            transport_fee REAL DEFAULT 0.0,
            total_fee REAL DEFAULT 0.0,
            amount_paid REAL DEFAULT 0.0,
            due_date TEXT DEFAULT '2026-06-30',
            paid_status TEXT DEFAULT 'Unpaid',
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    ''')

    # 5. Academic Records Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS academic_records (
            student_id TEXT PRIMARY KEY,
            subject_marks TEXT NOT NULL, -- JSON string mapping subject -> mark
            gpa REAL DEFAULT 0.0,
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    ''')

    # 6. Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL, -- 'admin' or 'student'
            student_id TEXT, -- nullable, linked to student_id
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    ''')

    # 7. Attendance Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            date TEXT NOT NULL, -- YYYY-MM-DD
            status TEXT NOT NULL, -- 'Present', 'Absent', 'Late'
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            UNIQUE(student_id, date)
        )
    ''')

    # Ensure amount_paid and due_date are added to fees table if it already exists
    try:
        cursor.execute("ALTER TABLE fees ADD COLUMN amount_paid REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass  # Column already exists
    try:
        cursor.execute("ALTER TABLE fees ADD COLUMN due_date TEXT DEFAULT '2026-06-30';")
    except sqlite3.OperationalError:
        pass  # Column already exists

    # 8. Payments Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            transaction_id TEXT PRIMARY KEY,
            student_id TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Success',
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    ''')

    # 9. Receipts Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS receipts (
            receipt_id TEXT PRIMARY KEY,
            transaction_id TEXT NOT NULL,
            student_id TEXT NOT NULL,
            generated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(transaction_id) REFERENCES payments(transaction_id) ON DELETE CASCADE,
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    ''')

    # 10. Fee Transactions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fee_transactions (
            transaction_id TEXT PRIMARY KEY,
            student_id TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Success',
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    ''')

    # Seed Default Courses if table is empty
    cursor.execute("SELECT COUNT(*) FROM courses")
    if cursor.fetchone()[0] == 0:
        default_courses = [
            ("CS101", "Introduction to Python Programming", 4),
            ("CS102", "Data Structures & Algorithms", 4),
            ("MAT101", "Calculus & Linear Algebra", 4),
            ("PHY101", "Engineering Physics", 3),
            ("ECE101", "Basic Electronics", 3),
            ("ENG101", "Professional Communication", 2)
        ]
        cursor.executemany(
            "INSERT INTO courses (course_code, course_name, credits) VALUES (?, ?, ?)",
            default_courses
        )
        print("Default courses seeded successfully.")

    # Seed default admin user if users table is empty
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        from werkzeug.security import generate_password_hash
        admin_pass = generate_password_hash("admin123")
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, student_id) VALUES (?, ?, ?, ?)",
            ("admin", admin_pass, "admin", None)
        )
        print("Default admin user seeded successfully.")

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
