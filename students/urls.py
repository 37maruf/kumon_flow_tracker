from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("students/", views.student_find, name="student_find"),
    path("students/add/", views.student_add, name="student_add"),
    path("students/<int:pk>/", views.student_profile, name="student_profile"),
    path("students/<int:pk>/edit/", views.student_edit, name="student_edit"),
]
