from datetime import timedelta

from django.utils import timezone

from .models import ClassSession


def next_track_date(student, subject):
    """Default date for a new tracking record.

    Today if that day has no saved record for this student and subject, otherwise the next day
    (after today) that has none. Existing records can still be opened by choosing their date.
    """
    day = timezone.localdate()
    taken = set(
        ClassSession.objects.filter(student=student, subject=subject, class_date__gte=day).values_list(
            "class_date", flat=True
        )
    )
    while day in taken:
        day += timedelta(days=1)
    return day
