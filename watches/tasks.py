import asyncio
from celery import shared_task
from django.utils import timezone
from .models import Watch
from listings.scraper import AsyncDivarScraper
from core.constants import get_filters_payload

def build_filters_from_watch(watch: Watch) -> dict:
    """
    Convert the simple price range and keywords stored in the Watch
    model into the nested dict expected by the scraper.
    """
    filters = get_filters_payload.copy()
    if watch.price:
        try:
            min_p, max_p = watch.price.split('-')
            filters['price'] = {
                'number_range': {
                    'minimum': int(min_p) if min_p else 0,
                    'maximum': int(max_p) if max_p else None,
                }
            }
        except ValueError:
            pass

    return filters


@shared_task
def check_all_watches():
    """
    Celery Beat task: iterate over all active watches and fire a
    sub‑task for each.
    """
    for watch in Watch.objects.filter(is_active=True).iterator():
        check_single_watch.delay(watch.pk)


@shared_task(rate_limit='4/m')
def check_single_watch(watch_id: int):
    """
    Scrape the first page of results for a single watch.
    If new ads are found, they are saved and the WebSocket group
    'watch_<id>' is notified.
    """
    try:
        watch = Watch.objects.get(pk=watch_id, is_active=True)
    except Watch.DoesNotExist:
        return

    filters = build_filters_from_watch(watch)
    exclude_tokens = set(watch.seen_tokens)
    
    scraper = AsyncDivarScraper(
        city_id=str(watch.location.loc_id),
        category_slug=watch.category.slug,
        category_pk=watch.category.pk,
        filters=filters,
        max_pages=1,                      # only the freshest page
        concurrency=5,
        request_delay=3.0,
        channel_group_name=f"watch_{watch.id}",
        exclude_tokens=exclude_tokens,    # skip already seen ads
    )

    new_tokens = asyncio.run(scraper.run())

    watch.seen_tokens.extend(new_tokens)
    watch.last_checked = timezone.now()
    watch.save(update_fields=['seen_tokens', 'last_checked'])