from django.test import TestCase
from unittest.mock import patch, MagicMock,AsyncMock
from watches.tasks import check_single_watch, build_filters_from_watch
from watches.models import Watch
from listings.models import Category, Location

class WatchTaskTestCase(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="Car", slug="vehicles")
        self.loc = Location.objects.create(loc_id="1", name="Tehran", slug="tehran")
        self.watch = Watch.objects.create(
            category=self.cat, location=self.loc, price="100-500", is_active=True
        )

    @patch('watches.tasks.AsyncDivarScraper')
    def test_check_single_watch_scrapes_and_updates(self, mock_scraper_cls):
        mock_scraper = MagicMock()
        mock_scraper.run = AsyncMock(return_value=["new_token1"])
        mock_scraper_cls.return_value = mock_scraper

        check_single_watch.apply(args=[self.watch.id])
        self.watch.refresh_from_db()
        self.assertEqual(self.watch.seen_tokens, ["new_token1"])
        self.assertIsNotNone(self.watch.last_checked)

    def test_build_filters_from_watch(self):
        filters = build_filters_from_watch(self.watch)
        self.assertIn('price', filters)
        self.assertEqual(filters['price']['number_range']['minimum'], 100)
        self.assertEqual(filters['price']['number_range']['maximum'], 500)