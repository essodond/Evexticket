from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('payments', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='WebhookEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('provider', models.CharField(default='qospay', max_length=32)),
                ('event_id', models.CharField(max_length=128)),
                ('payload_hash', models.CharField(max_length=64)),
                ('provider_timestamp', models.DateTimeField()),
                ('status', models.CharField(choices=[('processing', 'En traitement'), ('processed', 'Traité'), ('failed', 'Échec')], max_length=20)),
                ('response_status', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.AddConstraint(
            model_name='webhookevent',
            constraint=models.UniqueConstraint(
                fields=('provider', 'event_id'),
                name='unique_webhook_event_per_provider',
            ),
        ),
    ]
