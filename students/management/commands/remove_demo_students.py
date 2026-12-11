from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Count

from students.management.commands.seed_demo import DEMO_STUDENTS
from students.models import Student


class Command(BaseCommand):
    help = (
        "Delete the 8 demo students created by seed_demo (and all their sessions). "
        "Shows what would be deleted; add --yes to actually delete."
    )

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="Really delete (otherwise preview only).")

    def handle(self, *args, **options):
        names = [row[0] for row in DEMO_STUDENTS]
        qs = Student.objects.filter(full_name__in=names).annotate(n_sessions=Count("sessions")).order_by("full_name")
        found = list(qs)
        if not found:
            self.stdout.write(self.style.SUCCESS("No demo students found. Nothing to delete."))
            return

        self.stdout.write(f"Demo students found: {len(found)}")
        for s in found:
            self.stdout.write(
                f"  #{s.pk:<5} {s.full_name:<20} sessions: {s.n_sessions:<4} added: {s.created_at:%Y-%m-%d}"
            )
        self.stdout.write(
            "Check this list: if a REAL student has one of these names, stop and delete the demo one by hand."
        )

        if not options["yes"]:
            self.stdout.write(self.style.WARNING("Preview only. Nothing deleted. Re-run with --yes to delete."))
            return

        with transaction.atomic():
            deleted, detail = Student.objects.filter(pk__in=[s.pk for s in found]).delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {len(found)} demo students ({deleted} rows incl. sessions)."))
