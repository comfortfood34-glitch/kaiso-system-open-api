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

  async #call(path, data, token) {
    const headers = {Accept: 'application/json'};
    const plugin = path.startsWith(book);
    if (plugin) {
      if (!this.#key) throw Error('Missing restaurant API key');
      headers['X-API-Key'] = this.#key;
    }
    if (data !== undefined) {
      if (!data || typeof data !== 'object' || Array.isArray(data) ||
          typeof token !== 'string' || !token.trim()) throw Error('Expected object and operation ID');
      headers[plugin ? 'Idempotency-Key' : 'X-Idempotency-Key'] = token;
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(this.#origin + path, {
      method: data === undefined ? 'GET' : 'POST',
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
}
