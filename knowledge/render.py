"""MoDi KNOWLEDGE FILE（リール用の知識ネタ）を1本作る。
posts.json の順番待ちから、まだ作っていない最初の1本 → out/{id}/ に 1〜6.png・reel.mp4・caption.txt。
使い方：python knowledge/render.py        … 次の1本（state.json を進める）
        python knowledge/render.py kf04   … 指定の1本を作り直す（state.json は進めない）
写真は modi-journal の raw/（背景を抜いた商品写真）から読む。"""
import io, json, os, sys, urllib.request
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
FONTS = os.path.join(ROOT, 'fonts') + '/'
RAW_URL = 'https://raw.githubusercontent.com/northwood-jp/modi-journal/main/raw/{}/{}.png'
LOCAL_RAW = os.path.join(os.path.dirname(ROOT), 'modi-journal', 'raw', '{}', '{}.png')

posts = json.load(open(os.path.join(HERE, 'posts.json'), encoding='utf-8'))
state_path = os.path.join(HERE, 'state.json')
state = json.load(open(state_path)) if os.path.exists(state_path) else {'done': []}

if len(sys.argv) > 1 and sys.argv[1]:
    post = next(p for p in posts if p['id'] == sys.argv[1])
    advance = False
else:
    post = next((p for p in posts if p['id'] not in state['done']), None)
    advance = True
out_env = os.environ.get('GITHUB_OUTPUT')
if not post:
    print('順番待ちが空です')
    if out_env:
        open(out_env, 'a').write('id=\n')
    sys.exit(0)

d = os.path.join(HERE, 'out', post['id'])
os.makedirs(d, exist_ok=True)


def photo(pid, n, name):
    """背景を抜いた商品写真を取ってきて、写っている部分だけに切る"""
    local = LOCAL_RAW.format(pid, n)
    if os.path.exists(local):
        data = open(local, 'rb').read()
    else:
        data = urllib.request.urlopen(RAW_URL.format(pid, n), timeout=60).read()
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    box = im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox()
    if box:
        im = im.crop(box)
    im.save(os.path.join(d, name))
    return name


css = open(os.path.join(HERE, 'style.css'), encoding='utf-8').read().replace('{F}', FONTS)
no = post['no']
HD = '<div class="hd">MoDi KNOWLEDGE FILE<span>No.{}　{}/6</span></div>'
FT = '<div class="ft">MILITARY ARCHIVE CURATION STORE</div>'

a = photo(*post['photos'][0], 'pa.png')
b = photo(*post['photos'][1], 'pb.png')
pages = [f'''<div style="position:absolute;inset:0;display:flex"><div class="ph" style="width:50%;height:100%"><img src="{a}" style="width:78%;height:auto;max-height:58%;object-fit:contain;margin-top:-300px"></div><div class="ph" style="width:50%;height:100%;background:#ebe6d8"><img src="{b}" style="width:78%;height:auto;max-height:58%;object-fit:contain;margin-top:-300px"></div></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:640px;background:linear-gradient(transparent,rgba(25,25,22,.92) 42%)"></div>
<div style="position:absolute;left:60px;top:52px;font-family:SansB;font-size:34px">MoDi</div>
<div style="position:absolute;right:60px;top:56px;font-family:SansR;font-size:26px;color:#555">KNOWLEDGE FILE No.{no}</div>
<div class="c" style="bottom:120px;color:#fff"><div class="lbl">{post['label']}</div><h1 style="color:#fff;font-size:88px">{post['title']}</h1></div>
<div class="ft" style="color:#bbb">MILITARY ARCHIVE CURATION STORE</div>''']
for i, s in enumerate(post['slides'], 2):
    pages.append(f'''{HD.format(no, i)}<div class="c" style="top:200px"><div class="lbl">{s['lbl']}</div><h2>{s['h2']}</h2>{s['html']}</div>{FT}''')
pages.append(f'''{HD.format(no, 6)}<div class="c" style="top:240px"><h2>{post['end']['h2']}</h2>{post['end']['html']}
<div class="btn">プロフィールのリンクから →</div></div>{FT}''')

warnings = []
with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={'width': 1080, 'height': 1350})
    for i, body in enumerate(pages, 1):
        path = os.path.join(d, f's{i}.html')
        open(path, 'w', encoding='utf-8').write(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>')
        pg.goto('file://' + path)
        pg.evaluate('document.fonts.ready')
        pg.wait_for_timeout(400)
        # 文字が下の帯（運営者の行）にかかっていないか
        over = pg.evaluate('''() => { const c=document.querySelector('.c'); const f=document.querySelector('.ft');
            return c && f && c.getBoundingClientRect().bottom > f.getBoundingClientRect().top - 10; }''')
        if over:
            warnings.append(f'{i}枚目：文字が下にはみ出しているかもしれません')
        pg.screenshot(path=os.path.join(d, f'{i}.png'))
    br.close()
for f in os.listdir(d):
    if f.endswith('.html') or f in ('pa.png', 'pb.png'):
        os.remove(os.path.join(d, f))

os.environ.setdefault('GAS_URL', ''); os.environ.setdefault('GAS_TOKEN', '')
import compose  # noqa: E402  リールの動画は MoDi のフィードと同じ作り方
compose.make_reel(d, [os.path.join(d, f'{i}.png') for i in range(1, 7)])
open(os.path.join(d, 'caption.txt'), 'w', encoding='utf-8').write(post['caption'] + '\n')
open(os.path.join(d, 'warnings.txt'), 'w', encoding='utf-8').write('\n'.join(warnings))

if advance:
    state['done'].append(post['id'])
    json.dump(state, open(state_path, 'w'), ensure_ascii=False, indent=1)
left = len([p for p in posts if p['id'] not in state['done']])
print('作りました：', post['id'], '残り', left, '本', '／'.join(warnings))
if out_env:
    open(out_env, 'a').write(f"id={post['id']}\nleft={left}\n")
