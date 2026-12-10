from django.db import models

from tracking.flows import FLOW, SUBJECT_LABELS  # noqa: F401  (SUBJECT_LABELS re-exported for views)


class Student(models.Model):
    """v1.2: only the name is entered. Every student follows the one universal Kumon flow.

    `level` and `enrolled_subjects` are kept (blank) so old rows and the database stay untouched.
    """

    MATH = "math"
    EFL = "efl"
    BOTH = "both"
    SUBJECT_CHOICES = [(MATH, "Math"), (EFL, "EFL"), (BOTH, "Both")]

    full_name = models.CharField(max_length=150)
    level = models.CharField(max_length=30, blank=True, default="")
    enrolled_subjects = models.CharField(max_length=4, choices=SUBJECT_CHOICES, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name

    def subject_list(self):
        """Subjects that can be tracked: always just the universal flow."""
        return [FLOW]

    @property
    def is_both(self):
        return False
