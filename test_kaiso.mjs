import test from 'node:test';
import assert from 'node:assert/strict';
import {Kaiso} from './kaiso.mjs';

const client = new Kaiso('https://example.org', 'mock');
let request;
globalThis.fetch = async (url, opts) => {
  request = {url, ...opts};
  return Response.json({});
};

test('menu', async () => {
  assert.deepEqual(await client.menu('demo'), {});
  assert.equal(request.url, 'https://example.org/api/public/menu/demo');
  assert.equal(request.headers['X-API-Key'], undefined);
  assert.equal(request.redirect, 'error');
});
test('availability', async () => {
  await client.availability('2030-01-02', 2);
  assert.ok(request.url.endsWith('/availability?date=2030-01-02&guests=2'));
  assert.equal(request.headers['X-API-Key'], 'mock');
});
test('reservation', async () => {
  await client.reserve({policy_accepted:true}, 'one');
  assert.equal(request.headers['Idempotency-Key'], 'one');
});
test('order', async () => {
  await client.order({restaurant_id:'demo',items:[{}]}, 'two');
  assert.equal(request.headers['X-Idempotency-Key'], 'two');
  assert.equal(request.headers['X-API-Key'], undefined);
});
test('consent', () => assert.throws(() => client.reserve({}, 'one')));
test('missing key', () => assert.rejects(new Kaiso('https://example.org').availability('2030-01-02')));
