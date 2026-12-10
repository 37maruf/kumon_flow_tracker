from datetime import date, timedelta

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from students.models import Student

from .dates import next_track_date
from .flows import FLOW, UNIVERSAL_FLOW
from .models import ActivityTemplate, ClassSession, SessionActivity
from .scoring import build_score, score_statuses

EXPECTED_NAMES = [
    "Folder Collection",
    "Homework Submission",
    "Homework Correction & Correction Box Submission",
    "Classwork Completion & Inbox Submission",
    "ORC Giving",
    "Audio Device Collection",
    "Supplementary Activity",
    "Outbox Collection",
    "Recording",
    "Correction & Correction Box Submission",
    "Tools Keeping",
    "Dispatch & Homework Collection",
    "Folder Submission",
]
REQUIRED_STEPS = {3, 5, 6, 10}


class ScoringTests(TestCase):
    def test_na_is_ignored(self):
        s = score_statuses(["completed"] * 8 + ["missed"] + ["not_applicable"])
        self.assertEqual((s["completed"], s["applicable"], s["na"]), (8, 9, 1))
        self.assertEqual(s["pct"], 88.9)
        self.assertIn("8 / 9 activities", s["label"])

    def test_all_na_has_no_percentage(self):
        self.assertIsNone(build_score(0, 0, 3)["pct"])


class FlowTemplateTests(TestCase):
    def test_flow_definition(self):
        self.assertEqual([n for n, _ in UNIVERSAL_FLOW], EXPECTED_NAMES)
        self.assertEqual({i for i, (_, c) in enumerate(UNIVERSAL_FLOW, 1) if c}, REQUIRED_STEPS)

    def test_seeded_by_migration_and_command(self):
        # The data migration already created them in the test DB; the command is idempotent.
        call_command("seed_activities", verbosity=0)
        call_command("seed_activities", verbosity=0)
        ts = list(ActivityTemplate.objects.filter(subject=FLOW, is_active=True).order_by("display_order"))
        self.assertEqual([t.name for t in ts], EXPECTED_NAMES)
        self.assertEqual({t.display_order for t in ts if t.is_conditional}, REQUIRED_STEPS)

    def test_tracker_creates_templates_if_missing(self):
        ActivityTemplate.objects.filter(subject=FLOW).delete()
        st = Student.objects.create(full_name="Fresh Deploy")
        r = self.client.get(reverse("track", args=[st.pk]))
        self.assertContains(r, "ORC Giving")
        self.assertEqual(ActivityTemplate.objects.filter(subject=FLOW).count(), 13)


class StudentFormTests(TestCase):
    def test_add_student_with_name_only(self):
        r = self.client.get(reverse("student_add"))
        self.assertNotContains(r, "Level")
        self.assertNotContains(r, "Subject")
        r = self.client.post(reverse("student_add"), {"full_name": "  Ayman   Sadik "})
        st = Student.objects.get()
        self.assertEqual(st.full_name, "Ayman Sadik")
        self.assertRedirects(r, reverse("student_profile", args=[st.pk]))

    def test_name_required(self):
        r = self.client.post(reverse("student_add"), {"full_name": ""})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Student.objects.exists())

    def test_edit_keeps_old_level_data(self):
        st = Student.objects.create(full_name="Old Student", level="4A", enrolled_subjects="both")
        self.client.post(reverse("student_edit", args=[st.pk]), {"full_name": "Old Student Renamed"})
        st.refresh_from_db()
        self.assertEqual((st.full_name, st.level, st.enrolled_subjects), ("Old Student Renamed", "4A", "both"))


class TrackingFlowTests(TestCase):
    def setUp(self):
        self.old = Student.objects.create(full_name="Ayman Sadik", level="4A", enrolled_subjects="both")
        self.new = Student.objects.create(full_name="Nabila Rahman")

    def test_search_partial_case_insensitive(self):
        for q in ("ayman", "SADIK", "man sa"):
            r = self.client.get(reverse("student_find"), {"q": q})
            self.assertContains(r, "Ayman Sadik")

    def test_one_session_per_student_per_date(self):
        day = "2026-12-01"
        url = reverse("track", args=[self.old.pk])
        # Old links with ?subject=math/efl still work and both save to the one universal record.
        self.client.post(f"{url}?subject=math&date={day}", {"subject": "math", "date": day})
        self.client.post(f"{url}?subject=efl&date={day}", {"subject": "efl", "date": day})
        self.assertEqual(ClassSession.objects.filter(student=self.old).count(), 1)
        s = ClassSession.objects.get(student=self.old)
        self.assertEqual(s.subject, FLOW)
        self.assertEqual(s.activities.count(), 13)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ClassSession.objects.create(student=self.old, subject=FLOW, class_date=date(2026, 12, 1))

    def test_conditional_na_only_when_chosen(self):
        t5 = ActivityTemplate.objects.get(subject=FLOW, display_order=5)  # ORC Giving
        day = "2026-12-02"
        url = reverse("track", args=[self.new.pk])
        self.client.post(url, {"date": day, f"mode_{t5.id}": "na"})
        s = ClassSession.objects.get(student=self.new)
        self.assertEqual(s.activities.get(activity_template=t5).status, "not_applicable")
        self.client.post(url, {"date": day, f"mode_{t5.id}": "required"})  # unchecked, required
        self.assertEqual(s.activities.get(activity_template=t5).status, "missed")

    def test_normal_step_cannot_be_na(self):
        t1 = ActivityTemplate.objects.get(subject=FLOW, display_order=1)
        self.client.post(reverse("track", args=[self.new.pk]), {"date": "2026-12-02", f"mode_{t1.id}": "na"})
        s = ClassSession.objects.get(student=self.new)
        self.assertEqual(s.activities.get(activity_template=t1).status, "missed")

    def test_reports_render(self):
        day = "2026-12-01"
        self.client.post(reverse("track", args=[self.new.pk]), {"date": day})
        for rtype in ("daily", "weekly", "monthly", "missed"):
            r = self.client.get(reverse("report", args=[self.new.pk]), {"type": rtype, "date": day})
            self.assertEqual(r.status_code, 200)
        r = self.client.get(reverse("export_csv"))
        self.assertEqual(r.status_code, 200)


class LegacyDataTests(TestCase):
    """Records saved under Math/EFL before v1.2 must keep working."""

    def setUp(self):
        self.st = Student.objects.create(full_name="Old Both", level="4A", enrolled_subjects="both")
        self.math_t = ActivityTemplate.objects.create(subject="math", name="Folder Collection", display_order=1)
        self.sess = ClassSession.objects.create(student=self.st, subject="math", class_date=date(2026, 11, 3))
        SessionActivity.objects.create(
            class_session=self.sess, activity_template=self.math_t, activity_name_snapshot="Folder Collection",
            status="completed",
        )

    def test_pages_render_for_old_student(self):
        for name in ("student_profile", "track", "report", "student_edit"):
            r = self.client.get(reverse(name, args=[self.st.pk]))
            self.assertEqual(r.status_code, 200, name)
        for go in ("", "track", "report"):
            self.assertEqual(self.client.get(reverse("student_find"), {"go": go}).status_code, 200)

    def test_old_records_viewable_in_report(self):
        url = reverse("report", args=[self.st.pk])
        r = self.client.get(url)
        self.assertContains(r, "Math (old)")
        for rtype in ("daily", "weekly", "monthly", "missed"):
            r = self.client.get(url, {"subject": "math", "type": rtype, "date": "2026-11-03"})
            self.assertEqual(r.status_code, 200)
        r = self.client.get(url, {"subject": "math", "type": "daily", "date": "2026-11-03"})
        self.assertContains(r, "View only")
        self.assertNotContains(r, "Edit this record")

    def test_new_student_has_no_legacy_toggle(self):
        st = Student.objects.create(full_name="Brand New")
        r = self.client.get(reverse("report", args=[st.pk]))
        self.assertNotContains(r, "Math (old)")

    def test_csv_includes_old_and_new(self):
        self.client.post(reverse("track", args=[self.st.pk]), {"date": "2026-12-01"})
        r = self.client.get(reverse("export_csv"), {"student": self.st.pk})
        body = r.content.decode()
        self.assertIn(",math,2026-11-03,", body)
        self.assertIn(",flow,2026-12-01,", body)


class NavigationTests(TestCase):
    def setUp(self):
        self.a = Student.objects.create(full_name="Ayman Sadik")
        self.b = Student.objects.create(full_name="Nabila Rahman")

    def test_home_has_centre_name_and_nav(self):
        r = self.client.get(reverse("home"))
        self.assertContains(r, "BRAC Kumon Baridhara J Block")
        for label in ("How it works", "Add student", "Track student", "Student report"):
            self.assertContains(r, label)

    def test_track_search_links_straight_to_tracker(self):
        r = self.client.get(reverse("student_find"), {"go": "track"})
        self.assertContains(r, reverse("track", args=[self.a.pk]))
        self.assertContains(r, reverse("track", args=[self.b.pk]))

    def test_report_search_links_straight_to_report(self):
        r = self.client.get(reverse("student_find"), {"go": "report"})
        self.assertContains(r, reverse("report", args=[self.b.pk]))


class NewDateAndSavedTests(TestCase):
    def setUp(self):
        self.student = Student.objects.create(full_name="Nabila Rahman")
        self.today = timezone.localdate()

    def test_default_date_skips_days_already_recorded(self):
        self.assertEqual(next_track_date(self.student, FLOW), self.today)
        ClassSession.objects.create(student=self.student, subject=FLOW, class_date=self.today)
        self.assertEqual(next_track_date(self.student, FLOW), self.today + timedelta(days=1))

    def test_save_shows_success_page_with_back_to_list(self):
        url = reverse("track", args=[self.student.pk])
        r = self.client.post(url, {"date": "2026-12-05"}, follow=True)
        self.assertContains(r, "Tracked successfully")
        self.assertContains(r, "Back to student list")
        self.assertContains(r, reverse("student_find") + "?go=track")
