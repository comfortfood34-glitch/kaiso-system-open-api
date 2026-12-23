[![Kaiso System · Restaurant operations · KDS · WhatsApp · Karol](docs/kaiso-en.svg)](docs/operations.md)

[![Python](https://img.shields.io/badge/Python-3.10%2B-15514b)](kaiso.py) [![Node](https://img.shields.io/badge/Node.js-22%2B-15514b)](kaiso.mjs) [![OpenAPI](https://img.shields.io/badge/OpenAPI-3.0.3-ec8051)](docs/openapi.json) [![Apache](https://img.shields.io/badge/License-Apache_2.0-15383b)](LICENSE)

**English** · [Português](docs/pt.md) · [Español](docs/es.md)　 |　 [Examples](examples) · [API](#integration-contract) · [Changelog](CHANGELOG.md)

# Kaiso System Open API

Connect a restaurant storefront to Kaiso System from Python or Node.js. Read menus, check table availability and send orders or reservations. Both clients use the standard library and keep restaurant credentials on the server.

## Restaurant operations

Manage reservations, table status, kitchen orders and delivery tracking from your server. The Kaiso kitchen display system (KDS) receives order updates. When WhatsApp is connected, Karol can assist customers and the platform can send confirmations and status messages. The SDK does not connect a WhatsApp number or stream kitchen events directly.

- Check availability, book, look up or cancel with customer verification. Staff can reschedule, confirm, set daily limits and record attendance or no-shows.
- Save authorized addresses and track preparation, dispatch and delivery. A map and ETA depend on configuration and available driver data.
- Check table status. Use the optional Python SQLite queue to call the next party that fits. The queue stays on one machine.

[SDK · 19 operations](docs/operations.md) · [OpenAPI](docs/openapi.json)

## Try a complete checkout locally

Clone the project. The demo requires Python 3.10+, Node.js 22+ and OpenSSL 1.1.1+ on PATH. No account or real customer details are needed.

```sh
git clone https://github.com/comfortfood34-glitch/kaiso-system-open-api.git
cd kaiso-system-open-api
python3 demo.py
```

Open the loopback URL printed in your terminal. Select an operation, edit the synthetic JSON and click **Run locally**. Repeat an order to see the same ID. Change its quantity while keeping the ID to trigger a conflict. Stop with Ctrl+C to clear the data.

| Explore | What you get |
|---|---|
| Local homepage | Offline interactive sandbox with editable requests |
| /swagger | Optional Swagger UI loaded from jsDelivr. Read-only reference |
| /openapi.json | [Portable contract](docs/openapi.json) with 19 operations |
| [Python](examples/checkout.py) · [Node.js](examples/checkout.mjs) | End-to-end synthetic checkout scripts run by demo.py |

The local server simulates a restaurant. Its response shapes and validation rules are illustrative. No live tenant has been certified. Apache-2.0 covers this SDK. The hosted service and restaurant data are separate.

## Install from source

From the checkout run `python3 -m pip install .` inside a virtual environment. For Node.js run `npm install /absolute/path/to/kaiso-system-open-api` in your app and import Kaiso from `kaiso-system-open-api`. Alternatively copy kaiso.py or kaiso.mjs next to your code as shown below. Configure a trusted HTTPS origin without a path.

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

```sh
python3 -m unittest
node --test test_kaiso.mjs
python3 demo.py --test
```

The first two commands run 47 local checks. The last starts a temporary local TLS server and checks both clients, order replay and conflict detection. No production calls.

[Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Apache 2.0](LICENSE)
