from django.shortcuts import render
from rest_framework import viewsets, views, status
from rest_framework.response import Response
from core.models import MenuItem , Reservation
from .serializers import MenuItemModelSerializer, OrderCreateSerializer, OrderModelSerializer, ReservationSerializer
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.db import IntegrityError, transaction
from .permissions import HasValidAPIKey
from .throttles import APIKeyRateThrottle

# Create your views here.
class MenuItemModelViewset(viewsets.ModelViewSet):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemModelSerializer


class OrderCreateAPIView(views.APIView):
    permission_classes = [AllowAny] 
    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        if serializer.is_valid():
            order = serializer.save()
            return Response(OrderModelSerializer(order).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




class TableReserveAPIView(views.APIView):
    permission_classes = [HasValidAPIKey]
    throttle_classes = [APIKeyRateThrottle]

    def post(self, request):
        serializer = ReservationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                reservation = serializer.save(user=request.user)
        except IntegrityError:
            # Two requests passed validation at the same time;
            # the DB unique constraint caught the second one
            return Response(
                {"detail": "This table was just reserved by someone else."},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "message": "Reservation created successfully.",
                "reservation": ReservationSerializer(reservation).data, 
            },
            status=status.HTTP_201_CREATED)