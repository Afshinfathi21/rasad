from django.urls import re_path
from api import consumers

websocket_urlpatterns = [
    re_path(
        r'ws/search/(?P<search_id>[^/]+)/$',
        consumers.ScrapedAdsConsumer.as_asgi(),
    ),
    re_path(
        r'ws/watch/(?P<watch_id>\d+)/$',
        consumers.WatchAdsConsumer.as_asgi(),
    ),
]