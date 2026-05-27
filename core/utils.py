import requests
from core.constants import *
from collections import defaultdict
import logging
from requests.adapters import HTTPAdapter, Retry

logger = logging.getLogger(__name__)

def _build_session() -> requests.Session:
    session = requests.Session()


    retry_strategy = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "fa,en-US;q=0.9,en;q=0.8",
    })
    return session

_http_session = _build_session()


def get_request(url: str, timeout: int = 30) -> requests.Response:
    """
    Perform a GET request with automatic retries and error logging.
    
    Returns:
        requests.Response object on success.
    
    Raises:
        requests.RequestException on failure after retries.
    """
    logger.debug("GET %s", url)
    try:
        response = _http_session.get(url, timeout=timeout)
        response.raise_for_status()
        return response
    except requests.RequestException as exc:
        logger.error("GET %s failed: %s", url, exc)
        raise


def post_request(url: str, payload: dict, timeout: int = 30) -> requests.Response:
    """
    Perform a POST request (JSON payload) with automatic retries and
    error logging.
    
    Returns:
        requests.Response object on success.
    
    Raises:
        requests.RequestException on failure after retries.
    """
    logger.debug("POST %s with payload size %d bytes", url, len(str(payload)))
    try:
        response = _http_session.post(url, json=payload, timeout=timeout)
        response.raise_for_status()
        return response
    except requests.RequestException as exc:
        logger.error("POST %s failed: %s", url, exc)
        raise


def nested_dict():
    return defaultdict(nested_dict)


def convert_defaultdict(obj):
    """Recursively convert defaultdict to dict and handle nested structures."""
    if isinstance(obj, defaultdict):
        obj = dict(obj)
    if isinstance(obj, dict):
        return {k: convert_defaultdict(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_defaultdict(item) for item in obj]
    else:
        return obj


