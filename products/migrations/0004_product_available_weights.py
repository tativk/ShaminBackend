from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0003_product_price_100_product_price_15_product_price_20_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='product',
            name='available_weights',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
