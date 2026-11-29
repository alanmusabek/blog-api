from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.blog.models import Post


class IsAuthorOrStaffCanDelete(BasePermission):
    """Read: everyone. Change: the author. Delete: the author or staff."""

    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE" and request.user.is_staff:
            return True
        return obj.authors_id == request.user.id
