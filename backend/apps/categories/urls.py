# apps/categories/urls.py
from django.urls import include, path
from rest_framework.routers import DefaultRouter


# Import views if they exist, otherwise create placeholder views
try:
    from .views import (
        CategoryBulkCreateView,
        CategoryDefaultView,
        CategoryRuleViewSet,
        CategoryStatsView,
        CategoryViewSet,
    )

    router = DefaultRouter()
    router.register(r"categories", CategoryViewSet, basename="category")
    router.register(r"rules", CategoryRuleViewSet, basename="category-rule")

    urlpatterns = [
        path("", include(router.urls)),
        path(
            "bulk-create/",
            CategoryBulkCreateView.as_view(),
            name="category-bulk-create",
        ),
        path("defaults/", CategoryDefaultView.as_view(), name="category-defaults"),
        path("stats/", CategoryStatsView.as_view(), name="category-stats"),
    ]
except ImportError:
    # Fallback if views don't exist yet
    urlpatterns = [
        path("", include("rest_framework.urls")),
    ]
