import unittest
from extensions import db
from app import create_app
from models import User, Organization, Announcement, Product, PageView
from services.auth_service import AuthService
from services.order_service import OrderService


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class OrgApprovalWorkflowTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def _register_and_login(self, full_name, email, password, role="student"):
        AuthService.register(full_name, email, password, role)
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=False,
        )

    def _login(self, email, password):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=False,
        )

    def _logout(self):
        return self.client.get("/logout", follow_redirects=False)

    def test_public_registration_blocks_moderator_role(self):
        success, message = AuthService.register(
            "Fake Mod", "fakemod@gbox.adnu.edu.ph", "pass123", "moderator"
        )
        self.assertFalse(success)
        self.assertIn("Invalid", message)
        self.assertIsNone(User.query.filter_by(email="fakemod@gbox.adnu.edu.ph").first())

    def test_full_org_registration_validation_and_approval_flow(self):
        ok, mod = AuthService.create_moderator("Site Moderator", "mod@adnu.edu.ph", "modpass")
        self.assertTrue(ok)
        self.assertEqual(mod.role, "moderator")

        AuthService.register("Student User", "student@gbox.adnu.edu.ph", "studpass", "student")

        resp = self._register_and_login("Org Admin", "cs@gbox.adnu.edu.ph", "orgpass", "org_admin")
        self.assertEqual(resp.status_code, 302)

        dash_resp = self.client.get("/dashboard/", follow_redirects=False)
        self.assertEqual(dash_resp.status_code, 302)
        self.assertIn("/dashboard/setup", dash_resp.location)

        setup_resp = self.client.post(
            "/dashboard/setup",
            data={
                "name": "Computer Science Society",
                "category": "curricular",
                "adviser_name": "Prof. Maria Santos",
                "contact_email": "css@gbox.adnu.edu.ph",
                "bio": "Official CS student organization at AdNU.",
                "registration_notes": "OSA Accreditation #2026-014",
                "proof_url": "https://example.com/osa-endorsement",
            },
            follow_redirects=True,
        )
        self.assertEqual(setup_resp.status_code, 200)
        self.assertIn(b"Pending Validation", setup_resp.data)

        org = Organization.query.filter_by(slug="computer-science-society").first()
        self.assertIsNotNone(org)
        self.assertEqual(org.status, Organization.STATUS_PENDING)

        for protected_path in ("/dashboard/announcements", "/dashboard/merch", "/dashboard/orders", "/dashboard/settings"):
            blocked = self.client.get(protected_path, follow_redirects=False)
            self.assertEqual(blocked.status_code, 302)
            self.assertIn("/dashboard/", blocked.location)

        ann = Announcement(org_id=org.id, title="Hidden Announcement", content="Should not appear yet")
        prod = Product(org_id=org.id, name="CS Lanyard", description="Blue lanyard", price=120.00, stock=10)
        db.session.add_all([ann, prod])
        db.session.commit()

        self._logout()
        self._login("student@gbox.adnu.edu.ph", "studpass")
        home_resp = self.client.get("/")
        self.assertNotIn(b"Computer Science Society", home_resp.data)
        self.assertNotIn(b"Hidden Announcement", home_resp.data)

        org_page_resp = self.client.get(f"/org/{org.slug}")
        self.assertEqual(org_page_resp.status_code, 404)

        student = User.query.filter_by(email="student@gbox.adnu.edu.ph").first()
        order_ok, order_err = OrderService.create_order(student.user_id, prod.id, 1)
        self.assertFalse(order_ok)

        mod_blocked = self.client.get("/moderation/", follow_redirects=False)
        self.assertEqual(mod_blocked.status_code, 302)

        self._logout()
        mod_login = self._login("mod@adnu.edu.ph", "modpass")
        self.assertEqual(mod_login.status_code, 302)
        self.assertIn("/moderation/", mod_login.location)

        mod_panel = self.client.get("/moderation/")
        self.assertEqual(mod_panel.status_code, 200)
        self.assertIn(b"Computer Science Society", mod_panel.data)

        bad_reject = self.client.post(
            f"/moderation/organizations/{org.id}/reject",
            data={"remarks": "   "},
            follow_redirects=True,
        )
        self.assertEqual(bad_reject.status_code, 200)
        db.session.refresh(org)
        self.assertEqual(org.status, Organization.STATUS_PENDING)

        reject_resp = self.client.post(
            f"/moderation/organizations/{org.id}/reject",
            data={"remarks": "Please upload a valid OSA endorsement document."},
            follow_redirects=True,
        )
        self.assertEqual(reject_resp.status_code, 200)
        db.session.refresh(org)
        self.assertEqual(org.status, Organization.STATUS_REJECTED)
        self.assertEqual(org.review_remarks, "Please upload a valid OSA endorsement document.")
        self.assertEqual(org.reviewed_by, mod.user_id)

        self._logout()
        self._login("cs@gbox.adnu.edu.ph", "orgpass")
        rejected_dash = self.client.get("/dashboard/")
        self.assertIn(b"Registration Rejected", rejected_dash.data)
        self.assertIn(b"Please upload a valid OSA endorsement document.", rejected_dash.data)

        resubmit_resp = self.client.post(
            "/dashboard/resubmit",
            data={
                "name": "Computer Science Society",
                "category": "curricular",
                "adviser_name": "Prof. Maria Santos",
                "contact_email": "css@gbox.adnu.edu.ph",
                "bio": "Official CS student organization at AdNU.",
                "registration_notes": "Updated OSA Accreditation #2026-014",
                "proof_url": "https://example.com/osa-endorsement-verified",
            },
            follow_redirects=True,
        )
        self.assertEqual(resubmit_resp.status_code, 200)
        db.session.refresh(org)
        self.assertEqual(org.status, Organization.STATUS_PENDING)
        self.assertIsNone(org.review_remarks)

        self._logout()
        self._login("mod@adnu.edu.ph", "modpass")
        approve_resp = self.client.post(
            f"/moderation/organizations/{org.id}/approve",
            data={"remarks": "Verified with OSA."},
            follow_redirects=True,
        )
        self.assertEqual(approve_resp.status_code, 200)
        db.session.refresh(org)
        self.assertEqual(org.status, Organization.STATUS_APPROVED)
        self.assertEqual(org.reviewed_by, mod.user_id)
        self.assertIsNotNone(org.reviewed_at)

        self._logout()
        self._login("cs@gbox.adnu.edu.ph", "orgpass")
        approved_dash = self.client.get("/dashboard/")
        self.assertEqual(approved_dash.status_code, 200)
        self.assertIn(b"Dashboard Overview", approved_dash.data)

        ann_dash = self.client.get("/dashboard/announcements")
        self.assertEqual(ann_dash.status_code, 200)

        self._logout()
        self._login("student@gbox.adnu.edu.ph", "studpass")
        home_after = self.client.get("/")
        self.assertIn(b"Computer Science Society", home_after.data)
        self.assertNotIn(b"Hidden Announcement", home_after.data)

        public_after = self.client.get(f"/org/{org.slug}")
        self.assertEqual(public_after.status_code, 200)
        self.assertIn(b"CS Lanyard", public_after.data)
        self.assertNotIn(b"Hidden Announcement", public_after.data)

        order_ok_after, _ = OrderService.create_order(student.user_id, prod.id, 1)
        self.assertTrue(order_ok_after)

    def test_create_moderator_cli_command(self):
        runner = self.app.test_cli_runner()
        result = runner.invoke(
            args=[
                "create-moderator",
                "--name",
                "CLI Mod",
                "--email",
                "climod@adnu.edu.ph",
                "--password",
                "secret123",
            ]
        )
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Moderator account created", result.output)
        user = User.query.filter_by(email="climod@adnu.edu.ph").first()
        self.assertIsNotNone(user)
        self.assertEqual(user.role, "moderator")

    def test_search_filter_and_preview_behavior(self):
        AuthService.create_moderator("Mod", "mod2@adnu.edu.ph", "modpass")
        AuthService.register("Admin A", "a@gbox.adnu.edu.ph", "pass", "org_admin")
        AuthService.register("Admin B", "b@gbox.adnu.edu.ph", "pass", "org_admin")
        AuthService.register("Student", "s@gbox.adnu.edu.ph", "pass", "student")

        admin_a = User.query.filter_by(email="a@gbox.adnu.edu.ph").first()
        admin_b = User.query.filter_by(email="b@gbox.adnu.edu.ph").first()
        mod = User.query.filter_by(email="mod2@adnu.edu.ph").first()

        approved_org = Organization(
            user_id=admin_a.user_id,
            name="AdNU Robotics",
            slug="adnu-robotics",
            category="curricular",
            status=Organization.STATUS_APPROVED,
            reviewed_by=mod.user_id,
        )
        pending_org = Organization(
            user_id=admin_b.user_id,
            name="AdNU Robotics Pending",
            slug="adnu-robotics-pending",
            category="curricular",
            status=Organization.STATUS_PENDING,
        )
        db.session.add_all([approved_org, pending_org])
        db.session.flush()
        db.session.add_all([
            Announcement(
                org_id=approved_org.id,
                title="Robotics Expo",
                content="Open to all",
                status=Announcement.STATUS_APPROVED,
            ),
            Announcement(
                org_id=approved_org.id,
                title="Robotics Unapproved Post",
                content="Still pending review",
                status=Announcement.STATUS_PENDING,
            ),
            Announcement(
                org_id=pending_org.id,
                title="Robotics Secret",
                content="Should stay hidden",
                status=Announcement.STATUS_APPROVED,
            ),
        ])
        db.session.commit()

        self._login("mod2@adnu.edu.ph", "modpass")
        preview_resp = self.client.get("/org/adnu-robotics-pending")
        self.assertEqual(preview_resp.status_code, 200)
        self.assertIn(b"Preview Mode", preview_resp.data)
        self.assertEqual(PageView.query.filter_by(org_id=pending_org.id).count(), 0)

        self._logout()
        self._login("s@gbox.adnu.edu.ph", "pass")
        search_resp = self.client.get("/?search=Robotics&category=curricular")
        self.assertEqual(search_resp.status_code, 200)
        self.assertIn(b"AdNU Robotics", search_resp.data)
        self.assertIn(b"Robotics Expo", search_resp.data)
        self.assertNotIn(b"Robotics Unapproved Post", search_resp.data)
        self.assertNotIn(b"AdNU Robotics Pending", search_resp.data)
        self.assertNotIn(b"Robotics Secret", search_resp.data)

        pub_resp = self.client.get("/org/adnu-robotics")
        self.assertEqual(pub_resp.status_code, 200)
        self.assertIn(b"Robotics Expo", pub_resp.data)
        self.assertNotIn(b"Robotics Unapproved Post", pub_resp.data)
        self.assertEqual(PageView.query.filter_by(org_id=approved_org.id).count(), 1)

    def test_announcement_approval_and_resubmission_workflow(self):
        ok, mod = AuthService.create_moderator("Mod", "annmod@adnu.edu.ph", "modpass")
        self.assertTrue(ok)
        AuthService.register("Org Admin", "org@gbox.adnu.edu.ph", "orgpass", "org_admin")
        AuthService.register("Student", "stud@gbox.adnu.edu.ph", "studpass", "student")

        org_user = User.query.filter_by(email="org@gbox.adnu.edu.ph").first()
        org = Organization(
            user_id=org_user.user_id,
            name="Gaming Guild",
            slug="gaming-guild",
            category="extra-curricular",
            status=Organization.STATUS_APPROVED,
            reviewed_by=mod.user_id,
        )
        db.session.add(org)
        db.session.commit()

        self._login("org@gbox.adnu.edu.ph", "orgpass")
        create_resp = self.client.post(
            "/dashboard/announcements/create",
            data={"title": "Campus Tournament", "content": "Join our tournament this Friday!"},
            follow_redirects=True,
        )
        self.assertEqual(create_resp.status_code, 200)
        self.assertIn(b"Pending Approval", create_resp.data)

        ann = Announcement.query.filter_by(org_id=org.id, title="Campus Tournament").first()
        self.assertIsNotNone(ann)
        self.assertEqual(ann.status, Announcement.STATUS_PENDING)

        non_mod_approve = self.client.post(
            f"/moderation/announcements/{ann.id}/approve",
            follow_redirects=False,
        )
        self.assertEqual(non_mod_approve.status_code, 302)
        db.session.refresh(ann)
        self.assertEqual(ann.status, Announcement.STATUS_PENDING)

        self._logout()
        self._login("stud@gbox.adnu.edu.ph", "studpass")
        self.assertNotIn(b"Campus Tournament", self.client.get("/").data)
        self.assertNotIn(b"Campus Tournament", self.client.get("/org/gaming-guild").data)

        self._logout()
        self._login("annmod@adnu.edu.ph", "modpass")
        mod_page = self.client.get("/moderation/?section=announcements")
        self.assertEqual(mod_page.status_code, 200)
        self.assertIn(b"Campus Tournament", mod_page.data)

        empty_reject = self.client.post(
            f"/moderation/announcements/{ann.id}/reject",
            data={"remarks": "   "},
            follow_redirects=True,
        )
        self.assertEqual(empty_reject.status_code, 200)
        db.session.refresh(ann)
        self.assertEqual(ann.status, Announcement.STATUS_PENDING)

        reject_resp = self.client.post(
            f"/moderation/announcements/{ann.id}/reject",
            data={"remarks": "Please include venue and time details."},
            follow_redirects=True,
        )
        self.assertEqual(reject_resp.status_code, 200)
        db.session.refresh(ann)
        self.assertEqual(ann.status, Announcement.STATUS_REJECTED)
        self.assertEqual(ann.review_remarks, "Please include venue and time details.")
        self.assertEqual(ann.reviewed_by, mod.user_id)

        self._logout()
        self._login("org@gbox.adnu.edu.ph", "orgpass")
        org_ann_page = self.client.get("/dashboard/announcements")
        self.assertIn(b"Rejected", org_ann_page.data)
        self.assertIn(b"Please include venue and time details.", org_ann_page.data)

        resubmit_resp = self.client.post(
            f"/dashboard/announcements/{ann.id}/resubmit",
            data={
                "title": "Campus Tournament 2026",
                "content": "Join our tournament this Friday at 3 PM in Kostka Hall!",
            },
            follow_redirects=True,
        )
        self.assertEqual(resubmit_resp.status_code, 200)
        db.session.refresh(ann)
        self.assertEqual(ann.status, Announcement.STATUS_PENDING)
        self.assertEqual(ann.title, "Campus Tournament 2026")
        self.assertIsNone(ann.review_remarks)

        self._logout()
        self._login("annmod@adnu.edu.ph", "modpass")
        approve_resp = self.client.post(
            f"/moderation/announcements/{ann.id}/approve",
            data={"remarks": "Venue verified."},
            follow_redirects=True,
        )
        self.assertEqual(approve_resp.status_code, 200)
        db.session.refresh(ann)
        self.assertEqual(ann.status, Announcement.STATUS_APPROVED)
        self.assertEqual(ann.reviewed_by, mod.user_id)
        self.assertIsNotNone(ann.reviewed_at)

        self._logout()
        self._login("stud@gbox.adnu.edu.ph", "studpass")
        self.assertIn(b"Campus Tournament 2026", self.client.get("/").data)
        self.assertIn(b"Campus Tournament 2026", self.client.get("/org/gaming-guild").data)


if __name__ == "__main__":
    unittest.main()
