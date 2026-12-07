import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [("students", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="ActivityTemplate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("subject", models.CharField(choices=[("math", "Math"), ("efl", "EFL")], max_length=4)),
                ("name", models.CharField(max_length=150)),
                ("display_order", models.PositiveSmallIntegerField()),
                ("is_conditional", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={"ordering": ["subject", "display_order"]},
        ),
        migrations.CreateModel(
            name="ClassSession",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("subject", models.CharField(choices=[("math", "Math"), ("efl", "EFL")], max_length=4)),
                ("class_date", models.DateField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "student",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, related_name="sessions", to="students.student"
                    ),
                ),
            ],
            options={"ordering": ["-class_date"]},
        ),
        migrations.CreateModel(
            name="SessionActivity",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("activity_name_snapshot", models.CharField(max_length=200)),
                (
                    "status",
                    models.CharField(
                        choices=[("completed", "Completed"), ("missed", "Missed"), ("not_applicable", "N/A")],
                        max_length=14,
                    ),
                ),
                (
                    "activity_template",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="session_activities",
                        to="tracking.activitytemplate",
                    ),
                ),
                (
                    "class_session",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="activities",
                        to="tracking.classsession",
                    ),
                ),
            ],
        ),
        migrations.AddConstraint(
            model_name="classsession",
            constraint=models.UniqueConstraint(
                fields=("student", "subject", "class_date"), name="unique_session_per_student_subject_date"
            ),
        ),
        migrations.AddConstraint(
            model_name="sessionactivity",
            constraint=models.UniqueConstraint(
                fields=("class_session", "activity_template"), name="unique_activity_per_session"
            ),
        ),
    ]
