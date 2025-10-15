from django.db import models
from django.core.validators import MinValueValidator
from api.models.product import Product

class Order(models.Model):
    STATUS_CHOICES = [
        ('created', 'Created'),
        ('paid', 'Paid'),
        ('canceled', 'Canceled'),
    ]

    customer_email = models.EmailField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"Order {self.id} - {self.customer_email}"

    def update_total(self):
        self.total = sum(item.line_total() for item in self.items.all())
        self.total = total
        self.save()