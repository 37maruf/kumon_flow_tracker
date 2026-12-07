from django.urls import include, path

urlpatterns = [
    path("", include("students.urls")),
    path("", include("tracking.urls")),
    path("", include("reports.urls")),
]
