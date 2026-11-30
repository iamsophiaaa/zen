from rest_framework import serializers
from core.models import MenuItem, OrderItem, Order, Table, Reservation
from django.db import transaction
from datetime import datetime

from django.utils import timezone


class MenuItemModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = "__all__"

class OrderItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['menu_item', 'quantity']
    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError("Quantity must be at least 1.")
        if value > 10:
            raise serializers.ValidationError("Quantity must be at most 10.")
        return value
    
class OrderCreateSerializer(serializers.Serializer):
    table = serializers.PrimaryKeyRelatedField(
        queryset=Table.objects.all()
    )
    items = OrderItemCreateSerializer(many=True)

    def validate(self, data):
        if not data.get('items'):
            raise serializers.ValidationError(
                {"items": "Order must have at least one item."}
            )
        return data

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items')

        # Calculate each item's total from menuitem price
        for item in items_data:
            item['total'] = item['menu_item'].price * item['quantity']

        order_total = sum(item['total'] for item in items_data)

        order = Order.objects.create(
            table=validated_data['table'],
            total=order_total,
        )

        for item in items_data:
            OrderItem.objects.create(order=order, **item)

        return order



class OrderModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = "__all__"





class ReservationSerializer(serializers.ModelSerializer):
    table_name = serializers.CharField(source="table.name", read_only=True)

    class Meta:
        model = Reservation
        fields = [
            "id", "table", "table_name", "date", "time",
            "guests"
        ]
        read_only_fields = ["id"]
        extra_kwargs = {"guests": {"min_value": 1}}

    def validate(self, attrs):
        table = attrs["table"]
        date = attrs["date"]
        time = attrs["time"]
        guests = attrs.get("guests", 1)

        # No reservations in the past
        reserved_at = timezone.make_aware(datetime.combine(date, time))
        if reserved_at <= timezone.now():
            raise serializers.ValidationError("Reservation must be in the future.")

        # Capacity check (DRF doesn't call the model's clean())
        if table.capacity and guests > table.capacity:
            raise serializers.ValidationError(
                {"guests": f"{table.name} seats at most {table.capacity} people."}
            )

        # Friendly double-booking check
        is_taken = (
            Reservation.objects.filter(table=table, date=date, time=time)
            .exclude(status=Reservation.Status.CANCELLED)
            .exists()
        )
        if is_taken:
            raise serializers.ValidationError(
                "This table is already reserved for that date and time."
            )

        return attrs