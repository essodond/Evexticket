from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('transport', '0018_refund_requested_states'),
    ]

    operations = [
        migrations.AddField(
            model_name='reservation',
            name='payment_extension_used',
            field=models.BooleanField(default=False),
        ),
    ]
