# apps/core/response.py
from rest_framework import status
from rest_framework.response import Response


class APIResponse:
    @staticmethod
    def success(data=None, message="Success", status_code=status.HTTP_200_OK):
        return Response(
            {
                "success": True,
                "message": message,
                "data": data,
                "status_code": status_code,
            },
            status=status_code,
        )

    @staticmethod
    def error(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
        response_data = {
            "success": False,
            "message": message,
            "status_code": status_code,
        }
        if errors:
            response_data["errors"] = errors
        return Response(response_data, status=status_code)

    @staticmethod
    def paginated(data, total, page, page_size):
        return Response(
            {
                "success": True,
                "data": data,
                "pagination": {
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                    "total_pages": (total + page_size - 1) // page_size,
                },
            }
        )
