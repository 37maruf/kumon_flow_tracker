from django.db import models

from students.models import Student


class ActivityTemplate(models.Model):
    SUBJECT_CHOICES = [("math", "Math"), ("efl", "EFL")]

    subject = models.CharField(max_length=4, choices=SUBJECT_CHOICES)
    name = models.CharField(max_length=150)
    display_order = models.PositiveSmallIntegerField()
    is_conditional = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["subject", "display_order"]

    def __str__(self):
        return f"{self.get_subject_display()} {self.display_order}. {self.name}"


class ClassSession(models.Model):
    """One class record: one student + one subject + one date."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="sessions")
    subject = models.CharField(max_length=4, choices=ActivityTemplate.SUBJECT_CHOICES)
    class_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-class_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "subject", "class_date"], name="unique_session_per_student_subject_date"
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} {self.subject} {self.class_date}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.subject not in self.student.subject_list():
            raise ValidationError("This student is not enrolled in that subject.")


class SessionActivity(models.Model):
    COMPLETED = "completed"
    MISSED = "missed"
    NOT_APPLICABLE = "not_applicable"
    STATUS_CHOICES = [(COMPLETED, "Completed"), (MISSED, "Missed"), (NOT_APPLICABLE, "N/A")]

    class_session = models.ForeignKey(ClassSession, on_delete=models.CASCADE, related_name="activities")
    activity_template = models.ForeignKey(
        ActivityTemplate, on_delete=models.PROTECT, related_name="session_activities"
    )
    activity_name_snapshot = models.CharField(max_length=200)
    status = models.CharField(max_length=14, choices=STATUS_CHOICES)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["class_session", "activity_template"], name="unique_activity_per_session"
            )
        ]

    def __str__(self):
        return f"{self.activity_name_snapshot}: {self.status}"
