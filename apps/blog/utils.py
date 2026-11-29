from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AnonymousUser
from django.db.models import Q
from django.utils.text import slugify

from apps.blog.constants import SLUG_FALLBACK, SLUG_FIRST_SUFFIX, SLUGS_BASE_MAX_LENGTH
from apps.blog.models import Post


def unique_post_slug(title: str) -> str:
    """Slug from the title, with a number at the end if taken"""
    base_slug = slugify(title)[:SLUGS_BASE_MAX_LENGTH] or SLUG_FALLBACK
    taken = set(
        Post.objects.filter(slug__startswith=base_slug).values_list("slug", flat=True)
    )
    slug = base_slug
    counter = SLUG_FIRST_SUFFIX
    while slug in taken:
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug


def visible_posts_filter(user: AbstractBaseUser | AnonymousUser) -> Q:
    """Published posts for everyone + the user's own drafts"""
    condition = Q(status=Post.Status.PUBLISHED)
    if user.is_authenticated:
        condition |= Q(authors=user)
    return condition
