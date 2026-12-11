import csv
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from students.models import Student
from tracking.models import ClassSession


def run(*args):
    out = StringIO()
    call_command(*args, stdout=out)
    return out.getvalue()


class RemoveDemoStudentsTests(TestCase):
    def setUp(self):
        call_command("seed_demo", stdout=StringIO())
        self.real = Student.objects.create(full_name="Real Student")

    def test_preview_deletes_nothing(self):
        out = run("remove_demo_students")
        self.assertIn("Demo students found: 8", out)
        self.assertIn("Preview only", out)
        self.assertEqual(Student.objects.count(), 9)

    def test_yes_deletes_only_demo_students_and_their_sessions(self):
        self.assertTrue(ClassSession.objects.exists())
        run("remove_demo_students", "--yes")
        self.assertEqual(list(Student.objects.values_list("full_name", flat=True)), ["Real Student"])
        self.assertFalse(ClassSession.objects.exists())
        self.assertIn("No demo students found", run("remove_demo_students", "--yes"))


class ImportStudentsTests(TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def xlsx(self, rows, name="s.xlsx"):
        import openpyxl

        wb = openpyxl.Workbook()
        for r in rows:
            wb.active.append(r)
        p = self.dir / name
        wb.save(p)
        return str(p)

    def test_header_detected_and_preview_adds_nothing(self):
        f = self.xlsx([["SL", "Student Name", "Level"], [1, "Ayman Sadik", "4A"], [2, "Nabila Rahman", "3A"]])
        out = run("import_students", f)
        self.assertIn("column B", out)
        self.assertIn("Ayman Sadik", out)
        self.assertFalse(Student.objects.exists())

    def test_yes_adds_cleans_and_skips_duplicates(self):
        Student.objects.create(full_name="Ayman Sadik")
        f = self.xlsx(
            [["Name"], ["  ayman   sadik "], ["Nabila  Rahman"], [None], ["nabila rahman"], ["12"], ["Tahsin Ahmed"]]
        )
        out = run("import_students", f, "--yes")
        self.assertIn("Added 2 student(s)", out)
        self.assertIn("already on the site (1)", out)
        self.assertIn("repeated in the file (1)", out)
        names = sorted(Student.objects.values_list("full_name", flat=True))
        self.assertEqual(names, ["Ayman Sadik", "Nabila Rahman", "Tahsin Ahmed"])
        self.assertIn("Nothing new to add", run("import_students", f, "--yes"))  # safe to re-run

    def test_no_header_uses_column_a(self):
        f = self.xlsx([["Ayman Sadik"], ["Nabila Rahman"]])
        run("import_students", f, "--yes")
        self.assertEqual(Student.objects.count(), 2)

    def test_column_option_and_csv(self):
        p = self.dir / "s.csv"
        with p.open("w", newline="") as fh:
            csv.writer(fh).writerows([["ID", "Full Name"], ["1", "Sadia Khan"], ["2", "Zayan Hossain"]])
        run("import_students", str(p), "--column", "B", "--yes")
        self.assertEqual(Student.objects.count(), 2)
        with self.assertRaises(CommandError):
            run("import_students", str(p), "--column", "Nope")

    def test_bad_file(self):
        with self.assertRaises(CommandError):
            run("import_students", str(self.dir / "missing.xlsx"))
