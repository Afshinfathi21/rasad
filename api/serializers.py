from rest_framework import serializers
from listings.models import Category, Location, AdArchive
from watches.models import Watch


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['id', 'loc_id', 'name', 'slug']


class AdArchiveSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    location = LocationSerializer(read_only=True)

    class Meta:
        model = AdArchive
        fields = ['token', 'category', 'location', 'data', 'scraped_at']


class WatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Watch
        fields = [
            'id', 'user', 'category', 'location',
            'price', 'key_words', 'is_active',
            'last_checked', 'seen_tokens', 'created_at',
        ]
        read_only_fields = ['id', 'user', 'last_checked', 'seen_tokens', 'created_at']


# ---------- Request / Response serializers ----------

class SearchRequestSerializer(serializers.Serializer):
    category_slug = serializers.CharField()
    location_id = serializers.CharField()
    filters = serializers.DictField(required=False, default=dict)


class SearchResponseSerializer(serializers.Serializer):
    search_id = serializers.CharField()
    message = serializers.CharField()


class FilterRequestSerializer(serializers.Serializer):
    category_slug = serializers.CharField()
    location_id = serializers.CharField()