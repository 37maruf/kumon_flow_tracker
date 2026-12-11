import csv
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from students.models import Student

NAME_HEADER = re.compile(r"\bname\b", re.I)


def _clean(value):
    if value is None:
        return ""
    return " ".join(str(value).split())


def read_rows(path, sheet=None):
    """Return the file as a list of rows (lists of cell values)."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as f:
            return [row for row in csv.reader(f)]
    if suffix in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            raise CommandError("Reading Excel needs openpyxl. Run: pip install openpyxl")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        if sheet and sheet not in wb.sheetnames:
            raise CommandError(f"Sheet '{sheet}' not found. Sheets: {', '.join(wb.sheetnames)}")
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        return rows
    raise CommandError("Use an .xlsx, .xlsm or .csv file. (Old .xls: open it in Excel and Save As .xlsx.)")


def find_names(rows, column=None):
    """Pick the name column: --column (letter or header text), else a header containing 'name', else column A."""
    header_row, col = None, None
    if column:
        if re.fullmatch(r"[A-Za-z]{1,2}", column):
            col = 0
            for ch in column.upper():
                col = col * 26 + (ord(ch) - 64)
            col -= 1
            for i, row in enumerate(rows[:10]):  # header row = a cell in that column containing "name"
                if col < len(row) and NAME_HEADER.search(_clean(row[col])):
                    header_row = i
                    break
        else:
            for i, row in enumerate(rows[:10]):
                for j, cell in enumerate(row):
                    if _clean(cell).lower() == column.strip().lower():
                        header_row, col = i, j
                        break
                if col is not None:
                    break
            if col is None:
                raise CommandError(f"No header called '{column}' in the first 10 rows.")
    else:
        for i, row in enumerate(rows[:10]):
            for j, cell in enumerate(row):
                if NAME_HEADER.search(_clean(cell)):
                    header_row, col = i, j
                    break
            if col is not None:
                break
        if col is None:
            col = 0  # no header: names are in column A

    names = []
    for i, row in enumerate(rows):
        if header_row is not None and i <= header_row:
            continue
        value = _clean(row[col]) if col < len(row) else ""
        if not value or re.fullmatch(r"[\d.\-/ ]+", value):  # skip blanks and number-only cells (serials, dates)
            continue
        names.append(value)
    return names, header_row, col


class Command(BaseCommand):
    help = (
        "Add students by name from an Excel (.xlsx) or CSV file. Skips blanks, duplicates in the file, and "
        "names already on the site. Shows a preview; add --yes to actually add."
    )

    def add_arguments(self, parser):
        parser.add_argument("file", help="Path to the .xlsx or .csv file")
        parser.add_argument("--column", help="Name column: a letter (e.g. B) or its header text (e.g. 'Student Name')")
        parser.add_argument("--sheet", help="Sheet name (default: first sheet)")
        parser.add_argument("--yes", action="store_true", help="Really add (otherwise preview only).")

    def handle(self, *args, **options):
        path = Path(options["file"]).expanduser()
        if not path.exists():
            raise CommandError(f"File not found: {path}")

        rows = read_rows(path, options.get("sheet"))
        names, header_row, col = find_names(rows, options.get("column"))
        col_letter = chr(65 + col) if col < 26 else f"#{col + 1}"
        where = f"column {col_letter}" + (f", header in row {header_row + 1}" if header_row is not None else ", no header")
        self.stdout.write(f"Reading names from {where}.")

        existing = {n.lower() for n in Student.objects.filter(is_active=True).values_list("full_name", flat=True)}
        to_add, seen, dup_file, dup_site = [], set(), [], []
        for n in names:
            key = n.lower()
            if key in seen:
                dup_file.append(n)
            elif key in existing:
                dup_site.append(n)
            else:
                to_add.append(n)
            seen.add(key)

        self.stdout.write(f"\nWill add {len(to_add)} student(s):")
        for i, n in enumerate(to_add, 1):
            self.stdout.write(f"  {i:>3}. {n}")
        if dup_site:
            self.stdout.write(f"\nSkipped, already on the site ({len(dup_site)}): {', '.join(dup_site)}")
        if dup_file:
            self.stdout.write(f"Skipped, repeated in the file ({len(dup_file)}): {', '.join(dup_file)}")

        if not to_add:
            self.stdout.write(self.style.SUCCESS("\nNothing new to add."))
            return
        if not options["yes"]:
            self.stdout.write(self.style.WARNING("\nPreview only. Nothing added. Re-run with --yes to add them."))
            return

        with transaction.atomic():
            Student.objects.bulk_create([Student(full_name=n) for n in to_add])
        self.stdout.write(self.style.SUCCESS(f"\nAdded {len(to_add)} student(s)."))
