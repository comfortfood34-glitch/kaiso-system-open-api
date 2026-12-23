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

import {readFileSync} from 'node:fs';
const contracts = JSON.parse(readFileSync(new URL('./examples/contracts.json', import.meta.url)));
for (const [name,args,verb,path,access] of contracts) {
  test(name, async () => {
    await client[name](...args);
    assert.equal(request.method,verb);
    assert.equal(new URL(request.url).pathname,path);
    assert.equal('Authorization' in request.headers,access==='staff');
    assert.equal('X-Session-Token' in request.headers,['session','step'].includes(access));
    assert.equal('X-Stepup-Token' in request.headers,access==='step');
    assert.equal('X-API-Key' in request.headers,false);
  });
}
test('missing credentials',async()=>{
  assert.throws(()=>client.tables(''));
  await assert.rejects(client.cancel_reservation('R','demo','session',''));
});
test('past and nonexistent local time',()=>{
  for(const [date,time] of [['2020-01-01','20:00'],['2030-03-31','02:30']])
    assert.throws(()=>client.update_reservation('R',{date,time,guests:2},'Europe/Madrid','demo'));
});
