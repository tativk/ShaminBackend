from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0008_address_is_default_alter_address_user')]
    operations = [
        migrations.AddField(
            model_name='storesetting',
            name='shipping_cost',
            field=models.PositiveIntegerField(default=150000, verbose_name='هزینه ثابت ارسال (تومان)'),
        ),
    ]
