const book = '/api/plugins/external-site/reservations';

export class Kaiso {
  #origin;
  #key;
  constructor(origin, apiKey) {
    const url = new URL(origin);
    if (url.protocol !== 'https:' || url.href !== url.origin + '/') {
      throw Error('Expected HTTPS origin');
    }
    this.#origin = url.origin;
    this.#key = apiKey;
  }

  async #call(path, data, token, method, auth = {}) {
    const headers = {Accept: 'application/json'};
    for (const [key, value] of Object.entries(auth)) {
      if (typeof value !== 'string' || !value.trim() || value === 'Bearer ') throw Error('Missing credential');
      headers[key] = value;
    }
    const plugin = path.startsWith(book);
    if (plugin) {
      if (!this.#key) throw Error('Missing restaurant API key');
      headers['X-API-Key'] = this.#key;
    }
    if (data !== undefined) {
      if (!data || typeof data !== 'object' || Array.isArray(data) ||
          (!method && (typeof token !== 'string' || !token.trim()))) throw Error('Expected object and operation ID');
      if (!method) headers[plugin ? 'Idempotency-Key' : 'X-Idempotency-Key'] = token;
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(this.#origin + path, {
      method: method || (data === undefined ? 'GET' : 'POST'),
      headers, body: JSON.stringify(data), redirect: 'error',
      signal: AbortSignal.timeout(15000)
    });
    if (!res.ok) throw Error('Kaiso HTTP ' + res.status);
    return res.json();
  }

  menu(restaurant) {
    if (typeof restaurant !== 'string' || !/^[a-zA-Z0-9_-]+$/.test(restaurant))
      throw Error('Invalid restaurant ID');
    return this.#call('/api/public/menu/' + restaurant);
  }

  availability(date, guests = 1) {
    return this.#call(book + '/availability?' + new URLSearchParams({date, guests}));
  }

  reserve(data, token) {
    if (data?.policy_accepted !== true) throw Error('Customer acceptance required');
    return this.#call(book, data, token);
  }

  order(data, token) {
    if (!data?.restaurant_id || !data.items?.length) throw Error('Missing restaurant or items');
    return this.#call('/api/public/order', data, token);
  }

  #id(value) {
    if (typeof value !== 'string' || !/^[a-zA-Z0-9_-]+$/.test(value)) throw Error('Invalid identifier');
    return value;
  }

  #schedule(data, timezone) {
    if (!timezone || !Number.isInteger(data?.guests) || data.guests < 1) throw Error('Timezone and positive party size required');
    const stamp = data.date + 'T' + data.time;
    const instant = new Date(stamp + ':00Z');
    if (!Number.isFinite(+instant) || instant.toISOString().slice(0,16) !== stamp) throw Error('Invalid date');
    const format = new Intl.DateTimeFormat('sv-SE', {timeZone:timezone, dateStyle:'short', timeStyle:'short', hourCycle:'h23'});
    const local = d => format.format(d).replace(' ', 'T');
    const offset = Date.parse(local(instant) + ':00Z') - instant;
    const valid = [-3600000,0,3600000].some(delta => local(new Date(+instant-offset+delta)) === stamp);
    if (!valid || stamp <= local(new Date())) throw Error('Invalid or past restaurant time');
  }

  reservation(code, restaurant_id, session) {
    return this.#call(`/api/public/reservation/${this.#id(code)}` + '?' + new URLSearchParams({restaurant_id}), undefined, undefined, "GET", {"X-Session-Token": session});
  }

  cancel_reservation(code, restaurant_id, session, stepup) {
    return this.#call(`/api/public/reservation/${this.#id(code)}` + '?' + new URLSearchParams({restaurant_id}), {"action":"cancel"}, undefined, "PATCH", {"X-Session-Token": session, "X-Stepup-Token": stepup});
  }

  reservations(bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    return this.#call(`/api/reservations`, undefined, undefined, "GET", {"Authorization": "Bearer " + bearer});
  }

  slots(date, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    return this.#call(`/api/reservations/slots` + '?' + new URLSearchParams({date}), undefined, undefined, "GET", {"Authorization": "Bearer " + bearer});
  }

  set_slots(data, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    if (!Number.isInteger(data?.max_slots) || data.max_slots < 1) throw Error('Positive limit required');
    return this.#call(`/api/reservations/slots`, data, undefined, "POST", {"Authorization": "Bearer " + bearer});
  }

  create_reservation(data, timezone, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    if (!data || !Object.keys(data).length || 'override_capacity' in data || ('status' in data && !['confirmed','cancelled'].includes(data.status))) throw Error('Invalid fields');
    this.#schedule(data, timezone);
    return this.#call(`/api/reservations`, data, undefined, "POST", {"Authorization": "Bearer " + bearer});
  }

  update_reservation(reservation_id, data, timezone, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    if (!data || !Object.keys(data).length || 'override_capacity' in data || ('status' in data && !['confirmed','cancelled'].includes(data.status))) throw Error('Invalid fields');
    if (['date','time','guests'].some(k=>k in data)) this.#schedule(data, timezone);
    return this.#call(`/api/reservations/${this.#id(reservation_id)}`, data, undefined, "PATCH", {"Authorization": "Bearer " + bearer});
  }

  no_show(reservation_id, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    return this.#call(`/api/admin/reservations/${this.#id(reservation_id)}/mark-no-show`, undefined, undefined, "POST", {"Authorization": "Bearer " + bearer});
  }

  fulfilled(reservation_id, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    return this.#call(`/api/admin/reservations/${this.#id(reservation_id)}/mark-fulfilled`, undefined, undefined, "POST", {"Authorization": "Bearer " + bearer});
  }

  tables(bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    return this.#call(`/api/tables`, undefined, undefined, "GET", {"Authorization": "Bearer " + bearer});
  }

  table_status(table_id, status, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    if (!['available', 'occupied', 'reserved'].includes(status)) throw Error("Invalid status");
    return this.#call(`/api/tables/${this.#id(table_id)}/status` + '?' + new URLSearchParams({status}), undefined, undefined, "PATCH", {"Authorization": "Bearer " + bearer});
  }

  kitchen(status, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    if (!['pending', 'preparing', 'ready', 'delivering', 'delivered', 'scheduled'].includes(status)) throw Error("Invalid status");
    return this.#call(`/api/orders/` + '?' + new URLSearchParams({status}), undefined, undefined, "GET", {"Authorization": "Bearer " + bearer});
  }

  order_status(order_id, status, bearer) {
    if (typeof bearer !== 'string' || !bearer.trim()) throw Error('Missing staff token');
    if (!['pending', 'preparing', 'ready', 'delivering', 'delivered', 'scheduled'].includes(status)) throw Error("Invalid status");
    return this.#call(`/api/orders/${this.#id(order_id)}/status` + '?' + new URLSearchParams({status}), undefined, undefined, "PATCH", {"Authorization": "Bearer " + bearer});
  }

  track(order_id, restaurant_id) {
    return this.#call(`/api/tracking/public/${this.#id(order_id)}` + '?' + new URLSearchParams({restaurant_id}), undefined, undefined, "GET", {});
  }

  save_address(restaurant_id, data) {
    if (!data?.address?.street || !data.phone) throw Error('Address and phone required');
    return this.#call(`/api/public/customer/address/${this.#id(restaurant_id)}`, data, undefined, "POST", {});
  }
}
