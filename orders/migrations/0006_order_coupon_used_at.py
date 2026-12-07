from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('orders', '0005_order_stock_released_at')]
    operations = [migrations.AddField(model_name='order', name='coupon_claim', field=models.CharField(max_length=32, null=True, unique=True, editable=False)), migrations.AddField(model_name='order', name='coupon_used_at', field=models.DateTimeField(null=True, blank=True, editable=False))]
