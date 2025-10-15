from rest_framework import serializers
from django.db import transaction
from api.models.order import Order
from api.models.orderitem import OrderItem
from api.models.product import Product
from api.serializers.serializeritem import OrderItemSerializer

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)

    class Meta:
        model = Order
        fields = ['id', 'customer_email', 'status', 'created_at', 'total', 'items']
        read_only_fields = ['id', 'created_at', 'total']

    def validate_customer_email(self, value):
        if '@' not in value:
            raise serializers.ValidationError("El correo electrónico no es válido.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        order = Order.objects.create(**validated_data)
        total = 0

        for item_data in items_data:
            product = Product.objects.select_for_update().get(id=item_data['product'].id)

            if product.stock < item_data['quantity']:
                raise serializers.ValidationError(f"Stock insuficiente para {product.name}")

            unit_price = product.price
            line_total = unit_price * item_data['quantity']

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=item_data['quantity'],
                unit_price=unit_price,
                line_total=line_total
            )

            product.stock -= item_data['quantity']
            product.save()
            total += line_total

        order.total = total
        order.save()
        return order
