import unittest
import json
import os
from app import app
from modules.database import init_db
from seed_db import seed_data

class TestSmartCampusPortal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Seeds the database once before all tests."""
        init_db()
        seed_data()

    def setUp(self):
        """Prepares application configurations and SQLite client for testing."""
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

    def login_admin(self):
        """Helper to inject an active admin session."""
        with self.client.session_transaction() as sess:
            sess['username'] = 'admin'
            sess['role'] = 'admin'

    def login_student(self, student_id='1RV22CS001'):
        """Helper to inject an active student session."""
        with self.client.session_transaction() as sess:
            sess['username'] = student_id
            sess['role'] = 'student'
            sess['student_id'] = student_id

    def test_0_authentication_flow(self):
        """Tests the secure authentication mechanism (Login, Logout, Guards)."""
        # 1. Accessing landing page without login redirects to /login
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])

        # 2. Login Page GET request
        resp = self.client.get('/login')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Login", resp.data)

        # 3. POST login with invalid credentials
        resp = self.client.post('/login', data={
            'username': 'admin',
            'password': 'wrongpassword',
            'role': 'admin'
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Invalid credentials", resp.data)

        # 4. POST login with incorrect role selection
        resp = self.client.post('/login', data={
            'username': 'admin',
            'password': 'admin123',
            'role': 'student'
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Incorrect role selection", resp.data)

        # 5. POST login with valid credentials (admin)
        resp = self.client.post('/login', data={
            'username': 'admin',
            'password': 'admin123',
            'role': 'admin'
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Welcome", resp.data)

        # 6. Logout
        resp = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"logged out", resp.data)

    def test_0_student_role_guards(self):
        """Tests role-based access control (RBAC) restrictions for student accounts."""
        # Log in as Student
        self.login_student('1RV22CS001')

        # 1. Student can access landing /
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)

        # 2. Student cannot access /dashboard
        resp = self.client.get('/dashboard', follow_redirects=True)
        self.assertIn(b"Admin permissions required", resp.data)

        # 3. Student cannot access /registration
        resp = self.client.get('/registration', follow_redirects=True)
        self.assertIn(b"Admin permissions required", resp.data)

        # 4. Student cannot access /attendance
        resp = self.client.get('/attendance', follow_redirects=True)
        self.assertIn(b"Admin permissions required", resp.data)

        # 5. Student can look up their own profile
        resp = self.client.get('/records/lookup/1RV22CS001')
        self.assertEqual(resp.status_code, 200)

        # 6. Student cannot look up another student's profile
        resp = self.client.get('/records/lookup/1RV22CS002', follow_redirects=True)
        self.assertIn(b"Access denied", resp.data)

        # 7. Student can download their own report card PDF
        resp = self.client.get('/reports/pdf/report-card/1RV22CS001')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, 'application/pdf')

        # 8. Student cannot download another student's report card PDF
        resp = self.client.get('/reports/pdf/report-card/1RV22CS002', follow_redirects=True)
        self.assertIn(b"Access denied", resp.data)

    def test_1_pages_get(self):
        """Verifies that all page routes compile templates and return 200 OK for admin."""
        self.login_admin()
        routes = [
            '/',
            '/dashboard',
            '/registration',
            '/enrollment',
            '/records',
            '/sorting-searching',
            '/fees',
            '/file-handling',
            '/directory-scan',
            '/analytics',
            '/attendance'
        ]
        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200, f"GET {route} failed with status {response.status_code}")

    def test_2_registration_post(self):
        """Tests student registration logic and database writing."""
        self.login_admin()
        data = {
            'student_id': 'TESTUSN99',
            'name': 'Test Bot',
            'email': 'testbot@campus.edu',
            'dob': '2005-01-01',
            'marks': '85',
            'clubs': ['Sports', 'Coding']
        }
        response = self.client.post('/registration/add', data=data)
        # Should redirect on success
        self.assertEqual(response.status_code, 302)

    def test_3_course_add_post(self):
        """Tests new course registration logic."""
        self.login_admin()
        data = {
            'course_code': 'TEST101',
            'course_name': 'Software Engineering Test',
            'credits': '3'
        }
        response = self.client.post('/enrollment/course/add', data=data)
        self.assertEqual(response.status_code, 302)

    def test_4_enrollment_post(self):
        """Tests student course enrollment and credits limits."""
        self.login_admin()
        data = {
            'student_id': 'TESTUSN99',
            'course_code': 'TEST101'
        }
        response = self.client.post('/enrollment/student/enroll', data=data)
        self.assertEqual(response.status_code, 302)

    def test_5_records_set_analysis(self):
        """Tests the event participation set operations."""
        self.login_admin()
        response = self.client.get('/records?op=intersection&set_a=sports&set_b=coding')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Analysis Result", response.data)

    def test_6_sorting_searching_run(self):
        """Tests sorting and searching execution and trace outputs."""
        self.login_admin()
        # 1. Bubble Sort Test
        data_sort = {
            'action': 'sort',
            'input_list': 'USN003, USN001, USN002',
            'sort_algo': 'bubble'
        }
        response_sort = self.client.post('/sorting-searching/run', data=data_sort)
        self.assertEqual(response_sort.status_code, 200)
        res_json = json.loads(response_sort.data.decode('utf-8'))
        self.assertTrue(res_json.get('success'))
        self.assertIn('Bubble Sort', res_json.get('algo'))

        # 2. Binary Search Test
        data_search = {
            'action': 'search',
            'input_list': 'USN003, USN001, USN002',
            'search_algo': 'binary',
            'target': 'USN002'
        }
        response_search = self.client.post('/sorting-searching/run', data=data_search)
        self.assertEqual(response_search.status_code, 200)
        res_json_search = json.loads(response_search.data.decode('utf-8'))
        self.assertTrue(res_json_search.get('success'))
        self.assertEqual(res_json_search.get('found_at'), 1)

    def test_7_fees_post(self):
        """Tests student billing configuration updates."""
        self.login_admin()
        data = {
            'student_id': 'TESTUSN99',
            'tuition_fee': '2500',
            'hostel_fee': '600',
            'transport_fee': '150',
            'paid_status': 'Paid'
        }
        response = self.client.post('/fees/calculate', data=data)
        self.assertEqual(response.status_code, 302)

    def test_8_file_handling_operations(self):
        """Tests flat file backup and student report card dumps."""
        self.login_admin()
        # Test DB flat-file backup
        resp_backup = self.client.post('/file-handling/backup')
        self.assertEqual(resp_backup.status_code, 302)
        
        # Verify backup exists
        backup_file = os.path.abspath(os.path.join(os.path.dirname(__file__), 'reports', 'academic_records.txt'))
        self.assertTrue(os.path.exists(backup_file))
        
        # Test report card generation
        resp_card = self.client.post('/file-handling/report-card', data={'student_id': 'TESTUSN99'})
        self.assertEqual(resp_card.status_code, 302)
        
        # Verify custom report exists
        report_file = os.path.abspath(os.path.join(os.path.dirname(__file__), 'reports', 'report_TESTUSN99.txt'))
        self.assertTrue(os.path.exists(report_file))

    def test_9_directory_scan_exception_guards(self):
        """Tests directory scanning and user-defined exception catches."""
        self.login_admin()
        # Standard Scan (reports directory)
        response_valid = self.client.post('/directory-scan/scan', data={'target_path': 'reports'})
        self.assertEqual(response_valid.status_code, 200)
        self.assertIn(b"Tree Structure Console", response_valid.data)

        # Restricted Path scan (triggers RestrictedPathError)
        response_denied = self.client.post('/directory-scan/scan', data={'target_path': 'C:/Windows'})
        self.assertEqual(response_denied.status_code, 200)
        self.assertIn(b"Security Warning [RestrictedPathError]", response_denied.data)

        # Non-existent scan (triggers DirectoryNotFoundError)
        response_missing = self.client.post('/directory-scan/scan', data={'target_path': 'missing_folder_abc'})
        self.assertEqual(response_missing.status_code, 200)
        self.assertIn(b"DirectoryNotFoundError", response_missing.data)

    def test_y_analytics_default(self):
        """Tests Pandas spreadsheet analyzer loaded with demo data."""
        self.login_admin()
        response = self.client.get('/analytics')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Subject Performance Statistics", response.data)
        self.assertIn(b"Top Class Performers", response.data)

    def test_z_student_lookup_api(self):
        """Tests the new AJAX student lookup API endpoint."""
        self.login_admin()
        # 1. Test lookup for non-existent student
        response_missing = self.client.get('/records/lookup/NONEXISTENT123')
        self.assertEqual(response_missing.status_code, 404)
        res_json = json.loads(response_missing.data.decode('utf-8'))
        self.assertFalse(res_json.get('success'))

        # 2. Test lookup for valid student (TESTUSN99 registered in test_2)
        response_valid = self.client.get('/records/lookup/TESTUSN99')
        self.assertEqual(response_valid.status_code, 200)
        res_json_valid = json.loads(response_valid.data.decode('utf-8'))
        self.assertTrue(res_json_valid.get('success'))
        self.assertEqual(res_json_valid['student']['name'], 'Test Bot')
        self.assertEqual(res_json_valid['student']['email'], 'testbot@campus.edu')

    def test_attendance_management(self):
        """Tests marking and retrieving daily attendance records."""
        self.login_admin()
        
        # 1. Mark attendance for seeded students
        data = {
            'date': '2026-05-26',
            'status_1RV22CS001': 'Present',
            'status_1RV22CS002': 'Absent',
            'status_1RV22CS003': 'Late'
        }
        resp = self.client.post('/attendance/mark', data=data, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Successfully saved attendance logs", resp.data)
        
        # 2. View attendance logs with filters
        resp = self.client.get('/attendance?date=2026-05-26&status=Absent')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Bob Smith", resp.data)
        self.assertIn(b"Absent", resp.data)

    def test_pdf_report_downloads(self):
        """Tests that all 5 ReportLab PDF documents are generated successfully (including admin summaries)."""
        self.login_admin()
        
        # 1. Single student report card
        resp = self.client.get('/reports/pdf/report-card/1RV22CS001')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, 'application/pdf')
        
        # 2. Single student attendance audit
        resp = self.client.get('/reports/pdf/attendance/1RV22CS001')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, 'application/pdf')
        
        # 3. Single student fee receipt
        resp = self.client.get('/reports/pdf/fee-receipt/1RV22CS001')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, 'application/pdf')
        
        # 4. Performance summary (Admin only)
        resp = self.client.get('/reports/pdf/performance-summary')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, 'application/pdf')

        # 5. Payment summary (Admin only)
        resp = self.client.get('/reports/pdf/payment-summary')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, 'application/pdf')

    def test_fee_self_service_payments(self):
        """Tests student simulated payments validation, ledgers balance calculations, and receipts."""
        # 1. Non-student cannot pay
        self.login_admin()
        resp = self.client.post('/fees/pay', json={'amount': 100, 'payment_method': 'UPI'})
        self.assertEqual(resp.status_code, 403)
        
        # 2. Student login
        self.login_student('1RV22CS001')
        
        # 3. Validation: zero / negative payment
        resp = self.client.post('/fees/pay', json={'amount': -50.0, 'payment_method': 'UPI'})
        self.assertEqual(resp.status_code, 400)
        res_json = resp.get_json()
        self.assertFalse(res_json['success'])
        self.assertIn('validation failed', res_json['message'])
        
        # 4. Validation: invalid payment method
        resp = self.client.post('/fees/pay', json={'amount': 100.0, 'payment_method': 'BitCoin'})
        self.assertEqual(resp.status_code, 400)
        
        # 5. Validation: exceed balance limit
        from modules.database import get_db_connection
        conn = get_db_connection()
        fee = conn.execute("SELECT total_fee, amount_paid FROM fees WHERE student_id = '1RV22CS001'").fetchone()
        conn.close()
        outstanding = fee['total_fee'] - fee['amount_paid']
        
        # Try to pay outstanding + 100 (should fail)
        resp = self.client.post('/fees/pay', json={'amount': outstanding + 100.0, 'payment_method': 'UPI'})
        self.assertEqual(resp.status_code, 400)
        
        # 6. Valid simulated payment
        pay_amount = min(50.0, outstanding) if outstanding > 0 else 0.0
        if pay_amount > 0:
            resp = self.client.post('/fees/pay', json={'amount': pay_amount, 'payment_method': 'UPI'})
            self.assertEqual(resp.status_code, 200)
            res_json = resp.get_json()
            self.assertTrue(res_json['success'])
            self.assertIn('transaction_id', res_json)
            txn_id = res_json['transaction_id']
            
            # 7. Check receipt PDF download for transaction ID
            resp_pdf = self.client.get(f'/reports/pdf/fee-receipt/{txn_id}')
            self.assertEqual(resp_pdf.status_code, 200)
            self.assertEqual(resp_pdf.mimetype, 'application/pdf')


    def test_fee_analytics_sync(self):
        """Verifies that student payments dynamically update admin dashboard analytics metrics immediately."""
        from modules.database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Fetch initial DB values
        initial_collected = cursor.execute("SELECT SUM(amount_paid) FROM fees").fetchone()[0] or 0.0
        initial_pending = cursor.execute("SELECT SUM(total_fee - amount_paid) FROM fees").fetchone()[0] or 0.0
        conn.close()
        
        # 2. Log in as a student with outstanding balance ('1RV22CS004' who has $1000 outstanding in seed data)
        self.login_student('1RV22CS004')
        
        # Make first payment of $400
        payment_amount_1 = 400.0
        resp = self.client.post('/fees/pay', json={
            'amount': payment_amount_1,
            'payment_method': 'UPI'
        })
        self.assertEqual(resp.status_code, 200)
        res_json = resp.get_json()
        self.assertTrue(res_json['success'])
        
        # Verify database updates
        conn = get_db_connection()
        cursor = conn.cursor()
        collected_after_1 = cursor.execute("SELECT SUM(amount_paid) FROM fees").fetchone()[0] or 0.0
        pending_after_1 = cursor.execute("SELECT SUM(total_fee - amount_paid) FROM fees").fetchone()[0] or 0.0
        
        self.assertEqual(collected_after_1, initial_collected + payment_amount_1)
        self.assertEqual(pending_after_1, initial_pending - payment_amount_1)
        
        # Verify transaction logs in tables
        txn_id = res_json['transaction_id']
        pay_txn = cursor.execute("SELECT * FROM payments WHERE transaction_id = ?", (txn_id,)).fetchone()
        fee_txn = cursor.execute("SELECT * FROM fee_transactions WHERE transaction_id = ?", (txn_id,)).fetchone()
        self.assertIsNotNone(pay_txn)
        self.assertIsNotNone(fee_txn)
        self.assertEqual(pay_txn['amount'], payment_amount_1)
        self.assertEqual(fee_txn['amount'], payment_amount_1)
        self.assertEqual(pay_txn['status'], 'Success')
        self.assertEqual(fee_txn['status'], 'Success')
        
        # Make second payment of $200
        payment_amount_2 = 200.0
        resp2 = self.client.post('/fees/pay', json={
            'amount': payment_amount_2,
            'payment_method': 'Credit Card'
        })
        self.assertEqual(resp2.status_code, 200)
        res_json2 = resp2.get_json()
        self.assertTrue(res_json2['success'])
        
        # Verify database updates after multiple payments
        collected_after_2 = cursor.execute("SELECT SUM(amount_paid) FROM fees").fetchone()[0] or 0.0
        pending_after_2 = cursor.execute("SELECT SUM(total_fee - amount_paid) FROM fees").fetchone()[0] or 0.0
        conn.close()
        
        self.assertEqual(collected_after_2, initial_collected + payment_amount_1 + payment_amount_2)
        self.assertEqual(pending_after_2, initial_pending - payment_amount_1 - payment_amount_2)
        
        # 3. Log in as admin and verify dashboard API metrics return correct updated sums
        self.login_admin()
        resp_admin = self.client.get('/dashboard')
        self.assertEqual(resp_admin.status_code, 200)
        html_data = resp_admin.data.decode('utf-8')
        
        # Total fees collected is rendered as "${stats.paid_fees_sum}"
        expected_collected_str = f"${collected_after_2:.2f}"
        self.assertIn(expected_collected_str, html_data)
        
        # Pending fees is rendered in stats
        resp_landing = self.client.get('/')
        self.assertEqual(resp_landing.status_code, 200)


    def test_student_registration_user_creation(self):
        """Verifies that registering a new student automatically creates a login user account in the database."""
        self.login_admin()
        
        # Register a new student
        data = {
            'student_id': 'REGTESTUSN1',
            'name': 'Register Test Bot',
            'email': 'regtestbot@campus.edu',
            'dob': '2005-01-01',
            'marks': '80',
            'clubs': ['Drama']
        }
        
        # Post to registration add endpoint
        resp = self.client.post('/registration/add', data=data, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Student Registered Successfully", resp.data)
        self.assertIn(b"REGTESTUSN1", resp.data)
        
        # Query database to confirm user account was created in same transaction
        from modules.database import get_db_connection
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username = 'REGTESTUSN1'").fetchone()
        conn.close()
        
        self.assertIsNotNone(user)
        self.assertEqual(user['role'], 'student')
        self.assertEqual(user['student_id'], 'REGTESTUSN1')
        
        # Logout the admin session first
        self.client.get('/logout', follow_redirects=True)
        
        # Attempt to login using the automatically created credentials
        resp_login = self.client.post('/login', data={
            'username': 'REGTESTUSN1',
            'password': 'REGTESTUSN1',
            'role': 'student'
        }, follow_redirects=True)
        
        self.assertEqual(resp_login.status_code, 200)
        self.assertIn(b"Welcome", resp_login.data)
        self.assertIn(b"Student Portal", resp_login.data)

    def test_chatbot_api(self):
        """Tests the keyword extraction and SQLite query generation of the AI assistant."""
        # 1. Query for top performer
        resp = self.client.post('/chatbot/query', json={'message': 'Who is the top performer?'})
        self.assertEqual(resp.status_code, 200)
        res_json = resp.get_json()
        self.assertIn('top performer', res_json['response'].lower())
        
        # 2. Query for attendance defaulters
        resp = self.client.post('/chatbot/query', json={'message': 'list attendance defaulters'})
        self.assertEqual(resp.status_code, 200)
        res_json = resp.get_json()
        self.assertTrue('defaulter' in res_json['response'].lower() or 'attendance' in res_json['response'].lower())
        
        # 3. Query for fee collection summary
        resp = self.client.post('/chatbot/query', json={'message': 'what is the total fee collected?'})
        self.assertEqual(resp.status_code, 200)
        res_json = resp.get_json()
        self.assertIn('collected', res_json['response'].lower())
        
        # 4. Query for student lookup
        resp = self.client.post('/chatbot/query', json={'message': 'search student 1rv22cs001'})
        self.assertEqual(resp.status_code, 200)
        res_json = resp.get_json()
        self.assertIn('alice johnson', res_json['response'].lower())
        
        # 5. Query for navigation help
        resp = self.client.post('/chatbot/query', json={'message': 'help me navigate'})
        self.assertEqual(resp.status_code, 200)
        res_json = resp.get_json()
        self.assertIn('navigation', res_json['response'].lower())

    def tearDown(self):
        """Cleans up generated test files from reports directory."""
        report_file = os.path.abspath(os.path.join(os.path.dirname(__file__), 'reports', 'report_TESTUSN99.txt'))
        if os.path.exists(report_file):
            try:
                os.remove(report_file)
            except Exception:
                pass

if __name__ == '__main__':
    unittest.main()
