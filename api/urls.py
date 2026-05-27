from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CategoryListView,
    LocationListView,
    get_filters,
    search,
    AdListView,
    AdDetailView,
    WatchViewSet,

)

router = DefaultRouter()
router.register(r'watches', WatchViewSet, basename='watch')

urlpatterns = [
    path('categories/', CategoryListView.as_view(), name='api_categories'),
    path('locations/', LocationListView.as_view(), name='api_locations'),
    path('filters/', get_filters, name='api_filters'),
    path('search/', search, name='api_search'),
    path('ads/', AdListView.as_view(), name='api_ads'),
    path('ads/<str:token>/', AdDetailView.as_view(), name='api_ad_detail'),
    # path('api/search-by-image/', ImageSearchView.as_view(), name='search_by_image'),
    path('', include(router.urls)),
]