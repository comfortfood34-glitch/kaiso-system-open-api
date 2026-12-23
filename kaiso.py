"""Kaiso System, server-side client for Python 3.10+."""
import json
import re
from http.client import HTTPSConnection
from urllib.parse import urlsplit, urlencode

BOOK = "/api/plugins/external-site/reservations"


class Kaiso:
    def __init__(self, origin, api_key=None):
        url = urlsplit(origin)
        if (url.scheme != "https" or not url.hostname or url.username is not None
                or url.path not in ("", "/") or url.query or url.fragment):
            raise ValueError("Expected HTTPS origin")
        self.host, self.port, self._key = url.hostname, url.port, api_key

    def _call(self, path, data=None, token=None):
        headers = {"Accept": "application/json"}
        plugin = path.startswith(BOOK)
        if plugin:
            if not self._key:
                raise ValueError("Missing restaurant API key")
            headers["X-API-Key"] = self._key
        body = None
        if data is not None:
            if not isinstance(data, dict) or not isinstance(token, str) or not token.strip():
                raise ValueError("Expected object and operation ID")
            headers["Idempotency-Key" if plugin else "X-Idempotency-Key"] = token
            headers["Content-Type"] = "application/json"
            body = json.dumps(data, allow_nan=False).encode()
        conn = HTTPSConnection(self.host, self.port, timeout=15)
        try:
            conn.request("GET" if body is None else "POST", path, body, headers)
            response = conn.getresponse()
            if not 200 <= response.status < 300:
                raise RuntimeError(f"Kaiso HTTP {response.status}")
            return json.loads(response.read())
        finally:
            conn.close()

    def menu(self, restaurant):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", restaurant):
            raise ValueError("Invalid restaurant ID")
        return self._call("/api/public/menu/" + restaurant)

    def availability(self, date, guests=1):
        return self._call(BOOK + "/availability?" + urlencode(dict(date=date, guests=guests)))

    def reserve(self, data, token):
        if not data or data.get("policy_accepted") is not True:
            raise ValueError("Customer acceptance required")
        return self._call(BOOK, data, token)

    def order(self, data, token):
        if not data or not data.get("restaurant_id") or not data.get("items"):
            raise ValueError("Missing restaurant or items")
        return self._call("/api/public/order", data, token)
