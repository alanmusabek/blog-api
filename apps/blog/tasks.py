from celery import shared_task
from django.core.mail import send_mail

from apps.blog.constants import NEW_COMMENT_MESSAGE, NEW_COMMENT_SUBJECT
from apps.blog.models import Comment


@shared_task
def send_new_comment_email(comment_id: int) -> None:
    """Email the author of the post about a new comment"""

    comment = (
        Comment.objects.select_related("author", "post__authors")
        .filter(pk=comment_id)
        .first()
    )

    if comment is None:
        return

    post_author = comment.post.authors

    if comment.author_id == post_author.id:  # a comment on your post -> no email
        return

    send_mail(
        NEW_COMMENT_SUBJECT.format(title=comment.post.title),
        NEW_COMMENT_MESSAGE.format(
            first_name=comment.author.first_name,
            last_name=comment.author.second_name,
            body=comment.body,
        ),
        None,
        [post_author.email],
    )
