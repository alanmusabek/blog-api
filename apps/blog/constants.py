from datetime import timedelta

# Pagination
POSTS_PAGE_SIZE = 10

# Redis cache
CACHE_TIMEOUT = int(timedelta(minutes=10).total_seconds())
CATEGORIES_CACHE_KEY = "categories"
TAGS_CACHE_KEY = "tags"

# Slugs
SLUGS_BASE_MAX_LENGTH = 240
SLUG_FIRST_SUFFIX = 2
SLUG_FALLBACK = "post"

# New comment email
NEW_COMMENT_SUBJECT = 'New comment on "{title}"'
NEW_COMMENT_MESSAGE = "{first_name} {last_name} wrote a comment on your post:\n\n{body}"
