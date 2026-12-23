import os
from kaiso import Kaiso

api = Kaiso(os.environ["KAISO_ORIGIN"], os.environ["KAISO_KEY"])
if api.host != "localhost": raise SystemExit("Local demo only")
print(api.menu("demo"))
print(api.availability("2030-05-01", 2))
booking = dict(customer_name="Demo", customer_phone="+000000000", date="2030-05-01",
               time="20:00", guests=2, policy_accepted=True)
print(api.reserve(booking, "demo-py-book"))
cart = dict(restaurant_id="demo", items=[dict(product_id="rice", quantity=1)],
            customer_name="Demo", customer_phone="+000000000",
            order_type="pickup", payment_method="cash")
print(api.order(cart, "demo-py-cart"))
