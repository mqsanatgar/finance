# apps/core/permissions.py
from rest_framework import permissions


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow owners or admins to access
    """

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        return obj.user == request.user


class IsVerifiedUser(permissions.BasePermission):
    """
    Allow access only to verified users
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_verified


class CardOwnerPermission(permissions.BasePermission):
    """
    Check if user owns the card
    """

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user
