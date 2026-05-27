import asyncio
from django.test import TestCase
from unittest.mock import AsyncMock, patch
from listings.scraper import AsyncDivarScraper
from listings.models import Location,Category

class ScraperTestCase(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="Test", slug="testcat")
        self.loc = Location.objects.create(loc_id="1", name="Tehran", slug="tehran")
        self.scraper = AsyncDivarScraper(
            city_id="1",
            category_slug="testcat",
            category_pk=self.cat.pk,
            filters={},
            max_pages=1,
            concurrency=1,
            request_delay=0,
            channel_group_name=None,
            exclude_tokens=set()
        )

    @patch('aiohttp.ClientSession.post')
    @patch('aiohttp.ClientSession.get')
    def test_search_and_detail(self, mock_get, mock_post):
        # Mock search page response
        mock_post_response = AsyncMock()
        mock_post_response.status = 200
        mock_post_response.json = AsyncMock(return_value={
            "list_widgets": [
                {"widget_type": "POST_ROW", "data": {"token": "tokA"}},
                {"widget_type": "POST_ROW", "data": {"token": "tokB"}}
            ],
            "pagination": {"has_next_page": False}
        })
        mock_post.return_value.__aenter__.return_value = mock_post_response

        # Mock detail responses
        mock_get_response = AsyncMock()
        mock_get_response.status = 200
        mock_get_response.json = AsyncMock(return_value={
            "seo": {
                "web_info": {"title": "Ad 1", "city_persian": "Tehran"},
                "post_seo_schema": {"description": "desc1"}
            },
            "webengage": {"price": 1000},
            "sections": [],
            "city": {"city_id": 1}
        })
        mock_get.return_value.__aenter__.return_value = mock_get_response

        tokens = asyncio.run(self.scraper._fetch_search_page(
            search_uid="uid", page=1
        ))
        self.assertEqual(len(tokens), 2)
        # The full run method would save to DB; we can test it similarly.