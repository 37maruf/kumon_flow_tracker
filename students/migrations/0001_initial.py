from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Student",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("full_name", models.CharField(max_length=150)),
                ("level", models.CharField(max_length=30)),
                (
                    "enrolled_subjects",
                    models.CharField(choices=[("math", "Math"), ("efl", "EFL"), ("both", "Both")], max_length=4),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={"ordering": ["full_name"]},
        ),
    ]
