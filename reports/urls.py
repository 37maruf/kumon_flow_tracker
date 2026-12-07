from django.urls import path

from . import views

urlpatterns = [
    path("students/<int:pk>/reports/", views.report, name="report"),
    path("export/sessions.csv", views.export_csv, name="export_csv"),
]
