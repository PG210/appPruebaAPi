from rest_framework import viewsets, status, filters
from rest_framework.response import Response
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend

from api.models.product import Product
from api.models.order import Order
from api.models.orderitem import OrderItem
from api.serializers.serializerproduct import ProductSerializer
from api.serializers.serializerorder import OrderSerializer
from api.serializers.serializeritem import OrderItemSerializer


# --- Paginación por defecto ---
class DefaultPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"


# --- ViewSet de Productos ---
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    pagination_class = DefaultPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["price"]
    search_fields = ["name"]
    ordering_fields = ["price", "created_at"]


# --- ViewSet de Órdenes ---
class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    pagination_class = DefaultPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "customer_email"]
    search_fields = ["customer_email"]
    ordering_fields = ["total", "created_at"]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        order_data = request.data
        items_data = order_data.get("items", [])

        # Crear la orden principal
        order_serializer = self.get_serializer(data=order_data)
        order_serializer.is_valid(raise_exception=True)
        order = order_serializer.save()

        total = 0
        order_items = []

        # select_for_update() bloquea productos mientras se procesa la orden
        for item_data in items_data:
            product_id = item_data.get("product")
            quantity = item_data.get("quantity", 0)

            product = Product.objects.select_for_update().get(pk=product_id)

            # Validar stock
            if product.stock < quantity:
                transaction.set_rollback(True)
                return Response(
                    {"error": f"Stock insuficiente para el producto '{product.name}'"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Descontar stock
            product.stock -= quantity
            product.save()

            # Calcular precios
            unit_price = product.price
            line_total = unit_price * quantity

            # Crear item
            item = OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total
            )

            total += line_total
            order_items.append(item)

        # Actualizar total de la orden
        order.total = total
        order.save()

        response_data = self.get_serializer(order).data
        response_data["items"] = OrderItemSerializer(order_items, many=True).data

        return Response(response_data, status=status.HTTP_201_CREATED)


# --- ViewSet de Ítems de Órdenes ---
class OrderItemViewSet(viewsets.ModelViewSet):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer
    pagination_class = DefaultPagination
