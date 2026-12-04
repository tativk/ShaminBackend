from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('orders', '0004_order_coupon_code_order_discount_amount')]
    operations = [
        migrations.AddField(model_name='order', name='stock_released_at',
                            field=models.DateTimeField(null=True, editable=False)),
    ]
