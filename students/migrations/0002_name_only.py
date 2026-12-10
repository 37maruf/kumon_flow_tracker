from django.db import migrations, models


class Migration(migrations.Migration):
    """v1.2: level and subject are no longer asked for. Columns stay; they just become optional."""

    dependencies = [("students", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="student",
            name="level",
            field=models.CharField(blank=True, default="", max_length=30),
        ),
        migrations.AlterField(
            model_name="student",
            name="enrolled_subjects",
            field=models.CharField(
                blank=True,
                choices=[("math", "Math"), ("efl", "EFL"), ("both", "Both")],
                default="",
                max_length=4,
            ),
        ),
    ]
