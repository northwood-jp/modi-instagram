// 本物の Instagram にはつながず、にせの相手で動きを確かめる：node koyomi/poster/test.mjs
import assert from 'node:assert/strict';
import { makeTick } from './worker.js';
const T = (s) => Date.parse(`2026-12-25T${s}:00+09:00`);
function world(o = {}) {
  const kv = new Map(), log = [], media = o.media ?? []; let t = T(o.at ?? '09:10'), n = 0;
  const state = { done: ['k22', 'k23'], made: { k23: '2026-12-25T06:20:00+09:00' }, reel: ['k23'], pages: { k23: 7 }, ...o.state };
  const env = { MODE: 'live', IG_TOKEN: 'secret', SELF: 'https://x', ...o.env, KV: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => void kv.set(k, v), delete: async (k) => void kv.delete(k) } };
  const ok = (j, s = 200) => new Response(typeof j === 'string' ? j : JSON.stringify(j), { status: s });
  const fetch = async (u, i = {}) => {
    const url = new URL(u), p = url.pathname, b = Object.fromEntries(i.body ?? []); 
    if (url.host.startsWith('raw')) return p.endsWith('state.json') ? ok(state) : p.endsWith('caption.txt') ? ok('題名\n本文') : ok(o.warn ?? '');
    log.push([i.method ?? 'GET', p, b]);
    if (o.fail?.(p, b, log)) return ok({ error: o.fail(p, b, log) }, 400);
    if (p.endsWith('refresh_access_token')) return ok({ access_token: 'new', expires_in: 5184000 });
    if (p.endsWith('/me')) return ok({ user_id: '1' });
    if (p.endsWith('media_publish')) { if (o.lie) { media.push({ caption: '題名\n本文', media_product_type: 'FEED' }); return ok({ error: { code: 1 } }, 500); } media.push({ caption: '題名\n本文', media_product_type: o.pub ?? 'FEED' }); return ok({ id: 'p' }); }
    if (p.endsWith('/media')) return (i.method === 'POST') ? ok({ id: `c${++n}` }) : ok({ data: media });
    return ok({ status_code: o.status ?? 'FINISHED' });
  };
  const tick = makeTick({ fetch, sleep: async () => {}, now: () => t });
  return { run: () => tick(env), to: (s) => { t = typeof s === 'number' ? s : T(s); }, log, media, env, get: (k) => JSON.parse(kv.get(k) ?? 'null'), kv, pubs: () => log.filter((x) => x[1].endsWith('media_publish')).length };
}
const cases = {
  'フィードは9時から・7枚・2回動いても1回だけ': async () => { const w = world({ at: '08:30' }); await w.run(); assert.equal(w.pubs(), 0); w.to('09:10'); await w.run(); await w.run(); assert.equal(w.pubs(), 1); assert.equal(w.log.filter((x) => x[2].is_carousel_item).length, 7); assert.equal(w.log.find((x) => x[2].image_url)[2].image_url, 'https://x/m/k23/1.jpg'); },
  'リールは18時から': async () => { const w = world(); await w.run(); w.to('17:50'); await w.run(); assert.equal(w.pubs(), 1); w.to('18:10'); await w.run(); assert.equal(w.pubs(), 2); assert.equal(w.get('post:k23:reel').s, 'done'); await w.run(); assert.equal(w.pubs(), 2); },
  'あるあるはフィードだけ': async () => { const w = world({ state: { reel: [] } }); await w.run(); w.to('18:10'); await w.run(); assert.equal(w.pubs(), 1); },
  '止めてと言われたら載せない': async () => { const w = world({ state: { hold: ['k23'] } }); assert.equal(await w.run(), 'hold'); assert.equal(w.pubs(), 0); },
  '昨日の分は載せない': async () => { const w = world({ at: '09:10', state: { made: { k23: '2026-12-24T06:20:00+09:00' } } }); assert.equal(await w.run(), 'none'); },
  '作ってから2時間は待つ': async () => { const w = world({ at: '16:30', state: { made: { k23: '2026-12-25T15:30:00+09:00' } } }); assert.equal(await w.run(), 'wait'); },
  '夜11時すぎは載せない': async () => { const w = world({ at: '23:10' }); assert.equal(await w.run(), 'wait'); },
  '注意が出ていたら載せない': async () => { const w = world({ warn: '3枚目' }); await w.run(); assert.equal(w.pubs(), 0); assert.equal(w.get('post:k23:feed').s, 'skip'); },
  '手で載せてあれば重ねない': async () => { const w = world({ media: [{ caption: '題名\n本文', media_product_type: 'FEED' }] }); await w.run(); assert.equal(w.pubs(), 0); assert.equal(w.get('post:k23:feed').s, 'done'); },
  'エラーの返事でも載っていれば済み': async () => { const w = world({ lie: true }); await w.run(); await w.run(); assert.equal(w.pubs(), 1); assert.equal(w.get('post:k23:feed').s, 'done'); },
  '載ったか分からなければ、もう載せない': async () => { const w = world({ fail: (p) => p.endsWith('media_publish') && { code: 1 } }); await w.run(); w.to('10:10'); await w.run(); assert.equal(w.pubs(), 1); assert.equal(w.get('post:k23:feed').s, 'check'); },
  '準備の失敗は3回まで': async () => { const w = world({ status: 'ERROR' }); for (const h of ['09:10', '10:10', '11:10', '12:10', '13:10']) { w.to(h); await w.run(); } assert.equal(w.get('post:k23:feed').n, 3); assert.equal(w.log.filter((x) => x[2].media_type === 'CAROUSEL').length, 3); assert.equal(w.pubs(), 0); },
  '制限のサインで全部止まる': async () => { const w = world({ fail: (p) => p.endsWith('media_publish') && { code: 9, error_subcode: 2207042 } }); await w.run(); w.to('18:10'); assert.equal(await w.run(), 'paused'); },
  '試し（dry）は公開しない': async () => { const w = world({ env: { MODE: 'dry' } }); await w.run(); assert.equal(w.pubs(), 0); assert.equal(w.get('post:k23:feed').s, 'dry'); },
  '鍵がなければ何もしない': async () => { const w = world({ env: { IG_TOKEN: undefined } }); assert.equal(await w.run(), 'off'); assert.equal(w.log.length, 0); },
  '鍵は7日で延ばす・入れ直したら替わる': async () => { const w = world(); await w.run(); w.to(T('09:10') + 8 * 864e5); await w.run(); assert.equal(w.get('token').token, 'new'); w.env.IG_TOKEN = 'secret2'; await w.run(); assert.equal(w.get('token').token, 'secret2'); },
  '記録に鍵の中身を残さない': async () => { const w = world({ fail: (p) => p.endsWith('/me') && { code: 190, message: 'bad' } }); await w.run(); assert(!JSON.stringify(w.get('post:k23:feed')).includes('secret')); },
};
for (const [k, f] of Object.entries(cases)) { try { await f(); console.log('✓', k); } catch (e) { console.log('✗', k, e.message); process.exitCode = 1; } }
