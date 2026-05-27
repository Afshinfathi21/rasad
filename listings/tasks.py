import asyncio
from celery import shared_task
from .scraper import AsyncDivarScraper
from .models import AdArchive, AdImageEmbedding
# from .embedder import download_and_embed_image
import logging

logger = logging.getLogger(__name__)


@shared_task
def run_async_divar_scraper(city_id, category, filters, category_id, search_id=None,max_pages=30,request_delay=2.5):
    """
    On-demand search task.
    - city_id / category / category_id / filters : passed from the API.
    - search_id : if provided, the scraper will push live ads to
                  the WebSocket group 'search_<search_id>'.
    """
    import django
    django.setup()   # ensure Channels and ORM are fully initialised

    group_name = f"search_{search_id}" if search_id else None
    scraper = AsyncDivarScraper(
        city_id=city_id,
        category_slug=category,
        category_pk=category_id,
        filters=filters,
        channel_group_name=group_name,
        exclude_tokens=set(),
        max_pages=max_pages,
        request_delay=request_delay,
    )
    stats = asyncio.run(scraper.run())
    return stats



# @shared_task
# def embed_ad_images(ad_token: str):
#     try:
#         ad = AdArchive.objects.get(token=ad_token)
#         images = ad.data.get('images', [])
#         for idx, url in enumerate(images):
#             # Skip if already embedded
#             if AdImageEmbedding.objects.filter(ad=ad, image_index=idx).exists():
#                 continue
#             embedding = download_and_embed_image(url)
#             if embedding:
#                 AdImageEmbedding.objects.create(
#                     ad=ad,
#                     image_index=idx,
#                     embedding=embedding
#                 )
#                 logger.info(f"Embedded image {idx} of ad {ad_token}")
#     except AdArchive.DoesNotExist:
#         pass
#     except Exception as e:
#         logger.exception(f"Error embedding ad {ad_token}: {e}")