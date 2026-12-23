# Server SDK reference · 0.3.0

Use the same method names in Python and Node.js. Pass credentials only from trusted server code. Each call returns decoded JSON. All writes below affect the selected environment immediately.

| Call | HTTP | Access |
|---|---|---|
| `menu(restaurant)` | GET /api/public/menu/{restaurant} | public |
| `availability(date, guests)` | GET /api/plugins/external-site/reservations/availability | plugin |
| `reserve(data, token)` | POST /api/plugins/external-site/reservations | plugin + operation ID |
| `order(data, token)` | POST /api/public/order | public + operation ID |
| `reservation(code, restaurant_id, session)` | `GET /api/public/reservation/{code}` | session |
| `cancel_reservation(code, restaurant_id, session, stepup)` | `PATCH /api/public/reservation/{code}` | step |
| `reservations(bearer)` | `GET /api/reservations` | staff |
| `slots(date, bearer)` | `GET /api/reservations/slots` | staff |
| `set_slots(data, bearer)` | `POST /api/reservations/slots` | staff |
| `create_reservation(data, timezone, bearer)` | `POST /api/reservations` | staff |
| `update_reservation(reservation_id, data, timezone, bearer)` | `PATCH /api/reservations/{reservation_id}` | staff |
| `no_show(reservation_id, bearer)` | `POST /api/admin/reservations/{reservation_id}/mark-no-show` | staff |
| `fulfilled(reservation_id, bearer)` | `POST /api/admin/reservations/{reservation_id}/mark-fulfilled` | staff |
| `tables(bearer)` | `GET /api/tables` | staff |
| `table_status(table_id, status, bearer)` | `PATCH /api/tables/{table_id}/status` | staff |
| `kitchen(status, bearer)` | `GET /api/orders/` | staff |
| `order_status(order_id, status, bearer)` | `PATCH /api/orders/{order_id}/status` | staff |
| `track(order_id, restaurant_id)` | `GET /api/tracking/public/{order_id}` | public |
| `save_address(restaurant_id, data)` | `POST /api/public/customer/address/{restaurant_id}` | public |

## Getting started

Use a **server-side** Kaiso client. Obtain a restaurant-scoped staff access token through your existing staff login and pass the raw value as bearer. Never expose it to browsers. Session is the customer's X-Session-Token. Step also requires a fresh X-Stepup-Token from the existing verification flow. The plugin API key is separate. This SDK does not issue credentials.

### Reservations

Use availability and reserve for storefront bookings. Use reservation and cancel_reservation with the public confirmation code. Cancellation sends only the cancel action. For staff operations use the internal reservation ID from reservations(). Supply a trusted IANA timezone such as Europe/Madrid and install timezone data on the host.

```python
# In an authorized server request after checking capacity
slot = {"date": "2030-05-01", "time": "20:00", "guests": 3}
api.update_reservation(internal_id, slot, "Europe/Madrid", bearer)
```

```js
const slot = {date:"2030-05-01", time:"20:00", guests:3};
await api.update_reservation(internalId, slot, "Europe/Madrid", bearer);
```

Schedule changes require all three fields. Check restaurant hours and capacity before submitting. The staff PATCH does not atomically recheck capacity. Serialize competing changes on your backend. For notes or confirmation, send only notes or status (confirmed or cancelled). Use fulfilled and no_show only after staff review. No-show can affect future booking eligibility. Slot limits are per date. Always use a positive integer max_slots. Staff creation requires customer_name, customer_phone, date, time and guests.

### Kitchen, messages and delivery

Filter kitchen by pending, preparing or ready. Results are one page, not a live subscription. Changes through order_status may trigger real kitchen events and customer notifications. Acceptable SDK states include pending, scheduled, preparing, ready, delivering and delivered. Check the current state and payment first. Kaiso handles WhatsApp when configured. No direct messaging or WhatsApp login is included.

For delivery orders use the restaurant's validated delivery_address, delivery_lat and delivery_lng. To save an address to an existing profile, verify phone ownership and obtain consent on your server first. Pass phone, address containing street, and optional set_default. The address and tracking routes do not establish caller ownership. Never expose them as unrestricted proxies. Authorize the customer and restaurant before calling track, return only the fields needed and never log raw responses. ETA, queue position and map data depend on the restaurant and driver.

### Tables and local waitlist

Use tables and table_status (available, reserved, occupied) for the restaurant. The separate Python queue stores anonymous tickets in a private SQLite file. The next group is the oldest that fits. Recheck the real table before seating. Local operations never send WhatsApp messages or update cloud tables.

```python
from kaiso_queue import Waitlist
queue = Waitlist("host.db", "demo")
try:
    ticket = queue.join(3)
    print(queue.pending())
    called = queue.call_next(4)
    if called:
        queue.transition(called, "seated", "T4")
        queue.transition(called, "finished")
finally:
    queue.close()
```

Return a called party to waiting or mark a waiting/called ticket cancelled. Keep the database outside the web root. The local queue has no multi-device sync.
