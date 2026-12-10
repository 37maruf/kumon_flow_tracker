from django.core.management.base import BaseCommand

from tracking.flows import sync_templates


class Command(BaseCommand):
    help = "Create/update the universal Kumon flow activity templates from tracking/flows.py (safe to re-run)."

    def handle(self, *args, **options):
        sync_templates()
        self.stdout.write(self.style.SUCCESS("Activity templates are up to date."))
