from django.core.management.base import BaseCommand

from tracking.flows import FLOWS
from tracking.models import ActivityTemplate


class Command(BaseCommand):
    help = "Create/update the Math and EFL activity templates from tracking/flows.py (safe to re-run)."

    def handle(self, *args, **options):
        for subject, flow in FLOWS.items():
            for order, (name, conditional) in enumerate(flow, start=1):
                ActivityTemplate.objects.update_or_create(
                    subject=subject,
                    display_order=order,
                    defaults={"name": name, "is_conditional": conditional, "is_active": True},
                )
        self.stdout.write(self.style.SUCCESS("Activity templates are up to date."))
