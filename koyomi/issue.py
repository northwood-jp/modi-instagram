"""できた投稿を Issue にまとめる（画像はそのまま長押しで保存できる。キャプションはコピー用）"""
import os, subprocess, glob, re, datetime
pid, left = os.environ['ID'], int(os.environ.get('LEFT', '0'))
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', pid)
raw = f'https://raw.githubusercontent.com/northwood-jp/modi-instagram/main/koyomi/out/{pid}/'
cap = open(os.path.join(d, 'caption.txt'), encoding='utf-8').read()
warn = open(os.path.join(d, 'warnings.txt'), encoding='utf-8').read().strip()
n = len(glob.glob(os.path.join(d, '*.png')))
title = cap.splitlines()[0]
body = ['@northwood-jp こそだて こよみ の投稿ができました。']
if warn:
    body += ['', '> ⚠️ **要確認**：文字があふれているかもしれません。画像を見て、おかしければ Claude に直しを頼んでください。', '> ' + warn.replace('\n', '\n> ')]
body += ['', f'📦 **[まとめてダウンロード（{pid}.zip）]({raw}{pid}.zip)**　フィードの画像' + ('・リールの動画・キャプション（全部／ハッシュタグだけ）' if os.path.exists(os.path.join(d, 'reel.mp4')) else '・キャプション') + 'が1つのフォルダに入っています', '']
body += ['**投稿のしかた**', f'1. 下の画像{n}枚を、上から順に長押しで保存（1→{n}の順）',
         '2. Instagram でカルーセル（複数枚）にして、1枚目から順に選ぶ',
         '   ⚠️ 選んだあとの切り取りの画面で、比率を「4:5」（縦長）にする。そのままだと正方形に切られて、上下が切れます',
         '3. キャプションをコピーして貼る → 投稿', '4. 投稿したら、この Issue を閉じる', '',
         ]
has_reel = os.path.exists(os.path.join(d, 'reel.mp4'))
if has_reel:
    body += [f'**リール用の動画**（同じ中身・音なし）：[reel.mp4 をひらく]({raw}reel.mp4)',
             '同じ日の夕方ごろに、リールとして投稿します（朝にカルーセル、夕方にリール。伸びた k2 が夕方だったため）。音楽は投稿するときにアプリで選んで付けてください。', '']
else:
    body += ['**今日はフィードだけ**（あるあるはリールにしない。リール＝知らない人に届ける「なるほど」ネタ、フィード＝来てくれた人に親しみを持ってもらう）', '']
# リールのキャプションの試し（2026-12-05 ケンさん決定）：12/6 から1日おきに「全部」と「ハッシュタグだけ」。数字が変わるなら良い方を採用
today = (datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))).date()
tags = ' '.join(re.findall(r'#[^\s#（）()]*[^\s#（）()0-9][^\s#（）()]*', cap))
if not has_reel:
    pass
elif (today - datetime.date(2026, 12, 6)).days % 2 == 0:
    body += ['🧪 **今日のリールのキャプション：全部入れる**（下のキャプションをそのまま。明日はハッシュタグだけの日）', '']
else:
    body += ['🧪 **今日のリールのキャプション：ハッシュタグだけ**（下の1行だけを貼る。カルーセルは今までどおり全部）', '```', tags, '```', '']
body += [f'![{i}]({raw}{i}.png)' for i in range(1, n + 1)]
body += ['', '**キャプション**（右上のボタンでコピー）', '```', cap, '```', '',
         f'残りの順番待ち：{left}本' + ('（そろそろ次の投稿を Claude に頼んでください）' if left <= 5 else '')]
subprocess.run(['gh', 'issue', 'create', '--title', ('【確認用】' if os.environ.get('REMAKE') else '') + f'【こよみ】{pid} {title}', '--body', '\n'.join(body)], check=True)
