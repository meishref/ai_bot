from django.urls import path
from .views import home, chef_api

urlpatterns = [
    path("", home),
    path("api/chef/", chef_api),
]