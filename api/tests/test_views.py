from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from listings.models import Category, Location, AdArchive
from watches.models import Watch
from unittest.mock import patch, MagicMock,AsyncMock
class APITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='test', password='test')
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

        self.cat = Category.objects.create(name="Car", slug="vehicles")
        self.loc = Location.objects.create(loc_id="1", name="Tehran", slug="tehran")
        self.ad = AdArchive.objects.create(
            token="ad1", category=self.cat, location=self.loc,
            data={"title": "BMW", "price": 5000000}
        )

    def test_categories_list(self):
        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_locations_list(self):
        response = self.client.get('/api/locations/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    @patch('core.utils.post_request')
    def test_get_filters(self, mock_post):
        mock_post.return_value.raise_for_status.return_value = None
        mock_post.return_value.json.return_value = {
            "page": {"widget_list": [{"widget_type": "TITLE_ROW"}]}
        }
        response = self.client.get('/api/filters/?category_slug=vehicles&location_id=1')
        self.assertEqual(response.status_code, 200)

    @patch('listings.tasks.run_async_divar_scraper.delay')
    def test_search_endpoint(self, mock_task):
        response = self.client.post('/api/search/', {
            "category_slug": "vehicles",
            "location_id": "1",
            "filters": {}
        }, format='json')
        self.assertEqual(response.status_code, 202)
        self.assertIn('search_id', response.data)
        mock_task.assert_called_once()

    def test_ad_list(self):
        response = self.client.get('/api/ads/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 1)

    def test_ad_detail(self):
        response = self.client.get('/api/ads/ad1/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['data']['title'], 'BMW')

    def test_watch_crud(self):
        # Create
        response = self.client.post('/api/watches/', {
            "category": self.cat.pk,
            "location": self.loc.pk,
            "price": "1000000-5000000",
            "is_active": True
        })
        self.assertEqual(response.status_code, 201)
        watch_id = response.data['id']
        # List
        response = self.client.get('/api/watches/')
        self.assertEqual(len(response.data), 1)
        # Retrieve
        response = self.client.get(f'/api/watches/{watch_id}/')
        self.assertEqual(response.data['price'], "1000000-5000000")
        # Update
        response = self.client.patch(f'/api/watches/{watch_id}/', {"is_active": False})
        self.assertFalse(response.data['is_active'])
        # Delete
        response = self.client.delete(f'/api/watches/{watch_id}/')
        self.assertEqual(response.status_code, 204)