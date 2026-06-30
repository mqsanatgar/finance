# apps/core/exceptions.py
from rest_framework import status
from rest_framework.exceptions import APIException


class CoreAPIException(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "An error occurred."
    default_code = "error"


class CardNotFoundError(CoreAPIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Card not found."
    default_code = "card_not_found"


class InsufficientBalanceError(CoreAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Insufficient balance."
    default_code = "insufficient_balance"
