import django.utils.timezone
from django.db import migrations, models


def approve_existing_companies(apps, schema_editor):
    """Companies registered before the approval workflow existed keep working."""
    Company = apps.get_model('jobapp', 'Company')
    Company.objects.update(
        status='approved',
        reviewed_at=django.utils.timezone.now()
    )


class Migration(migrations.Migration):

    dependencies = [
        ('jobapp', '0006_companyprofile'),
    ]

    operations = [
        migrations.AddField(
            model_name='company',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending approval'),
                    ('approved', 'Approved'),
                    ('rejected', 'Rejected'),
                ],
                db_index=True,
                default='pending',
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='company',
            name='reviewed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='job',
            name='created_at',
            field=models.DateTimeField(
                db_index=True,
                default=django.utils.timezone.now,
            ),
        ),
        migrations.RunPython(
            approve_existing_companies,
            migrations.RunPython.noop,
        ),
    ]
