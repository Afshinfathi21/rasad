from django.test import TestCase
from listings.models import Category, Location, AdArchive

class ModelsTestCase(TestCase):
    def test_category_creation(self):
        cat = Category.objects.create(name="Electronics", slug="electronic-devices")
        self.assertEqual(str(cat), "Electronics")

    def test_location_creation(self):
        loc = Location.objects.create(loc_id="1", name="Tehran", slug="tehran")
        self.assertEqual(str(loc), "Tehran")

    def test_ad_archive_creation(self):
        cat = Category.objects.create(name="Cars", slug="vehicles")
        loc = Location.objects.create(loc_id="2", name="Mashhad", slug="mashhad")
        ad = AdArchive.objects.create(
            token="abc123",
            category=cat,
            location=loc,
            data={"title": "BMW", "price": 1000000}
        )
        self.assertEqual(ad.data["title"], "BMW")
        self.assertIsNotNone(ad.scraped_at)