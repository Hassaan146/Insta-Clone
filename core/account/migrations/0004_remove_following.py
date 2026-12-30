from django.db import migrations, models

import core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0003_follow_list_and_profiles'),
    ]

    operations = [
        migrations.RemoveField(model_name='profile', name='following'),
        migrations.AlterField(
            model_name='profile',
            name='dp',
            field=models.ImageField(blank=True, null=True, upload_to='images/',
                                    validators=[core.validators.validate_image_size]),
        ),
    ]
