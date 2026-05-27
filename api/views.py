import json
import uuid
from pathlib import Path

from django.conf import settings
from rest_framework import status, viewsets, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from listings.models import Category, Location, AdArchive,AdImageEmbedding
from watches.models import Watch
from .utils import simplify_widget
from .serializers import (
    CategorySerializer,
    LocationSerializer,
    AdArchiveSerializer,
    WatchSerializer,
    SearchRequestSerializer,
)

from listings.tasks import run_async_divar_scraper
from core.constants import get_filters_payload, divar_filters_api
from core.utils import post_request
from .helpers import *

from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser
from django.db.models import QuerySet
# from listings.embedder import get_image_embedding, compute_similarities
from PIL import Image



@category_list_schema
class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]

@location_list_schema
class LocationListView(generics.ListAPIView):
    queryset = Location.objects.filter(loc_type='2')
    serializer_class = LocationSerializer
    permission_classes = [AllowAny]

@get_filters_schema
@api_view(['GET'])
@permission_classes([AllowAny])
def get_filters(request):
    category_slug = request.query_params.get('category_slug')
    location_id = request.query_params.get('location_id')

    if not category_slug or not location_id:
        return Response({'error': 'category_slug and location_id required'}, status=400)

    cache_dir = Path(settings.BASE_DIR) / 'data' / 'json'
    cache_file = cache_dir / f'{category_slug}.json'

    if cache_file.exists():
        with open(cache_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return Response(data)

    try:
        payload = get_filters_payload.copy()
        payload['city_ids'] = [location_id]
        payload['data']['form_data']['data']['category']['str']['value'] = category_slug
        resp = post_request(divar_filters_api, payload)
        resp.raise_for_status()
        data = resp.json()['page']['widget_list']
        cache_dir.mkdir(parents=True, exist_ok=True)
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)

        return Response({'widget_list': data})
    except Exception as e:
        return Response({'error': str(e)}, status=502)

@search_schema
@api_view(['POST'])
@permission_classes([AllowAny])
def search(request):
    serializer = SearchRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    category_slug = serializer.validated_data['category_slug']
    location_id = serializer.validated_data['location_id']
    filters = serializer.validated_data.get('filters', {})

    try:
        category_obj = Category.objects.get(slug=category_slug)
    except Category.DoesNotExist:
        return Response({'error': 'Category not found'}, status=400)
    

    search_id = str(uuid.uuid4())
    run_async_divar_scraper.delay(
        city_id=location_id,
        category=category_slug,
        filters=filters,
        category_id=category_obj.pk,
        search_id=search_id,
        request_delay = 4,
    )
    return Response({
        'search_id': search_id,
        'message': 'Search started. Connect to WebSocket for live results.'
    }, status=202)

@ad_list_schema
class AdListView(generics.ListAPIView):
    serializer_class = AdArchiveSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = AdArchive.objects.select_related('category', 'location').order_by('-scraped_at')
        category_slug = self.request.query_params.get('category_slug')
        location_id = self.request.query_params.get('location_id')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        if location_id:
            queryset = queryset.filter(location__loc_id=location_id)
        return queryset

@ad_detail_schema
class AdDetailView(generics.RetrieveAPIView):
    serializer_class = AdArchiveSerializer
    permission_classes = [AllowAny]
    lookup_field = 'token'
    queryset = AdArchive.objects.all()
    
@watch_viewset_schema
class WatchViewSet(viewsets.ModelViewSet):
    serializer_class = WatchSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):

        return Watch.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

# class ImageSearchView(APIView):
#     parser_classes = [MultiPartParser]
#     permission_classes = [IsAuthenticated]

#     def post(self, request, format=None):
#         image_file = request.FILES.get('image')
#         if not image_file:
#             return Response({'error': 'No image provided'}, status=400)

#         try:
#             img = Image.open(image_file).convert('RGB')
#         except Exception:
#             return Response({'error': 'Invalid image file'}, status=400)

#         # 1. Get query embedding
#         query_emb = get_image_embedding(img)

#         # 2. Retrieve all existing image embeddings (can be optimized with a limit)
#         all_embeddings = AdImageEmbedding.objects.select_related('ad').values_list(
#             'ad_id', 'embedding'
#         )[:10000]   # safety limit (you can page or use vector DB later)

#         # 3. Compute similarities
#         similarities = compute_similarities(query_emb, list(all_embeddings))

#         # 4. Get top‑k ad IDs (max 20)
#         k = min(20, len(similarities))
#         top_ad_ids = [ad_id for ad_id, _ in similarities[:k]]

#         # 5. Fetch the actual ads
#         ads = AdArchive.objects.filter(id__in=top_ad_ids).order_by('data__price')
#         cheapest = ads.first()   # because ordered by price ascending

#         serializer = AdArchiveSerializer(ads, many=True)
#         cheapest_serializer = AdArchiveSerializer(cheapest) if cheapest else None

#         return Response({
#             'similar_ads': serializer.data,
#             'cheapest': cheapest_serializer.data if cheapest_serializer else None,
#         })