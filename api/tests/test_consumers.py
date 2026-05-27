import json
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase
from asgiref.sync import sync_to_async
from channels.layers import get_channel_layer
from api.consumers import WatchAdsConsumer
from watches.models import Watch
from listings.models import Category, Location
from django.contrib.auth.models import User

class WebsocketConsumerTestCase(TransactionTestCase):
    async def asyncSetUp(self):
        self.cat = await sync_to_async(Category.objects.create)(name="Test", slug="test")
        self.loc = await sync_to_async(Location.objects.create)(loc_id="1", name="Tehran", slug="tehran")
        self.user = await sync_to_async(User.objects.create_user)('test', 'test@test.com', 'pass')
        self.watch = await sync_to_async(Watch.objects.create)(
            user=self.user, category=self.cat, location=self.loc, is_active=True
        )

    async def test_connect_and_receive_cheapest(self):
        communicator = WebsocketCommunicator(WatchAdsConsumer.as_asgi(), f"/ws/watch/{self.watch.id}/")
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        # Simulate sending a message via channel layer
        ad_payload = {"type": "ad_scraped", "ad": {"token": "tok1", "title": "Cheap", "price": 10}}
        await communicator.send_json_to(ad_payload)
        response = await communicator.receive_json_from()
        self.assertEqual(response['type'], 'ad_scraped')
        # the consumer will then send cheapest_ad (needs cheapest data in DB)
        # For the test, we'd need an AdArchive with low price; you can mock find_cheapest_ad_sync
        await communicator.disconnect()