from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register([MenuItem, Table, OrderItem, Payment, Reservation, APIKey])

class PaymentInline(admin.StackedInline):
    model = Payment
    fields = ("status", )

@admin.register(Order)
class OrderModelAdmin(admin.ModelAdmin):
    list_display = ["table", "created_at", "status", "total"]
    list_editable = ["status"]
    search_fields = ["table__name"]
    list_filter = ["status"]

    inlines = [PaymentInline]