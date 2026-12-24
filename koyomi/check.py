"""自動投稿の見張り：前の日の分が本当に載ったか・鍵の期限・止まっていないかを見て、おかしいときだけ Issue（メール）で知らせる。毎朝 koyomi.yml から動く"""
import datetime, json, os, subprocess, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
JST = datetime.timezone(datetime.timedelta(hours=9))

def status():
    url = os.environ.get('POSTER_URL')
    for i in range(3 if url else 0):
        try:
            req = urllib.request.Request(url + '/status', headers={'User-Agent': 'koyomi-ig'})
            return json.load(urllib.request.urlopen(req, timeout=20))
        except Exception as e:
            print('見張り：つながらない', e); time.sleep(5)
    return None

def troubles(s, state, now):
    """困りごとの一覧（なければ空）"""
    if s is None: return ['自動投稿の仕組みにつながりません。']
    if s['mode'] != 'live': return []
    out = []
    if now.timestamp() * 1000 - (s.get('beat') or 0) > 3 * 3600e3: out.append('自動投稿の仕組みが、3時間以上動いていません。')
    if s.get('paused'): out.append('Instagram から制限のサインが出たので、自動投稿を全部止めています。DM も今日は止めてください。')
    if s.get('tokenError'): out.append('投稿の鍵を自動で延ばせませんでした。' + (f"あと約{s['tokenDays']}日で切れます。" if s.get('tokenDays') is not None else ''))
    elif s.get('tokenDays') is not None and s['tokenDays'] < 20: out.append(f"投稿の鍵が、あと約{s['tokenDays']}日で切れます。")
    y = (now.astimezone(JST) - datetime.timedelta(days=1)).date()
    for pid, made in state.get('made', {}).items():
        if datetime.datetime.fromisoformat(made).astimezone(JST).date() != y or pid in state.get('hold', []): continue
        for kind, name in [('feed', 'フィード')] + ([('reel', 'リール')] if pid in state.get('reel', []) else []):
            p = s['posts'].get(f'{pid}:{kind}')
            if not p: out.append(f'きのうの {pid} の{name}が載っていません。')
            elif p['s'] in ('check', 'doing'): out.append(f'きのうの {pid} の{name}は、載ったかどうか分かりません。Instagram を見てください。')
            elif p['s'] != 'done': out.append(f"きのうの {pid} の{name}は載せませんでした（{p.get('m') or '準備の失敗'}）。")
    return out

if __name__ == '__main__':
    state = json.load(open(os.path.join(HERE, 'state.json')))
    t = troubles(status(), state, datetime.datetime.now(datetime.timezone.utc)) if os.environ.get('POSTER_URL') else []
    print(t or '問題なし')
    if t:
        subprocess.run(['gh', 'issue', 'create', '--title', '【こよみ】自動投稿を見てください', '--body', '@northwood-jp\n\n' + '\n'.join('- ' + x for x in t) + '\n\nこのメールの内容を、Claude に見せてください。'], check=True)
