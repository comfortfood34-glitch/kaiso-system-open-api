"""Kaiso System, server-side client for Python 3.10+."""
from datetime import datetime
from zoneinfo import ZoneInfo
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

    def _call(self, path, data=None, token=None, *, method=None, auth=None):
        headers = {"Accept": "application/json"}
        for key, value in (auth or {}).items():
            if not isinstance(value, str) or not value.strip() or value == "Bearer ":
                raise ValueError("Missing credential")
            headers[key] = value
        plugin = path.startswith(BOOK)
        if plugin:
            if not self._key:
                raise ValueError("Missing restaurant API key")
            headers["X-API-Key"] = self._key
        body = None
        if data is not None:
            if not isinstance(data, dict) or (method is None and (not isinstance(token, str) or not token.strip())):
                raise ValueError("Expected object and operation ID")
            if method is None:
                headers["Idempotency-Key" if plugin else "X-Idempotency-Key"] = token
            headers["Content-Type"] = "application/json"
            body = json.dumps(data, allow_nan=False).encode()
        conn = HTTPSConnection(self.host, self.port, timeout=15)
        try:
            conn.request(method or ("GET" if body is None else "POST"), path, body, headers)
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

    @staticmethod
    def _id(value):
        if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", value):
            raise ValueError("Invalid identifier")
        return value

    @staticmethod
    def _schedule(data, timezone):
        if not isinstance(data, dict) or type(data.get("guests")) is not int or data["guests"] < 1:
            raise ValueError("Positive party size required")
        zone = ZoneInfo(timezone)
        stamp = data["date"] + " " + data["time"]
        dt = datetime.strptime(stamp, "%Y-%m-%d %H:%M").replace(tzinfo=zone)
        if dt.strftime("%Y-%m-%d %H:%M") != stamp or dt <= datetime.now(zone) or datetime.fromtimestamp(dt.timestamp(), zone) != dt:
            raise ValueError("Invalid or past restaurant time")

    def reservation(self, code, restaurant_id, session):
        return self._call(f"/api/public/reservation/{self._id(code)}" + "?" + urlencode({"restaurant_id": restaurant_id}), None, method="GET", auth={"X-Session-Token": session})

    def cancel_reservation(self, code, restaurant_id, session, stepup):
        return self._call(f"/api/public/reservation/{self._id(code)}" + "?" + urlencode({"restaurant_id": restaurant_id}), {"action":"cancel"}, method="PATCH", auth={"X-Session-Token": session, "X-Stepup-Token": stepup})

    def reservations(self, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        return self._call(f"/api/reservations", None, method="GET", auth={"Authorization": "Bearer " + bearer})

    def slots(self, date, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        return self._call(f"/api/reservations/slots" + "?" + urlencode({"date": date}), None, method="GET", auth={"Authorization": "Bearer " + bearer})

    def set_slots(self, data, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        if type(data.get("max_slots")) is not int or data["max_slots"] < 1: raise ValueError("Positive limit required")
        return self._call(f"/api/reservations/slots", data, method="POST", auth={"Authorization": "Bearer " + bearer})

    def create_reservation(self, data, timezone, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        if not isinstance(data, dict) or not data or "override_capacity" in data or data.get("status", "confirmed") not in ("confirmed", "cancelled"): raise ValueError("Invalid fields")
        self._schedule(data, timezone)
        return self._call(f"/api/reservations", data, method="POST", auth={"Authorization": "Bearer " + bearer})

    def update_reservation(self, reservation_id, data, timezone, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        if not isinstance(data, dict) or not data or "override_capacity" in data or data.get("status", "confirmed") not in ("confirmed", "cancelled"): raise ValueError("Invalid fields")
        if {"date","time","guests"} & data.keys(): self._schedule(data, timezone)
        return self._call(f"/api/reservations/{self._id(reservation_id)}", data, method="PATCH", auth={"Authorization": "Bearer " + bearer})

    def no_show(self, reservation_id, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        return self._call(f"/api/admin/reservations/{self._id(reservation_id)}/mark-no-show", None, method="POST", auth={"Authorization": "Bearer " + bearer})

    def fulfilled(self, reservation_id, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        return self._call(f"/api/admin/reservations/{self._id(reservation_id)}/mark-fulfilled", None, method="POST", auth={"Authorization": "Bearer " + bearer})

    def tables(self, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        return self._call(f"/api/tables", None, method="GET", auth={"Authorization": "Bearer " + bearer})

    def table_status(self, table_id, status, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        if status not in ['available', 'occupied', 'reserved']: raise ValueError("Invalid status")
        return self._call(f"/api/tables/{self._id(table_id)}/status" + "?" + urlencode({"status": status}), None, method="PATCH", auth={"Authorization": "Bearer " + bearer})

    def kitchen(self, status, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        if status not in ['pending', 'preparing', 'ready', 'delivering', 'delivered', 'scheduled']: raise ValueError("Invalid status")
        return self._call(f"/api/orders/" + "?" + urlencode({"status": status}), None, method="GET", auth={"Authorization": "Bearer " + bearer})

    def order_status(self, order_id, status, bearer):
        if not isinstance(bearer, str) or not bearer.strip(): raise ValueError("Missing staff token")
        if status not in ['pending', 'preparing', 'ready', 'delivering', 'delivered', 'scheduled']: raise ValueError("Invalid status")
        return self._call(f"/api/orders/{self._id(order_id)}/status" + "?" + urlencode({"status": status}), None, method="PATCH", auth={"Authorization": "Bearer " + bearer})

    def track(self, order_id, restaurant_id):
        return self._call(f"/api/tracking/public/{self._id(order_id)}" + "?" + urlencode({"restaurant_id": restaurant_id}), None, method="GET", auth={})

    def save_address(self, restaurant_id, data):
        if not data.get("address", {}).get("street") or not data.get("phone"): raise ValueError("Address and phone required")
        return self._call(f"/api/public/customer/address/{self._id(restaurant_id)}", data, method="POST", auth={})
