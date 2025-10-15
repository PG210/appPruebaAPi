from rest_framework import serializers
from api.models.orderitem import OrderItem
from api.models.product import Product
from decimal import Decimal


class OrderItemSerializer(serializers.ModelSerializer):
       product_name = serializers.CharField(source='product.name', read_only=True)
       product_price = serializers.DecimalField(source='product.price', read_only=True, max_digits=10, decimal_places=2)
       
       class Meta:
        model = OrderItem
        fields = ['id', 'product_name', 'product_price', 'quantity', 'unit_price', 'line_total']
        read_only_fields = ['id', 'product_name', 'product_price', 'line_total']


        def create(self, validated_data):
            product = validated_data['product']
            quantity = validated_data['quantity']

            if product.stock < quantity:
               raise serializers.ValidationError(f"No hay suficiente stock para {product.name}")

            validated_data['unit_price'] = product.price
            validated_data['line_total'] = Decimal(product.price) * Decimal(quantity)


            product.stock -= quantity
            product.save()
        
            order_item = OrderItem.objects.create(**validated_data)
            order_item.order.update_total()
            return order_item
        
        