from listings.models import AdArchive
from django.db.models import Min
import logging

logger = logging.getLogger(__name__)

def find_cheapest_ad(watch):
    """
    Find the cheapest stored ad that matches the watch's category, location,
    and price range (if set). Returns (token, data_dict) or (None, None).
    """
    queryset = AdArchive.objects.filter(
        category=watch.category,
        location=watch.location,
    )

    if watch.price:
        try:
            min_p, max_p = watch.price.split('-')
            min_p = int(min_p) if min_p else None
            max_p = int(max_p) if max_p else None
            if min_p is not None:
                queryset = queryset.filter(data__price__gte=min_p)
            if max_p is not None:
                queryset = queryset.filter(data__price__lte=max_p)
        except ValueError:
            pass


    cheapest = queryset.order_by('data__price').first()
    if cheapest:
        return cheapest.token, cheapest.data
    return None, None