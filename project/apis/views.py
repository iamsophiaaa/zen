from django.shortcuts import render
from rest_framework import viewsets, views, status
from rest_framework.response import Response
from core.models import MenuItem
from .serializers import MenuItemModelSerializer, OrderCreateSerializer, OrderModelSerializer
from rest_framework.permissions import AllowAny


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