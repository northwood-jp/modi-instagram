"""MoDi Instagram：できた画像のURLを、スプレッドシートの下書きに書き戻す。リール用の動画ができたら Issue で知らせる"""
import json, os, subprocess
import requests

GAS_URL = os.environ['GAS_URL']
GAS_TOKEN = os.environ['GAS_TOKEN']
REPO = os.environ['GITHUB_REPOSITORY']
BRANCH = os.environ.get('GITHUB_REF_NAME', 'main')

with open('manifest.json') as f:
    manifest = json.load(f)
for m in manifest:
    urls = ['https://raw.githubusercontent.com/{}/{}/{}'.format(REPO, BRANCH, p) for p in m['files']]
    r = requests.post(GAS_URL, data=json.dumps({'token': GAS_TOKEN, 'row': m['row'], 'images': urls}), timeout=60)
    print('書き戻し：', m['row'], r.status_code)

    # リール用の動画は、カルーセルとは別に手で投稿する（音楽をアプリで付けるため）。Issue でメールが届く
    if m.get('reel') and os.environ.get('GH_TOKEN'):
        url = 'https://raw.githubusercontent.com/{}/{}/{}'.format(REPO, BRANCH, m['reel'])
        body = '\n'.join([
            '@northwood-jp MoDi のリール用の動画ができました（Instagram下書き {}行目）。'.format(m['row']), '',
            '[reel.mp4 をひらく]({})'.format(url), '',
            '**投稿のしかた**',
            '1. カルーセルが投稿された翌日〜数日後に、この動画をリールとして投稿する',
            '2. 音楽は Instagram のアプリで選んで付ける（アプリで選べる音源だけを使う）',
            '3. キャプションは、同じ行の投稿文をそのまま使う（スプレッドシートの「Instagram下書き」）',
            '4. 投稿したら、この Issue を閉じる'])
        title = '【MoDi】リール：' + (m.get('title') or '行{}'.format(m['row']))
        subprocess.run(['gh', 'issue', 'create', '--title', title, '--body', body], check=False)
