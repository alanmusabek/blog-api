from django.core.cache import cache
from django.db.models import QuerySet
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import ModelSerializer
from rest_framework.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT
from rest_framework.viewsets import ViewSet

from apps.blog.constants import CACHE_TIMEOUT, CATEGORIES_CACHE_KEY, TAGS_CACHE_KEY
from apps.blog.mixins import PostLookupMixin
from apps.blog.models import Category, Post, Tag
from apps.blog.pagination import PostPagination
from apps.blog.permissions import IsAuthorOrStaffCanDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email
from apps.common.mixins import ValidatedSerializerMixin


class CachedListViewSet(ViewSet):
    """Only list(): the router makes no /<id> URL. The answer is kept in Redis."""

    permission_classes = (AllowAny,)
    cache_key: str
    serializer_class: type[ModelSerializer]

    def get_queryset(self) -> QuerySet:
        raise NotImplementedError

    def list(self, request: Request) -> Response:
        data = cache.get(self.cache_key)

        if data is None:
            serializer = self.serializer_class(self.get_queryset(), many=True)
            data = list(serializer.data)  # a list of dicts
            cache.set(self.cache_key, data, CACHE_TIMEOUT)

        return Response(data, status=HTTP_200_OK)


class CategoryViewSet(CachedListViewSet):
    cache_key = CATEGORIES_CACHE_KEY
    serializer_class = CategorySerializer

    def get_queryset(self) -> QuerySet[Category]:
        return Category.objects.order_by("name")


class TagViewSet(CachedListViewSet):
    cache_key = TAGS_CACHE_KEY
    serializer_class = TagSerializer

    def get_queryset(self) -> QuerySet[Tag]:
        return Tag.objects.order_by("name")


class PostViewSet(ValidatedSerializerMixin, PostLookupMixin, ViewSet):
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrStaffCanDelete)
    lookup_value_regex = r"\d+"

    def detail_data(self, pk: int) -> dict:
        return PostDetailSerializer(self.posts_for_output().get(pk=pk)).data

    def list(self, request: Request) -> Response:
        posts = self.posts_for_output().filter(status=Post.Status.PUBLISHED)
        category_slug = request.query_params.get("category")
        if category_slug:
            posts = posts.filter(category__slug=category_slug)
        posts = posts.order_by("-created_at", "-id")

        paginator = PostPagination()
        page = paginator.paginate_queryset(posts, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def retrieve(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk, self.posts_for_output())
        return Response(PostDetailSerializer(post).data, status=HTTP_200_OK)

    def create(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(PostWriteSerializer, request)
        post = serializer.save(authors=request.user)
        return Response(self.detail_data(post.pk), status=HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk)
        self.check_object_permissions(request, post)
        serializer = self.get_valid_serializer(
            PostWriteSerializer, request, instance=post, partial=True
        )
        serializer.save()
        return Response(self.detail_data(post.pk), status=HTTP_200_OK)

    def destroy(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk)
        self.check_object_permissions(request, post)
        post.delete()
        return Response(status=HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk, Post.objects.filter(status=Post.Status.PUBLISHED))

        if request.method == "GET":
            comments = post.comments.select_related("author").order_by("created_at", "id")
            return Response(CommentSerializer(comments, many=True).data, status=HTTP_200_OK)

        serializer = self.get_valid_serializer(CommentSerializer, request)
        comment = serializer.save(post=post, author=request.user)
        send_new_comment_email.delay(comment.id)
        return Response(serializer.data, status=HTTP_201_CREATED)
