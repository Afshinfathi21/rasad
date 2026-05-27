
import asyncio
import json
import logging
import uuid
import os
from typing import Optional, Dict, List, Any

import aiohttp
from aiohttp import ClientTimeout, ClientSession, TCPConnector
from asgiref.sync import sync_to_async
from django.conf import settings

from listings.models import AdArchive, Category, Location
from core.constants import *
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)


class AsyncDivarScraper:
    """
    Fully asynchronous Divar spider replacement.
    Fetches search pages concurrently, extracts ad tokens,
    then scrapes each ad detail with controlled parallelism.
    """

    # Divar endpoints
    SEARCH_URL = divar_products_list_api
    DETAIL_URL = divar_product_api

    # Base payload (same as original spider)
    BASE_PAYLOAD = products_list_payload

    # Default request headers (rotating User‑Agent is recommended)
    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Content-Type": "application/json",
        "Accept-Encoding": "gzip, deflate",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "fa,en-US;q=0.9,en;q=0.8",
    }

    def __init__(
        self,
        city_id: str,
        category_slug: str,
        category_pk: int,
        filters: Optional[Dict[str, Any]] = None,
        concurrency: int = 5,
        max_pages: int = 0,            # 0 = unlimited
        request_delay: float = 1.0,    # seconds between detail requests
        timeout: int = 30,
        proxy: Optional[str] = None,   # e.g. "http://user:pass@host:port"
        json_storage_dir: Optional[str] = None,
        channel_group_name: Optional[str] = None,
        exclude_tokens:set=None
        
    ):
        """
        :param city_id: Divar city ID
        :param category_slug: category slug (e.g. 'apartment-rent')
        :param category_pk: Django primary key of the Category model
        :param filters: additional search filters (nested dict)
        :param concurrency: max simultaneous detail requests
        :param max_pages: stop after N pages (0 = all)
        :param request_delay: pause between detail fetches (anti‑ban)
        :param timeout: HTTP request timeout in seconds
        :param proxy: optional proxy URL
        :param json_storage_dir: directory for storing ad JSON files
        """
        self.city_id = city_id
        self.category_slug = category_slug
        self.category_pk = category_pk
        self.filters = filters or {}

        self.concurrency = concurrency
        self.max_pages = max_pages
        self.request_delay = request_delay
        self.timeout = timeout
        self.proxy = proxy
        self.json_storage_dir = json_storage_dir or os.path.join(settings.BASE_DIR, "data", "divar_ads")
        self.channel_group_name = channel_group_name

        # Internal state
        self._seen_tokens = exclude_tokens
        self._semaphore = asyncio.Semaphore(concurrency)
        self._session: Optional[ClientSession] = None         
        self._file_locks: dict[str, asyncio.Lock] = {}


    async def run(self) -> dict:
        """
        Execute the full scrape and return statistics.
        """
        stats = {"pages": 0, "ads_saved": 0, "errors": 0}

        connector = TCPConnector(limit=self.concurrency * 2, force_close=False)
        timeout = ClientTimeout(total=self.timeout)
        headers = self.DEFAULT_HEADERS.copy()

        async with ClientSession(
            connector=connector,
            timeout=timeout,
            headers=headers,
            cookies=None,                     
        ) as session:
            self._session = session


            tokens = []
            page = 1
            search_uid = str(uuid.uuid4())
            last_post_date = None

            while True:
                logger.info(f"Fetching search page {page}")
                page_data = await self._fetch_search_page(search_uid, page, last_post_date)
                stats["pages"] += 1

                if not page_data:
                    break

                for widget in page_data.get("list_widgets", []):
                    if widget.get("widget_type") != "POST_ROW":
                        continue
                    token = widget.get("data", {}).get("token")
                    if token and token not in self._seen_tokens:
                        self._seen_tokens.add(token)
                        tokens.append(token)

                pagination = page_data.get("pagination", {})
                if not pagination.get("has_next_page", False):
                    logger.info("No more pages.")
                    break

                next_data = pagination.get("data", {})
                page = next_data.get("page", page + 1)
                search_uid = next_data.get("search_uid", search_uid)
                last_post_date = next_data.get("last_post_date")

                if self.max_pages and stats["pages"] >= self.max_pages:
                    logger.info(f"Reached max pages limit ({self.max_pages}).")
                    break

            logger.info(f"Collected {len(tokens)} tokens from {stats['pages']} pages.")

            tasks = [self._scrape_one_ad(token) for token in tokens]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for res in results:
                if isinstance(res, Exception):
                    stats["errors"] += 1
                    logger.error(f"Scrape task failed: {res}")
                else:
                    stats["ads_saved"] += 1

        return stats


    async def _fetch_search_page(self, search_uid: str, page: int, last_post_date=None) -> Optional[dict]:
        """POST to the search API and return the JSON body or None."""
        payload = self._build_payload(page, search_uid, last_post_date)

        try:
            async with self._session.post(
                self.SEARCH_URL,
                json=payload,
                proxy=self.proxy,
            ) as resp:
                resp.raise_for_status()
                return await resp.json()
        except Exception as e:
            logger.error(f"Search page {page} failed: {e}")
            return None

    def _build_payload(self, page: int, search_uid: str, last_post_date=None) -> dict:
        """Construct the search request payload (same logic as original spider)."""
        payload = json.loads(json.dumps(self.BASE_PAYLOAD))  
        payload["city_ids"] = [self.city_id]
        payload["pagination_data"]["page"] = page
        payload["pagination_data"]["search_uid"] = search_uid
        if last_post_date is not None:
            payload["pagination_data"]["last_post_date"] = last_post_date
        else:
            payload["pagination_data"].pop("last_post_date", None)

        payload["search_data"]["form_data"]["data"]["category"]["str"]["value"] = self.category_slug

        data = payload["search_data"]["form_data"]["data"]
        data.update(self.filters)
        return payload

    async def _scrape_one_ad(self, token: str):
        """Fetch details for one ad and save it."""
        async with self._semaphore:

            await asyncio.sleep(self.request_delay)
            return await self._fetch_and_save_detail(token)
    

    
    async def _append_item_to_file(self, item: dict):
        """Append one ad to category_name.json (JSON array) in a thread‑safe way."""
        slug = item.get("category_slug", "unknown")
        os.makedirs(self.json_storage_dir, exist_ok=True)
        file_path = os.path.join(self.json_storage_dir, f"{slug}.json")

        if slug not in self._file_locks:
            self._file_locks[slug] = asyncio.Lock()

        async with self._file_locks[slug]:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                None,
                self._write_item_to_json_array,
                file_path,
                item
            )

    @staticmethod
    def _write_item_to_json_array(file_path: str, item: dict):
        """Read existing JSON array, append the new item, write back."""
        import json

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                    if not isinstance(data, list):
                        data = []
                except json.JSONDecodeError:
                    data = []
        else:
            data = []

        data.append(item)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


    async def _fetch_and_save_detail(self, token: str):
        """Fetch details for one ad, save to DB and append to category JSON file."""
        url = self.DETAIL_URL.format(token)
        try:
            async with self._session.get(url, proxy=self.proxy) as resp:
                resp.raise_for_status()
                data = await resp.json()
        except Exception as e:
            logger.error(f"Detail fetch for {token} failed: {e}")
            raise

        def widget_value(section_name, widget_type, target_title=None):
            for section in data.get("sections", []):
                if section.get("section_name") != section_name:
                    continue
                for widget in section.get("widgets", []):
                    if widget.get("widget_type") != widget_type:
                        continue
                    wdata = widget.get("data", {})
                    if target_title and wdata.get("title") != target_title:
                        continue
                    return wdata.get("value")
            return None

        title = (
            data.get("seo", {}).get("web_info", {}).get("title")
            or data.get("share", {}).get("title")
            or ""
        )
        description = data.get("seo", {}).get("post_seo_schema", {}).get("description", "")
        price = data.get("webengage", {}).get("price")
        price_str = widget_value("LIST_DATA", "UNEXPANDABLE_ROW", "قیمت")
        images = []
        for section in data.get("sections", []):
            if section.get("section_name") == "IMAGE":
                for widget in section.get("widgets", []):
                    if widget.get("widget_type") == "IMAGE_CAROUSEL":
                        items = widget.get("data", {}).get("items", [])
                        images = [item["image"]["url"] for item in items if "image" in item]
                        break
        city_name = data.get("seo", {}).get("web_info", {}).get("city_persian", "")
        district = data.get("seo", {}).get("web_info", {}).get("district_persian", "")
        divar_city_id = data.get("city", {}).get("city_id")
        status = widget_value("LIST_DATA", "UNEXPANDABLE_ROW", "وضعیت")

        item = {
            "token": token,
            "title": title,
            "description": description,
            "price": price,
            "price_str": price_str,
            "images": images,
            "category_id": self.category_pk,
            "location_id": divar_city_id,
            "category_slug": self.category_slug,
            "city": city_name,
            "district": district,
            "status": status,
            "link": f"https://divar.ir/v/{token}",
        }

        await self._save_to_db(item)          
        await self._append_item_to_file(item) 
        await self._push_to_websocket(item)


    async def _push_to_websocket(self, item: dict):
        if not self.channel_group_name:
            print("DEBUG: No channel_group_name set; skipping WebSocket push")
            return
        print(f"DEBUG: Pushing to group {self.channel_group_name}: token {item['token']}")
        channel_layer = get_channel_layer()
        if channel_layer:
            await channel_layer.group_send(
                self.channel_group_name,
                {"type": "ad_scraped", "ad": item}
            )
            print("DEBUG: group_send completed")
        else:
            print("ERROR: Channel layer is not available!")

    @sync_to_async
    def _save_to_db(self, item: dict):
        """Save one ad to the database – no JSON file path needed."""
        token = item["token"]
        try:
            category = Category.objects.get(pk=item["category_id"])
            location = Location.objects.get(loc_id=str(item["location_id"]))
        except (Category.DoesNotExist, Location.DoesNotExist) as e:
            logger.error(f"Missing FK for {token}: {e}")
            return

        data_payload = {
            "title": item.get("title", ""),
            "description": item.get("description", ""),
            "price": item.get("price"),
            "price_str": item.get("price_str"),
            "images": item.get("images", []),
            "category_slug": item.get("category_slug"),
            "city": item.get("city"),
            "district": item.get("district"),
            "status": item.get("status"),
            "link": item.get("link"),
        }

        AdArchive.objects.update_or_create(
            token=token,
            defaults={
                "category": category,
                "location": location,
                "data": data_payload,
            },
        )
