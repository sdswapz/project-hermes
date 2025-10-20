# Generated migration for Finding model - PIONEER export tracking
# Integration Fix #2: Pioneer Integration

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('integrations', '0002_alter_integrationprovider_type'),
    ]

    operations = [
        # Add PIONEER export tracking fields
        migrations.AddField(
            model_name='finding',
            name='exported_to_pioneer',
            field=models.BooleanField(
                default=False,
                db_index=True,
                help_text='Whether this finding has been exported to PIONEER'
            ),
        ),
        migrations.AddField(
            model_name='finding',
            name='exported_at',
            field=models.DateTimeField(
                null=True,
                blank=True,
                help_text='When this finding was exported to PIONEER'
            ),
        ),
        migrations.AddField(
            model_name='finding',
            name='pioneer_batch_id',
            field=models.CharField(
                max_length=255,
                blank=True,
                help_text='PIONEER batch ID for traceability'
            ),
        ),
        
        # Add composite index for export queries
        migrations.AddIndex(
            model_name='finding',
            index=models.Index(
                fields=['connector', 'exported_to_pioneer'],
                name='idx_pending_export'
            ),
        ),
    ]

