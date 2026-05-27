import json
import logging
from pathlib import Path
from celery import shared_task
from django.conf import settings
from core.constants import divar_category_api, divar_map_api
from listings.models import Category, Location
from core.utils import get_request




logger = logging.getLogger(__name__)


def fetch_locations():
    """Fetch all Divar locations and update the local database."""
    try:
        locations = get_request(divar_map_api).json()
    except Exception as exc:
        logger.error(f"Failed to fetch locations: {exc}")
        raise
    
    location_objs = []
    for loc in locations:
        location_objs.append(
            Location(loc_id=loc["id"], name=loc["name"], slug=loc["slug"],loc_type=loc["type"])
        )
    # Cache filter types for the frontend filter builder
    cache_dir = Path(settings.BASE_DIR) / "data" / "maps"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / "maps.json"

    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(locations, f, ensure_ascii=False)
    except Exception as exc:
        logger.error(f"Could not write filter_types cache: {exc}")
    Location.objects.bulk_create(location_objs, ignore_conflicts=True)
    logger.info(f"Synced {len(location_objs)} locations.")


def fetch_categories():
    """Fetch category slugs and filter types from Divar, cache them."""
    try:
        resp = get_request(divar_category_api).json()
    except Exception as exc:
        logger.error(f"Failed to fetch categories: {exc}")
        raise

    slugs = resp["category_values_to_slugs"]
    filter_types = resp["filter_types"]

    # Cache filter types for the frontend filter builder
    cache_dir = Path(settings.BASE_DIR) / "data" / "filters"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / "filter_types.json"
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(filter_types, f, ensure_ascii=False)
    except Exception as exc:
        logger.error(f"Could not write filter_types cache: {exc}")

    # Populate Category table
    for name, slug in slugs.items():
        try:
            Category.objects.update_or_create(
                slug=slug, defaults={"name": name}
            )
        except Exception:
            pass
    logger.info(f"Synced {len(slugs)} categories.")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def fetch_and_update_filters(self):
    """
    Scheduled task: refresh all category/location data from Divar APIs.
    Runs daily (or via Celery Beat).
    """
    try:
        fetch_categories()
        fetch_locations()
        logger.info("Filter data sync complete.")
    except Exception as exc:
        logger.error(f"Daily filter fetch failed: {exc}", exc_info=True)
        raise self.retry(exc=exc)

