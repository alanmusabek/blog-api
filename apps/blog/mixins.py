from django.db.models import Count, QuerySet
from django.shortcuts import get_object_or_404
from rest_framework.request import Request

from apps.blog.models import Post
from apps.blog.utils import visible_posts_filter


class PostLookupMixin:
    """Find the post or answer 404."""

    @staticmethod
    def posts_for_output() -> QuerySet[Post]:
        """Everything the output serializers, without N+1"""
        return (
            Post.objects.select_related("authors", "category")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments"))
        )

    def get_post(
            self,
            request: Request,
            pk: str,
            queryset: QuerySet[Post] | None = None,
    ) -> Post:
        """A published post or the user's own draft. Another user's draft -> 404."""

        if queryset is None:
            queryset = Post.objects.all()
        return get_object_or_404(queryset.filter(visible_posts_filter(request.user)), pk=pk)
