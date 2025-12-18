from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("", include("app.urls")),
    path("", include("django_prometheus.urls")),  # /metrics 포함
    path("admin/", admin.site.urls),
]
