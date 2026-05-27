import json
from channels.generic.websocket import AsyncWebsocketConsumer


class ScrapedAdsConsumer(AsyncWebsocketConsumer):
    """Handles live ad updates for an on‑demand search (by search_id)."""
    async def connect(self):
        self.search_id = self.scope['url_route']['kwargs']['search_id']
        self.group_name = f"search_{self.search_id}"

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send(text_data=json.dumps({
            "type": "connected",
            "search_id": self.search_id,
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def ad_scraped(self, event):
        """Handler for messages of type 'ad_scraped'."""
        await self.send(text_data=json.dumps({
            "type": "ad_scraped",
            "ad": event["ad"],
        }))


class WatchAdsConsumer(AsyncWebsocketConsumer):
    """Handles live ad updates for a saved watch (by watch_id)."""
    async def connect(self):
        self.watch_id = self.scope['url_route']['kwargs']['watch_id']
        self.group_name = f"watch_{self.watch_id}"

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send(text_data=json.dumps({
            "type": "connected",
            "watch_id": self.watch_id,
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def ad_scraped(self, event):
        
        await self.send(text_data=json.dumps({
            "type": "ad_scraped",
            "ad": event["ad"],
        }))

