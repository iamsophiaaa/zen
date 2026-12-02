from django.db import models
import uuid
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone
# Create your models here.
class MenuItem(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(null=True, blank=True)
    image= models.ImageField(upload_to="menu-items/", null=True)
    is_popular = models.BooleanField(default = False)

    def __str__(self):
        return self.name

class Table(models.Model):
    name = models.CharField(max_length=30, unique=True)
    capacity = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name

class Order(models.Model):
    class StatusChoice(models.TextChoices):
        PREPARING = 'p', 'Preparing'
        READY = 'r', 'Ready'
        SERVED = 's', 'Served'

    table = models.ForeignKey(Table, on_delete=models.PROTECT)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=1,
        choices=StatusChoice.choices,
        default=StatusChoice.PREPARING,
    )
    created_at = models.DateTimeField(auto_now_add=True)   

    def __str__(self):
        return f"{self.table}-{self.get_status_display()}"


class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reservations",
        null=True,
        blank=True,
    )
    table = models.ForeignKey(
        Table,
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    date = models.DateField()
    time = models.TimeField()
    guests = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "time"]
        

    def clean(self):
        if self.table_id and self.table.capacity and self.guests > self.table.capacity:
            raise ValidationError(
                f"{self.table.name} seats at most {self.table.capacity} people."
            )

    def __str__(self):
        return f"{self.table} - {self.date} {self.time}"
    
class OrderItem(models.Model):
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantity = models.IntegerField(default=1)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, null=True,  related_name="order_items")

    def __str__(self):
        return f"{self.menu_item}*{self.quantity}= {self.total}"


class Payment(models.Model):
    class STATUS(models.TextChoices):
        COMPLETE = 'c', 'Complete'
        PENDING = 'p', 'Pending'
    id = models.UUIDField(primary_key=True, default = uuid.uuid4, editable = False)
    amount = models.IntegerField(default = 0, help_text= "(in paisa)")
    order = models.OneToOneField(Order, on_delete= models.PROTECT, related_name = "payment")
    status = models.CharField(max_length=1, choices = STATUS , default = STATUS.PENDING)

#khalti fields
    pidx = models.CharField(max_length = 200, null=True, unique = True)
    def __str__(self):
        return str(self.id)





def _split_csv(value):
    return [item.strip() for item in (value or "").split(",") if item.strip()]


class APIKey(models.Model):
    # The UUID primary key *is* the API key.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    label = models.CharField(max_length=255, help_text="Human readable name for this key")
    expires_at = models.DateTimeField(null=True, blank=True, help_text="Leave empty for no expiry")
    allowed_domains = models.TextField(
        blank=True,
        null=True,
        help_text="Comma separated, e.g. example.com, *.example.org. Empty = any domain",
    )
    allowed_ips = models.TextField(
        blank=True,
        help_text="Comma separated IPs or CIDRs, e.g. 1.2.3.4, 10.0.0.0/24. Empty = any IP",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.label} ({self.id})"

    @property
    def is_expired(self):
        return self.expires_at is not None and self.expires_at <= timezone.now()

    def get_allowed_domains(self):
        return [d.lower() for d in _split_csv(self.allowed_domains)]

    def get_allowed_ips(self):
        return _split_csv(self.allowed_ips)