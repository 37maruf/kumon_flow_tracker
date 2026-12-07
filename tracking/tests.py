from datetime import date

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from students.models import Student

from .models import ActivityTemplate, ClassSession
from .scoring import build_score, score_statuses


class ScoringTests(TestCase):
    def test_na_is_ignored(self):
        s = score_statuses(["completed"] * 8 + ["missed"] + ["not_applicable"])
        self.assertEqual((s["completed"], s["applicable"], s["na"]), (8, 9, 1))
        self.assertEqual(s["pct"], 88.9)
        self.assertIn("8 / 9 activities", s["label"])

    def test_all_na_has_no_percentage(self):
        self.assertIsNone(build_score(0, 0, 3)["pct"])


class TrackingFlowTests(TestCase):
    def setUp(self):
        call_command("seed_activities", verbosity=0)
        self.both = Student.objects.create(full_name="Ayman Sadik", level="4A", enrolled_subjects="both")
        self.math = Student.objects.create(full_name="Nabila Rahman", level="3A", enrolled_subjects="math")

    def test_templates_seeded(self):
        self.assertEqual(ActivityTemplate.objects.filter(subject="math").count(), 11)
        self.assertEqual(ActivityTemplate.objects.filter(subject="efl").count(), 11)
        step4 = ActivityTemplate.objects.get(subject="math", display_order=4)
        self.assertFalse(step4.is_conditional)

    def test_search_partial_case_insensitive(self):
        for q in ("ayman", "SADIK", "man sa"):
            r = self.client.get(reverse("student_find"), {"q": q})
            self.assertContains(r, "Ayman Sadik")

    def test_save_math_and_efl_same_date_and_duplicate_protection(self):
        day = "2026-12-01"
        for subject in ("math", "efl"):
            url = f"{reverse('track', args=[self.both.pk])}?subject={subject}&date={day}"
            self.client.post(url, {"subject": subject, "date": day})
        self.assertEqual(ClassSession.objects.filter(student=self.both).count(), 2)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ClassSession.objects.create(student=self.both, subject="math", class_date=date(2026, 12, 1))

    def test_conditional_na_only_when_chosen(self):
        t3 = ActivityTemplate.objects.get(subject="math", display_order=3)
        day = "2026-12-02"
        url = reverse("track", args=[self.math.pk])
        self.client.post(url, {"date": day, f"mode_{t3.id}": "na"})
        s = ClassSession.objects.get(student=self.math)
        self.assertEqual(s.activities.get(activity_template=t3).status, "not_applicable")
        self.client.post(url, {"date": day, f"mode_{t3.id}": "required"})  # unchecked, required
        self.assertEqual(s.activities.get(activity_template=t3).status, "missed")

    def test_math_only_student_cannot_save_efl(self):
        url = f"{reverse('track', args=[self.math.pk])}?subject=efl&date=2026-12-03"
        self.client.post(url, {"subject": "efl", "date": "2026-12-03"})
        self.assertFalse(ClassSession.objects.filter(student=self.math, subject="efl").exists())

    def test_reports_render(self):
        day = "2026-12-01"
        self.client.post(
            f"{reverse('track', args=[self.math.pk])}", {"date": day}
        )
        for rtype in ("daily", "weekly", "monthly", "missed"):
            r = self.client.get(reverse("report", args=[self.math.pk]), {"type": rtype, "date": day})
            self.assertEqual(r.status_code, 200)
        r = self.client.get(reverse("export_csv"))
        self.assertEqual(r.status_code, 200)


class NavigationTests(TestCase):
    def setUp(self):
        self.both = Student.objects.create(full_name="Ayman Sadik", level="4A", enrolled_subjects="both")
        self.math = Student.objects.create(full_name="Nabila Rahman", level="3A", enrolled_subjects="math")

    def test_home_has_centre_name_and_nav(self):
        r = self.client.get(reverse("home"))
        self.assertContains(r, "BRAC Kumon Baridhara J Block")
        for label in ("How it works", "Add student", "Track student", "Student report"):
            self.assertContains(r, label)

    def test_track_search_links_straight_to_tracker(self):
        r = self.client.get(reverse("student_find"), {"go": "track"})
        self.assertContains(r, reverse("track", args=[self.math.pk]))
        self.assertContains(r, reverse("student_profile", args=[self.both.pk]))  # both-subject: pick Math or EFL

    def test_report_search_links_straight_to_report(self):
        r = self.client.get(reverse("student_find"), {"go": "report"})
        self.assertContains(r, reverse("report", args=[self.math.pk]))


class NewDateAndSavedTests(TestCase):
    def setUp(self):
        from django.utils import timezone

        call_command("seed_activities", verbosity=0)
        self.student = Student.objects.create(full_name="Nabila Rahman", level="3A", enrolled_subjects="math")
        self.today = timezone.localdate()

    def test_default_date_skips_days_already_recorded(self):
        from datetime import timedelta

        from .dates import next_track_date

        self.assertEqual(next_track_date(self.student, "math"), self.today)
        ClassSession.objects.create(student=self.student, subject="math", class_date=self.today)
        self.assertEqual(next_track_date(self.student, "math"), self.today + timedelta(days=1))

    def test_save_shows_success_page_with_back_to_list(self):
        url = reverse("track", args=[self.student.pk])
        r = self.client.post(url, {"subject": "math", "date": "2026-12-05"}, follow=True)
        self.assertContains(r, "Tracked successfully")
        self.assertContains(r, "Back to student list")
        self.assertContains(r, reverse("student_find") + "?go=track")
