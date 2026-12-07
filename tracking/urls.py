from django.urls import path

from . import views

urlpatterns = [
    path("students/<int:pk>/track/", views.track, name="track"),
]
