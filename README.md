# Kaiso System Open API

Server-side clients for restaurant storefronts using Kaiso System. Preview 0.1.0.
Apache-2.0 covers this SDK. The hosted service and restaurant data are separate.
No third-party dependencies. Copy kaiso.py (Python 3.10+) or kaiso.mjs (Node 22+)
next to your server code. Use a trusted HTTPS origin without /api or a tenant path.

## Read the menu
Set KAISO_ORIGIN and RESTAURANT_ID in your server environment.
The optional KAISO_KEY is issued by the restaurant for the external site plugin.
Never expose it to browsers or accept the origin from a customer.

```python
import os
from kaiso import Kaiso

api = Kaiso(os.environ["KAISO_ORIGIN"], os.getenv("KAISO_KEY"))
menu = api.menu(os.environ["RESTAURANT_ID"])
```

```js
import {Kaiso} from './kaiso.mjs';
const api = new Kaiso(process.env.KAISO_ORIGIN, process.env.KAISO_KEY);
const menu = await api.menu(process.env.RESTAURANT_ID);
```

## Integration contract

| Method | HTTP path | Inputs |
| --- | --- | --- |
| menu(id) | GET /api/public/menu/{id} | Restaurant identifier |
| availability(date, guests) | GET /api/plugins/external-site/reservations/availability | Local YYYY-MM-DD and positive party size. Requires plugin key |
| reserve(data, token) | POST /api/plugins/external-site/reservations | Key plus Idempotency-Key |
| order(data, token) | POST /api/public/order | X-Idempotency-Key |

For reservations, query availability first. Supply customer_name, customer_phone,
date, time (HH:MM), guests and policy_accepted. Set the last field to true only
after actual acceptance. The restaurant is determined by the key.

For orders, pass the checkout JSON from your authorized storefront including
restaurant_id, customer_name, customer_phone, items, order_type and payment_method.
Item options, payment rules and delivery coordinates depend on the deployment.
The client forwards the object without calculating prices or processing payment.

```python
# Use only with a configured test tenant and validated checkout data.
def submit_checkout(api, checkout, operation_id):
    return api.order(checkout, operation_id)
```

```js
// Persist the operation ID with the booking before calling this function.
export async function submitBooking(api, booking, operationId) {
  return api.reserve(booking, operationId);
}
```

Use a fresh UUID per operation. Keep it stable for the same payload.
Writes may create real orders or bookings. Check uncertain outcomes before
retrying. Never reuse IDs for changed requests. HTTP failures raise exceptions.
Successful calls return parsed JSON. Redirects are refused. No automatic retries.

## Local verification

Run `python -m unittest` and `node --test test_kaiso.mjs`.
Tests use synthetic data and mocked HTTP. Live compatibility remains unverified.
Contributions should include regression tests and exclude keys and customer data.
