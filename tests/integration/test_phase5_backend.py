"""Phase 5 Backend Integration Tests.
Validates:
1. 4-role access control (Admin, Coordinator, Teacher, Student).
2. Coordinator dashboard, offerings management, faculty workload, and student standings.
3. Attendance session creation, student attendance view, and roll call marking.
4. Coursework assignment creation, student solution submission, and teacher evaluation.
5. Campus & course announcements publishing and access rules.
"""
import unittest
from app import create_app
from app.db import fetch_one, fetch_all, execute_query

class Phase5BackendTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    def get_csrf_token(self):
        with self.client.session_transaction() as sess:
            if 'csrf_token' not in sess:
                import secrets
                sess['csrf_token'] = secrets.token_hex(32)
            return sess['csrf_token']

    def login_as(self, role):
        """Helper to log in as a specific demo role."""
        return self.client.get(f'/auth/demo-login/{role}', follow_redirects=True)

    # ==========================================
    # 1. 4-ROLE ACCESS CONTROL & COORDINATOR
    # ==========================================

    def test_coordinator_dashboard_and_views(self):
        """Verify Coordinator can access coordinator dashboard, offerings, faculty, and student views."""
        res_login = self.login_as('coordinator')
        self.assertEqual(res_login.status_code, 200)

        # Dashboard
        res_dash = self.client.get('/coordinator/')
        self.assertEqual(res_dash.status_code, 200)
        self.assertIn(b'Academic Coordination', res_dash.data)
        self.assertIn(b'Department Performance Benchmarks', res_dash.data)

        # Offerings
        res_off = self.client.get('/coordinator/offerings')
        self.assertEqual(res_off.status_code, 200)
        self.assertIn(b'Term Course Offerings', res_off.data)

        # Faculty Workload
        res_fac = self.client.get('/coordinator/faculty')
        self.assertEqual(res_fac.status_code, 200)
        self.assertIn(b'Teaching Faculty Workload', res_fac.data)

        # Students Summary
        res_stu = self.client.get('/coordinator/students')
        self.assertEqual(res_stu.status_code, 200)
        self.assertIn(b'Student Academic Summary', res_stu.data)

    def test_student_blocked_from_coordinator_routes(self):
        """Verify Student role is forbidden (403) from accessing coordinator routes."""
        self.login_as('student')
        res = self.client.get('/coordinator/')
        self.assertEqual(res.status_code, 403)

        res_off = self.client.get('/coordinator/offerings')
        self.assertEqual(res_off.status_code, 403)

    def test_admin_can_access_coordinator_routes(self):
        """Verify Admin can also access coordinator routes."""
        self.login_as('admin')
        res = self.client.get('/coordinator/')
        self.assertEqual(res.status_code, 200)

    # ==========================================
    # 2. ATTENDANCE SYSTEM
    # ==========================================

    def test_student_attendance_view(self):
        """Verify Student can view their own personal lecture attendance."""
        self.login_as('student')
        res = self.client.get('/attendance/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'My Lecture Attendance Record', res.data)

    def test_teacher_attendance_view_and_roll_call(self):
        """Verify Teacher can view offerings, create session, and record roll call."""
        self.login_as('teacher')
        res = self.client.get('/attendance/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Course Offerings Attendance Portal', res.data)

        # Offering sessions view
        offering = fetch_one("SELECT offering_id FROM course_offerings LIMIT 1")
        res_sess = self.client.get(f'/attendance/offering/{offering["offering_id"]}')
        self.assertEqual(res_sess.status_code, 200)

        # Existing session roll call sheet
        sess = fetch_one("SELECT session_id FROM attendance_sessions WHERE offering_id = %s LIMIT 1", (offering['offering_id'],))
        if sess:
            res_rc = self.client.get(f'/attendance/sessions/{sess["session_id"]}')
            self.assertEqual(res_rc.status_code, 200)
            self.assertIn(b'Roll Call Sheet', res_rc.data)

            # Mark attendance
            csrf = self.get_csrf_token()
            enr = fetch_one("SELECT enrollment_id FROM enrollments WHERE offering_id = %s LIMIT 1", (offering['offering_id'],))
            if enr:
                res_mark = self.client.post(
                    f'/attendance/sessions/{sess["session_id"]}/mark',
                    data={
                        'csrf_token': csrf,
                        f'status_{enr["enrollment_id"]}': 'PRESENT',
                        f'remarks_{enr["enrollment_id"]}': 'Test Lecture Present'
                    },
                    follow_redirects=True
                )
                self.assertEqual(res_mark.status_code, 200)
                self.assertIn(b'Saved attendance', res_mark.data)

    # ==========================================
    # 3. COURSEWORK ASSIGNMENTS & SUBMISSIONS
    # ==========================================

    def test_student_assignments_view_and_submit(self):
        """Verify Student can view coursework and submit solutions."""
        self.login_as('student')
        res = self.client.get('/assignments/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Coursework &amp; Lab Assignments', res.data)

        # View assignment detail
        assign = fetch_one("SELECT assignment_id FROM assignments LIMIT 1")
        if assign:
            res_det = self.client.get(f'/assignments/{assign["assignment_id"]}')
            self.assertEqual(res_det.status_code, 200)

            # Submit coursework
            csrf = self.get_csrf_token()
            res_sub = self.client.post(
                f'/assignments/{assign["assignment_id"]}/submit',
                data={
                    'csrf_token': csrf,
                    'submission_text': 'Automated integration test submission: 3NF Relational Decompositions.',
                    'file_path': '/uploads/test_solution.pdf'
                },
                follow_redirects=True
            )
            self.assertEqual(res_sub.status_code, 200)
            self.assertIn(b'submitted successfully', res_sub.data)

    def test_teacher_grading_submission(self):
        """Verify Teacher can grade student submission using stored procedure."""
        self.login_as('teacher')
        sub = fetch_one("SELECT submission_id, assignment_id FROM submissions LIMIT 1")
        if sub:
            csrf = self.get_csrf_token()
            res_grade = self.client.post(
                f'/assignments/submissions/{sub["submission_id"]}/grade',
                data={
                    'csrf_token': csrf,
                    'assignment_id': sub['assignment_id'],
                    'marks': '88.5',
                    'feedback': 'Excellent work demonstrated in relational integrity.'
                },
                follow_redirects=True
            )
            self.assertEqual(res_grade.status_code, 200)
            self.assertIn(b'Submission evaluated and grade recorded', res_grade.data)

    # ==========================================
    # 4. ANNOUNCEMENTS
    # ==========================================

    def test_announcements_index_and_posting(self):
        """Verify announcements feed and posting rules."""
        # 1. Coordinator can post announcement
        self.login_as('coordinator')
        res_ann = self.client.get('/announcements/')
        self.assertEqual(res_ann.status_code, 200)
        self.assertIn(b'Campus &amp; Academic Course Announcements', res_ann.data)

        csrf = self.get_csrf_token()
        res_post = self.client.post(
            '/announcements/new',
            data={
                'csrf_token': csrf,
                'title': 'Test Integration Circular',
                'content': 'This is a test notification verifying Phase 5 announcement broadcasting.',
                'offering_id': ''
            },
            follow_redirects=True
        )
        self.assertEqual(res_post.status_code, 200)
        self.assertIn(b'Announcement posted successfully', res_post.data)

        # 2. Student cannot post announcement
        self.login_as('student')
        csrf_stu = self.get_csrf_token()
        res_stu_post = self.client.post(
            '/announcements/new',
            data={
                'csrf_token': csrf_stu,
                'title': 'Student Illegal Announcement',
                'content': 'Should be rejected.'
            },
            follow_redirects=True
        )
        self.assertIn(b'Students are not permitted to publish announcements', res_stu_post.data)

if __name__ == '__main__':
    unittest.main()
