# apps/core/middleware.py
import logging

from django.http import JsonResponse
from rest_framework import status

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """
    Log all incoming requests
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Log request
        logger.info(
            f"Request: {request.method} {request.path} from {request.META.get('REMOTE_ADDR')}"
        )

        response = self.get_response(request)

        # Log response
        logger.info(f"Response: {response.status_code} for {request.path}")

        return response


class ApiVersionMiddleware:
    """
    Handle API versioning
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Check for API version in headers or URL
        version = request.headers.get("API-Version", "v1")
        request.api_version = version
        return self.get_response(request)


class MaintenanceMiddleware:
    """
    Put the site in maintenance mode
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.maintenance_mode = False  # Could be set from environment

    def __call__(self, request):
        if self.maintenance_mode and not request.user.is_staff:
            return JsonResponse(
                {"error": "Site is under maintenance. Please try again later."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return self.get_response(request)
