from django.db import models

SUBJECT_LABELS = {"math": "Math", "efl": "EFL"}


class Student(models.Model):
    MATH = "math"
    EFL = "efl"
    BOTH = "both"
    SUBJECT_CHOICES = [(MATH, "Math"), (EFL, "EFL"), (BOTH, "Both")]

    full_name = models.CharField(max_length=150)
    level = models.CharField(max_length=30)
    enrolled_subjects = models.CharField(max_length=4, choices=SUBJECT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.level})"

    def subject_list(self):
        """Enrolled subjects as a list: ['math'], ['efl'] or ['math', 'efl']."""
        if self.enrolled_subjects == self.BOTH:
            return [self.MATH, self.EFL]
        return [self.enrolled_subjects]

    @property
    def is_both(self):
        return self.enrolled_subjects == self.BOTH
