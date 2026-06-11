from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0003_project_favorited_by"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="project",
            name="skills",
        ),
        migrations.DeleteModel(
            name="Skill",
        ),
    ]
