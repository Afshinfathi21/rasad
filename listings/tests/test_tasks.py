from django.test import TestCase
from unittest.mock import patch, MagicMock
from listings.tasks import sync_categories_and_locations, embed_ad_images
from listings.models import Category, Location, AdArchive

class SyncTaskTestCase(TestCase):
    @patch('core.utils.get_request')
    def test_sync_locations(self, mock_get):
        # Mock locations API response
        mock_get.return_value.json.return_value = [
            {"id": "1", "name": "Tehran", "slug": "tehran", "type": 2},
            {"id": "2", "name": "Mashhad", "slug": "mashhad", "type": 2},
            {"id": "3", "name": "Province", "slug": "prov", "type": 1}  # should be filtered out
        ]
        # Mock categories API response
        mock_get.return_value.json.side_effect = [
            mock_get.return_value.json.return_value,  # locations
            {"category_values_to_slugs": {"تست": "test-cat"}, "filter_types": {}}
        ]

        sync_categories_and_locations.apply()
        self.assertEqual(Location.objects.count(), 2)   # only type==2
        self.assertTrue(Location.objects.filter(loc_id="1").exists())
        self.assertFalse(Location.objects.filter(loc_id="3").exists())
        self.assertEqual(Category.objects.count(), 1)

    @patch('listings.tasks.download_and_embed_image')
    def test_embed_ad_images(self, mock_embed):
        cat = Category.objects.create(name="Test", slug="test")
        loc = Location.objects.create(loc_id="1", name="Tehran", slug="tehran")
        ad = AdArchive.objects.create(
            token="tok1", category=cat, location=loc,
            data={"images": ["http://img1.jpg", "http://img2.jpg"]}
        )
        mock_embed.return_value = [0.1]*512
        embed_ad_images.apply(args=["tok1"])
        self.assertEqual(ad.embeddings.count(), 2)   # two images embedded