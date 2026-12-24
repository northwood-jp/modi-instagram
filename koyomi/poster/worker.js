// こそだて こよみ の Instagram 自動投稿（Cloudflare Worker、1時間ごと）
// GitHub が朝に作った投稿を、9時ごろフィード・18時ごろリールとして公式の仕組みで載せる。
// 迷ったら載せない：失敗のとき・載ったか分からないときは止めて、翌朝の見張り（../check.py）がメールで知らせる。
// MODE：off＝何もしない／dry＝載せる直前まで試す（公開しない）／live＝載せる
export const FEED_HOUR = 9, REEL_HOUR = 18, LAST_HOUR = 22, WAIT_MIN = 120, TRIES = 3;
const RAW = 'https://raw.githubusercontent.com/northwood-jp/modi-instagram/main/koyomi/';
const API = 'https://graph.instagram.com/v24.0/';
const FILE = /^\/m\/(k\d{2,4})\/([1-9]\.jpg|10\.jpg|reel\.mp4)$/;
const DAY = 864e5;
const jst = (t) => new Date(t + 9 * 3600e3);
export const dayOf = (t) => jst(t).toISOString().slice(0, 10);

const getJson = async (env, k) => JSON.parse((await env.KV.get(k)) ?? 'null');
const put = (env, k, v) => env.KV.put(k, JSON.stringify(v));
const sha = async (s) => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s))), (b) => b.toString(16).padStart(2, '0')).join('');

class IgError extends Error { constructor(where, e) { super(`${where}: ${e?.code ?? '?'}/${e?.error_subcode ?? '-'} ${e?.message ?? ''}`.slice(0, 300)); this.code = e?.code; this.sub = e?.error_subcode; } }

export function makeTick({ fetch: f = (...a) => fetch(...a), sleep = (ms) => new Promise((r) => setTimeout(r, ms)), now = () => Date.now() } = {}) {
  const raw = async (path) => {
    const r = await f(`${RAW}${path}?t=${now()}`);
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`GitHub ${r.status} ${path}`);
    return r.text();
  };
  const ig = async (token, path, params = {}, method = 'GET') => {
    const q = new URLSearchParams({ ...params, access_token: token });
    const r = method === 'GET' ? await f(`${API}${path}?${q}`) : await f(API + path, { method, body: q });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || j.error) throw new IgError(path.replace(/\d{6,}/g, '#'), j.error ?? { code: r.status });
    return j;
  };

  // 鍵：ケンさんが入れた最初の鍵（IG_TOKEN）を使い始め、7日ごとに自動で延ばす。鍵を入れ直したら、新しいほうに替わる
  async function getToken(env) {
    const src = await sha(env.IG_TOKEN);
    let t = await getJson(env, 'token');
    if (!t || t.src !== src) { t = { token: env.IG_TOKEN, src, at: now(), ok: now() }; await put(env, 'token', t); }
    if (now() - t.at > 7 * DAY) {
      try {
        const r = await f(`https://graph.instagram.com/refresh_access_token?${new URLSearchParams({ grant_type: 'ig_refresh_token', access_token: t.token })}`);
        const j = await r.json();
        if (!j.access_token) throw new IgError('refresh', j.error);
        t = { ...t, token: j.access_token, at: now(), until: now() + j.expires_in * 1000 };
        await put(env, 'token', t); await env.KV.delete('tokenError');
      } catch (e) { await put(env, 'tokenError', { at: now(), m: e.message }); } // いまの鍵が生きているうちは続ける
    }
    return t.token;
  }

  async function ready(token, id, every, max) {
    for (let k = 0; k < max; k++) {
      const s = (await ig(token, id, { fields: 'status_code' })).status_code;
      if (s === 'FINISHED') return;
      if (s === 'ERROR' || s === 'EXPIRED') throw new Error(`準備に失敗 ${s}`);
      await sleep(every);
    }
    throw new Error('準備が終わらない');
  }

  async function postOne(env, token, id, kind, st, pages) {
    const key = `post:${id}:${kind}`, base = `${env.SELF}/m/${id}/`;
    const mark = (s, m) => put(env, key, { s, m, at: now(), n: st?.n ?? 0 });
    const caption = await raw(`out/${id}/caption.txt`);
    if (!caption?.trim()) throw new Error('キャプションがない');
    if ((await raw(`out/${id}/warnings.txt`))?.trim()) return mark('skip', '文字あふれの注意が出ている');
    const me = (await ig(token, 'me', { fields: 'user_id' })).user_id;
    // もう載っているか（手で載せた・前の回で載っていた）。フィードとリールは同じ文なので、種類も見る
    const posted = async () => (await ig(token, `${me}/media`, { fields: 'caption,media_product_type', limit: 15 })).data?.some((m) => (m.media_product_type === 'REELS') === (kind === 'reel') && (m.caption ?? '').trim().slice(0, 40) === caption.trim().slice(0, 40));
    if (await posted()) return mark('done', 'もう載っていた');
    let c;
    if (kind === 'reel') {
      c = (await ig(token, `${me}/media`, { media_type: 'REELS', video_url: `${base}reel.mp4`, caption, share_to_feed: 'false' }, 'POST')).id;
      await ready(token, c, 15e3, 20);
    } else {
      const kids = [];
      for (let i = 1; i <= pages; i++) kids.push((await ig(token, `${me}/media`, { image_url: `${base}${i}.jpg`, is_carousel_item: 'true' }, 'POST')).id);
      c = (await ig(token, `${me}/media`, { media_type: 'CAROUSEL', children: kids.join(','), caption }, 'POST')).id;
      await ready(token, c, 6e3, 20);
    }
    if (env.MODE !== 'live') return mark('dry', '載せる直前まで成功（公開していない）');
    await mark('doing'); // ここから先で止まったら、もう一度は載せない
    try { await ig(token, `${me}/media_publish`, { creation_id: c }, 'POST'); }
    catch (e) {
      // エラーの返事でも、載っていることがある（MoDi で実際にあった）
      await sleep(20e3);
      if (await posted().catch(() => false)) return mark('done', 'エラーの返事だったが載っていた');
      await mark('check', e.message);
      throw e;
    }
    return mark('done');
  }

  return async function tick(env) {
    await put(env, 'beat', now());
    if (!env.IG_TOKEN || !['dry', 'live'].includes(env.MODE)) return 'off';
    const token = await getToken(env);
    if (await env.KV.get('paused')) return 'paused';
    const state = JSON.parse((await raw('state.json')) ?? '{}');
    const id = state.done?.at(-1), made = state.made?.[id];
    // その日に作ったものだけ載せる（たまった分を一気に載せない）
    if (!made || dayOf(Date.parse(made)) !== dayOf(now())) return 'none';
    if (state.hold?.includes(id)) return 'hold';
    const h = jst(now()).getUTCHours();
    if (h > LAST_HOUR || now() - Date.parse(made) < WAIT_MIN * 60e3) return 'wait';
    for (const [kind, from] of [['feed', FEED_HOUR], ['reel', REEL_HOUR]]) {
      if (h < from) continue;
      if (kind === 'reel' && !state.reel?.includes(id)) continue; // あるあるはフィードだけ
      const st = await getJson(env, `post:${id}:${kind}`);
      if (st && (st.s !== 'fail' || st.n >= TRIES)) continue;
      try { await postOne(env, token, id, kind, st, state.pages?.[id] ?? 7); }
      catch (e) {
        // 使いすぎ・制限のサインが出たら、全部止める（12/11 に MoDi が止められたときの教訓）
        if ([4, 9, 17, 32, 368].includes(e.code) || e.sub === 2207051) await env.KV.put('paused', e.message);
        const cur = await getJson(env, `post:${id}:${kind}`);
        if (cur?.s !== 'check') await put(env, `post:${id}:${kind}`, { s: cur?.s === 'doing' ? 'check' : 'fail', m: e.message, at: now(), n: (st?.n ?? 0) + 1 });
      }
      return kind; // 1回の動きで載せるのは1つだけ
    }
    return 'nothing';
  };
}

async function status(env) {
  const posts = {};
  for (const { name } of (await env.KV.list({ prefix: 'post:', limit: 1000 })).keys.slice(-8)) posts[name.slice(5)] = await getJson(env, name);
  const t = await getJson(env, 'token');
  return { mode: env.IG_TOKEN ? env.MODE : 'off', beat: await getJson(env, 'beat'), paused: await env.KV.get('paused'), tokenDays: t ? Math.floor(((t.until ?? t.at + 60 * DAY) - Date.now()) / DAY) : null, tokenError: (await getJson(env, 'tokenError'))?.m ?? null, posts };
}

export default {
  async scheduled(_e, env) { await makeTick()(env); },
  async fetch(req, env) {
    const { pathname } = new URL(req.url);
    if (pathname === '/status') return Response.json(await status(env), { headers: { 'cache-control': 'no-store' } });
    // Instagram が画像と動画を取りに来る口（GitHub のままだと種類の表示が正しくないため）
    const m = pathname.match(FILE);
    if (!m) return new Response('not found', { status: 404 });
    const r = await fetch(`${RAW}out/${m[1]}/${m[2]}`);
    if (!r.ok) return new Response('not found', { status: 404 });
    const h = { 'content-type': m[2].endsWith('mp4') ? 'video/mp4' : 'image/jpeg', 'x-robots-tag': 'noindex' };
    if (r.headers.get('content-length') && !r.headers.get('content-encoding')) h['content-length'] = r.headers.get('content-length');
    return new Response(r.body, { headers: h });
  },
};
