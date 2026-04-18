from django.urls import path
from . import views
urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('api/simulate/', views.simulate_full, name='simulate'),
    path('api/network/', views.get_network, name='network'),
]
