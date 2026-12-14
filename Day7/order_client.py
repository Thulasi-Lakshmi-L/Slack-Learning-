import os
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def build_session():
    # Retry transient network errors and common temporary server responses.
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        raise_on_status=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    return session


def get_order(order_id: str):
    base = os.getenv("MULESOFT_API_BASE_URL", "").rstrip("/")
    api_key = os.getenv("MULESOFT_API_KEY", "")
    if base:
        url = f"{base}/orders/{order_id}"
        headers = {"Accept": "application/json"}
        if api_key:
            headers["x-api-key"] = api_key
    else:
        # Local mock ERP endpoint for the lab; replace with MuleSoft base URL later.
        port = os.getenv("PORT", "3000")
        url = f"http://127.0.0.1:{port}/mock-mulesoft/orders/{order_id}"
        headers = {"Accept": "application/json"}

    session = build_session()
    response = session.get(url, headers=headers, timeout=(3.05, 8))
    response.raise_for_status()
    return response.json()
