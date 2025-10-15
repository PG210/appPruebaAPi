from django.db import models
from api.models.product import Product
from api.models.order import Order
from django.core.validators import MinValueValidator
from decimal import Decimal


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    def save(self, *args, **kwargs):
        # Solo establecer precio y totales si es un nuevo registro
        if not self.pk:
            self.unit_price = self.product.price
            self.line_total = Decimal(self.unit_price) * Decimal(self.quantity)

            # Validar stock disponible
            if self.product.stock < self.quantity:
                raise ValueError(f"No hay suficiente stock para {self.product.name}")

            # Disminuir stock
            self.product.stock -= self.quantity
            self.product.save()

        super().save(*args, **kwargs)

        # Actualizar el total de la orden después de guardar
        self.order.total = sum(item.line_total for item in self.order.items.all())
        self.order.save()

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
