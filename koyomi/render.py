"""こそだて こよみ のInstagram投稿（カルーセル）を作る。
posts.json の順番待ちから、まだ作っていない次の1本を out/<id>/ に画像7枚＋キャプションで出す。
イラストは Loose Drawing の素材なので、このリポジトリには置かず、こよみのサイトから毎回取ってくる。
使い方: python render.py            … 次の1本
        python render.py k05        … 指定の1本（作り直し）
環境変数 ILL_DIR を入れると、サイトの代わりに手元のイラストのフォルダを使う（試し用）。
"""
import datetime, json, os, sys, shutil, subprocess, tempfile, urllib.request
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://koyomi.northwood-jp.com/illust/'
CSS = open(os.path.join(HERE, 'style.css'), encoding='utf-8').read()
BUBBLES = '<div class="b" style="width:380px;height:380px;left:-120px;top:-120px;background:#fbe6da"></div><div class="b" style="width:260px;height:260px;right:-80px;top:420px;background:#e6efe3"></div><div class="b" style="width:300px;height:300px;left:-90px;bottom:-90px;background:#e6eff8"></div><div class="b" style="width:200px;height:200px;right:120px;bottom:-60px;background:#f3ecf8"></div>'
TOP = '<div class="top"><img src="icon.png">こそだて <span>こよみ</span></div>'
FOOT = '<div class="foot">妊娠から小学校入学まで、もらえるお金と手続き</div>'
CTA = {
 'seido': ('わが家の分だけの一覧は<br><em>こそだて こよみ</em>で',
           ['予定日と住まいを答えるだけ（約1分）', 'もらえるお金と期限が、わが家の分だけ', 'スマホのカレンダーにも入れられる', '無料・登録なし']),
 'aru':   ('手続きの期限ともらえるお金は<br><em>こそだて こよみにお任せください</em>',  # 2026-12-10 ケンさん（「くらいは」は回りくどい）
           ['予定日と住まいを答えるだけ（約1分）', '期限の日付まで入った、わが家の一覧', '期限の前に、カレンダーでお知らせ', '無料・登録なし']),
}

def ill(work, name):
    """イラストを作業フォルダに用意して、ファイル名を返す（"tips/m0.png|f" の |f は左右反転）"""
    path, _, flip = name.partition('|')
    local = os.path.join(work, path.replace('/', '_'))
    if not os.path.exists(local):
        if os.environ.get('ILL_DIR'):
            shutil.copy(os.path.join(os.environ['ILL_DIR'], path), local)
        else:
            req = urllib.request.Request(SITE + path, headers={'User-Agent': 'koyomi-ig'})
            with urllib.request.urlopen(req, timeout=30) as r, open(local, 'wb') as f:
                f.write(r.read())
    return os.path.basename(local), bool(flip)

def slides(post, work):
    items = post['items']; n = len(items)
    c = post['cover']; f, _ = ill(work, c['ill'])
    # 気持ちで止める表紙（2026-12-08）：1枚目は気持ちを言い当てる一言＋場面の絵、2枚目に数字の表紙。感情で止めて、情報で保存してもらう
    if c.get('emo'):
        e = c['emo']; fe, _ = ill(work, e['ill'])
        yield (f'<div class="cover emo">{BUBBLES}{TOP}<div class="emobox"><h1>{e["copy"]}</h1><div class="hint">{e["hint"]}</div></div>'
               f'<img class="ill" src="{fe}"><div class="save">🔖 保存して見返せます</div></div>')
        if c.get('strong'):
            st = c['strong']
            yield (f'<div class="cover strong">{BUBBLES}{TOP}<div class="lead">{st["lead"]}</div><div class="big">{st["big"]}</div>'
                   f'<div class="after">{st["after"]}</div><div class="sub">{c["sub"]}</div><img class="ill" src="{f}"></div>')
    elif c.get('strong') and os.environ.get('COVER', 'auto') != 'calm':
        st = c['strong']
        yield (f'<div class="cover strong">{BUBBLES}{TOP}<div class="lead">{st["lead"]}</div><div class="big">{st["big"]}</div>'
               f'<div class="after">{st["after"]}</div><div class="sub">{c["sub"]}</div><img class="ill" src="{f}"><div class="save">🔖 保存して見返せます</div></div>')
    else:
        yield f'<div class="cover">{BUBBLES}{TOP}<h1>{c["title"]}</h1><div class="sub">{c["sub"]}</div><img class="ill" src="{f}"><div class="save">🔖 保存して見返せます</div></div>'
    for k, s in enumerate(items, 1):
        ci = ''
        if s.get('ill'):
            f, flip = ill(work, s['ill'])
            ci = f'<img class="ci {"f" if flip else ""}" src="{f}">'
        head = f'{BUBBLES}{TOP}<div class="pg">{k}/{n}</div>'
        if post['type'] == 'aru':
            yield f'{head}<div class="qcard">{ci}<div class="qno">あるある {k}</div><div class="qq"><span>{s["q"]}</span></div><div class="qa">{s["a"]}</div></div>{FOOT}'
        else:
            tag = ''
            if s.get('tag'):
                st = ' style="background:#f9e1dd;color:#a4483c"' if s.get('warn') else ''
                tag = f'<span class="tag"{st}>{s["tag"]}</span>'
            yield (f'{head}<div class="card">{ci}<div style="display:flex;align-items:center"><div class="no">{k}</div>{tag}</div>'
                   f'<h2>{s["title"]}</h2><div class="meta"><div><i class="w">いつ</i>{s["when"]}</div><div><i>どこで</i>{s["where"]}</div></div>'
                   f'<p>{s["body"]}</p></div>{FOOT}')
    h, lst = CTA[post.get('cta', post['type'])]
    li = ''.join(f'<div>✔︎ {x}</div>' for x in lst)
    yield f'<div class="cta">{BUBBLES}<img class="logo" src="logo.png"><h2>{h}</h2><div class="list">{li}</div><div class="go"><span>プロフィールのリンクから →</span></div></div>'

CHECK_JS = '''() => {
  const r = s => { const e = document.querySelector(s); return e && e.getBoundingClientRect(); };
  const lines = s => { const e = document.querySelector(s); if (!e) return 0;
    return Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)); };
  const w = [];
  if (lines('.cover:not(.emo) h1') > 2) w.push('表紙の見出しが3行以上');
  if (lines('.cover.emo h1') > 3) w.push('表紙の一言が4行以上');
  const eb = r('.emobox'), ei = r('.cover.emo .ill'); if (eb && ei && eb.bottom > ei.top + 40) w.push('表紙の一言と絵が重なる');
  if (lines('.card h2') > 2) w.push('見出しが3行以上');
  if (lines('.cta h2') > 2) w.push('最後の1枚の見出しが3行以上');
  if (lines('.qq span') > 2) w.push('あるあるの一言が3行以上');
  const q = r('.qq'), a = r('.qa'); if (q && a && q.bottom > a.top - 10) w.push('あるあるの一言と説明が重なる');
  const p = r('.card p'), c = r('.card'); if (p && c && p.bottom > c.bottom - 30) w.push('本文がカードからはみ出す');
  return w;
}'''

def check(pg, i):
    """文字があふれていないかを見る（あれば知らせる）"""
    return [f'{i}枚目：{x}' for x in pg.evaluate(CHECK_JS)]

def make_reel(out, n):
    """画像をつないで、リール用の縦長の動画（1080x1920、音なし）を作る。音楽は投稿するときにアプリで付ける。
    プロフィールの一覧はリールの真ん中を 3:4 で切り取るので、画像をその枠いっぱい（1152x1440 の左右を少し切る）に置く。
    こうするとフィードの投稿と一覧での見え方（見出し・ボタンの位置）がそろう。左右の余白は70px以上あるので文字は切れない"""
    show, fade, last = 3.4, 0.35, 3.6
    args = ['ffmpeg', '-y', '-loglevel', 'error']
    for i in range(1, n + 1):
        args += ['-loop', '1', '-t', str(last if i == n else show), '-i', os.path.join(out, f'{i}.png')]
    f = [f'[{i}:v]scale=1152:1440,crop=1080:1440,pad=1080:1920:0:240:color=0xfbf6ee,setsar=1,fps=30,format=yuv420p[v{i}]' for i in range(n)]
    prev, t = 'v0', 0.0
    for i in range(1, n):
        t += show - fade
        f.append(f'[{prev}][v{i}]xfade=transition=slideleft:duration={fade}:offset={t:.2f}[x{i}]')
        prev = f'x{i}'
    args += ['-filter_complex', ';'.join(f), '-map', f'[{prev}]', '-c:v', 'libx264', '-preset', 'veryfast',
             '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', os.path.join(out, 'reel.mp4')]
    subprocess.run(args, check=True)

# 手で投稿した最初の3本の表紙（k1〜k3）。プロフィールの一覧で同じ絵が並ばないように、表紙はこれと直近の投稿に重ねない
MANUAL_COVERS = ['welcome-ninpu.png', 'tips/m0.png', 'tips/m0.png']

def cover_warn(posts, post):
    """表紙のイラストが、直前の3本と同じなら知らせる"""
    covers = MANUAL_COVERS + [(p['cover'].get('emo') or p['cover'])['ill'].split('|')[0] for p in posts]
    i = len(MANUAL_COVERS) + [p['id'] for p in posts].index(post['id'])
    mine = covers[i]
    return ['表紙のイラストが直前の投稿と同じです（' + mine + '）'] if mine in covers[max(0, i - 3):i] else []

def render(post):
    out = os.path.join(HERE, 'out', post['id'])
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    work = tempfile.mkdtemp()
    for a in ('icon.png', 'logo.png'):
        shutil.copy(os.path.join(HERE, 'assets', a), work)
    warn = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1080, 'height': 1350})
        for i, body in enumerate(slides(post, work), 1):
            html = os.path.join(work, f'{i}.html')
            open(html, 'w', encoding='utf-8').write(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>')
            pg.goto('file://' + html); pg.wait_for_load_state('networkidle')
            pg.screenshot(path=os.path.join(out, f'{i}.png'))
            pg.screenshot(path=os.path.join(out, f'{i}.jpg'), type='jpeg', quality=93)  # 自動投稿用（公式の仕組みは JPEG だけ）
            warn += check(pg, i)
        b.close()
    open(os.path.join(out, 'caption.txt'), 'w', encoding='utf-8').write(post['caption'])
    # あるあるはフィードだけ（リール＝折込チラシは「なるほど」ネタ、フィード＝カタログでファンになってもらう。2026-12-07 ケンさん）
    if post.get('type') != 'aru':
        make_reel(out, len([x for x in os.listdir(out) if x.endswith('.png')]))
    elif os.path.exists(os.path.join(out, 'reel.mp4')):
        os.remove(os.path.join(out, 'reel.mp4'))
    shutil.rmtree(work)
    open(os.path.join(out, 'warnings.txt'), 'w', encoding='utf-8').write('\n'.join(warn))
    return out

def main():
    posts = json.load(open(os.path.join(HERE, 'posts.json'), encoding='utf-8'))['posts']
    sp = os.path.join(HERE, 'state.json')
    state = json.load(open(sp)) if os.path.exists(sp) else {'done': []}
    if len(sys.argv) > 1:
        post = next(p for p in posts if p['id'] == sys.argv[1])
    else:
        post = next((p for p in posts if p['id'] not in state['done']), None)
        if not post:
            print('NONE'); return
    out = render(post)
    cw = cover_warn(posts, post)
    if cw:
        open(os.path.join(out, 'warnings.txt'), 'a', encoding='utf-8').write(('\n' if open(os.path.join(out, 'warnings.txt'), encoding='utf-8').read() else '') + '\n'.join(cw))
    w = open(os.path.join(out, 'warnings.txt'), encoding='utf-8').read()
    if w: print('WARN\n' + w)
    if len(sys.argv) == 1:   # 指定して作り直したときは、順番待ちを進めない
        state['done'].append(post['id'])
        # 自動投稿（poster/worker.js）が見る：作った時刻・リールがあるか・画像の枚数
        state.setdefault('made', {})[post['id']] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
        state['made'] = dict(list(state['made'].items())[-10:])
        state.setdefault('pages', {})[post['id']] = len([x for x in os.listdir(out) if x.endswith('.jpg')])
        if os.path.exists(os.path.join(out, 'reel.mp4')):
            state.setdefault('reel', []).append(post['id'])
    json.dump(state, open(sp, 'w'), ensure_ascii=False, indent=1)
    left = len([p for p in posts if p['id'] not in state['done']])
    print(f'ID={post["id"]}\nLEFT={left}')
    gh = os.environ.get('GITHUB_OUTPUT')
    if gh:
        open(gh, 'a').write(f'id={post["id"]}\nleft={left}\n')

if __name__ == '__main__':
    main()
