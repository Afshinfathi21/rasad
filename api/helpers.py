from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiExample,
    OpenApiResponse,
)
from .serializers import (
    CategorySerializer,
    LocationSerializer,
    AdArchiveSerializer,
    SearchRequestSerializer,
    SearchResponseSerializer,
)


category_list_schema = extend_schema_view(
    get=extend_schema(
        summary="List all categories",
        description="Returns the complete list of Divar categories (Persian names & slugs).",
        responses={200: CategorySerializer(many=True)},
    )
)


location_list_schema = extend_schema_view(
    get=extend_schema(
        summary="List all cities",
        description="Returns the list of Iranian cities available on Divar.",
        responses={200: LocationSerializer(many=True)},
    )
)


get_filters_schema = extend_schema(
    summary="Fetch UI filter widgets",
    description=(
        "Returns the filter panel widgets (multi‑select, number range, toggle, etc.) "
        "for the given category and city. The result is cached per combination."
    ),
    parameters=[
        OpenApiParameter(
            name='category_slug',
            description='Category slug (e.g. "appliance", "apartment-rent")',
            required=True,
            type=str,
        ),
        OpenApiParameter(
            name='location_id',
            description='Divar city ID (e.g. "1" for Tehran)',
            required=True,
            type=str,
        ),
    ],
    responses={
        200: OpenApiResponse(description="List of filter widgets (object with 'widget_list' key)"),
        400: OpenApiResponse(description="Missing required parameters"),
        502: OpenApiResponse(description="Failed to fetch from Divar API"),
    },
)

search_schema = extend_schema(
    summary="Start a live ad search",
    description=(
        "Creates a new Celery scraping task for the given category + city + filters. "
        "Returns a `search_id` that the client must use to open a WebSocket at "
        "`/ws/search/<search_id>/` to receive ads in real time."
    ),
    request=SearchRequestSerializer,
    responses={
        202: OpenApiResponse(
            response=SearchResponseSerializer,
            description="Search started successfully. Connect to the WebSocket for live results.",
        ),
        400: OpenApiResponse(description="Validation error (invalid category slug, missing fields)"),
    },
    examples=[
        OpenApiExample(
            "Example: search apartment-rent in Tehran",
            summary="Apartment rent in Tehran, price 1M-50M Tomans",
            value={
                "category_slug": "apartment-rent",
                "location_id": "1",
                "filters": {
                    "price": {
                        "number_range": {
                            "minimum": 1000000,
                            "maximum": 50000000,
                        }
                    }
                },
            },
            request_only=True,
        ),
    ],
)

ad_list_schema = extend_schema_view(
    list=extend_schema(
        summary="List scraped ads",
        description="Returns paginated ads, optionally filtered by `category_slug` and/or `location_id`.",
        parameters=[
            OpenApiParameter(name='category_slug', description='Category slug', required=False, type=str),
            OpenApiParameter(name='location_id', description='Divar city ID', required=False, type=str),
        ],
        responses={200: AdArchiveSerializer(many=True)},
    ),
)

ad_detail_schema = extend_schema_view(
    get=extend_schema(
        summary="Get a single ad by token",
        description="Returns the full data of a previously scraped ad.",
        responses={
            200: AdArchiveSerializer,
            404: OpenApiResponse(description="Ad with this token not found"),
        },
    ),
)

watch_viewset_schema = extend_schema_view(
    list=extend_schema(summary="List your saved watches"),
    create=extend_schema(
        summary="Create a new watch",
        description="Set up a periodic check for new ads matching the filter criteria.",
        examples=[
            OpenApiExample(
                "Watch example",
                summary="Watch apartment-rent in Tehran",
                value={
                    "category": 1,
                    "location": 1,
                    "price": "1000000-5000000",
                    "is_active": True,
                },
                request_only=True,
            ),
        ],
    ),
    retrieve=extend_schema(summary="Get watch details"),
    update=extend_schema(summary="Fully update a watch"),
    partial_update=extend_schema(summary="Partially update a watch"),
    destroy=extend_schema(summary="Delete a watch"),
)


