from django.db import migrations, models

SUBJECTS = [("flow", "Kumon flow"), ("math", "Math (old)"), ("efl", "EFL (old)")]


def create_flow_templates(apps, schema_editor):
    from tracking.flows import sync_templates

    sync_templates(apps.get_model("tracking", "ActivityTemplate"))


class Migration(migrations.Migration):
    """v1.2: one universal flow per student. Choices only (no column change) + seed the 13 steps.

    Old Math/EFL templates and sessions are left untouched.
    """

    dependencies = [("tracking", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="activitytemplate",
            name="subject",
            field=models.CharField(choices=SUBJECTS, default="flow", max_length=4),
        ),
        migrations.AlterField(
            model_name="classsession",
            name="subject",
            field=models.CharField(choices=SUBJECTS, default="flow", max_length=4),
        ),
        migrations.RunPython(create_flow_templates, migrations.RunPython.noop),
    ]
