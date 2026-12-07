"""できたリールを Issue で知らせる（メールが届く）"""
import os, subprocess
pid, left = os.environ['ID'], int(os.environ.get('LEFT', '0'))
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', pid)
raw = f'https://raw.githubusercontent.com/northwood-jp/modi-instagram/main/knowledge/out/{pid}/'
cap = open(os.path.join(d, 'caption.txt'), encoding='utf-8').read()
warn = open(os.path.join(d, 'warnings.txt'), encoding='utf-8').read().strip()
title = cap.splitlines()[0]
body = ['@northwood-jp MoDi のリール（KNOWLEDGE FILE）ができました。']
if warn:
    body += ['', '> ⚠️ **要確認**：' + warn.replace('\n', '\n> ')]
body += ['', f'📦 **[まとめてダウンロード（{pid}.zip）]({raw}{pid}.zip)**　リールの動画・画像6枚・キャプションが1つのフォルダに入っています', '',
         '**投稿のしかた**',
         f'1. [リールの動画（reel.mp4）]({raw}reel.mp4) を保存',
         '2. Instagram でリールとして投稿（夕方〜夜がおすすめ）。音楽はアプリの中で選ぶ',
         '3. 下のキャプションをコピーして貼る → 投稿',
         '4. 投稿したら、この Issue を閉じる', '',
         'リール＝知らない人に届ける「折込チラシ」。フィード（カタログ）には出さなくて大丈夫です。', '']
body += [f'![{i}]({raw}{i}.png)' for i in range(1, 7)]
body += ['', '**キャプション**（右上のボタンでコピー）', '```', cap, '```', '',
         f'残りの順番待ち：{left}本' + ('（そろそろ次のネタを Claude に頼んでください）' if left <= 3 else '')]
subprocess.run(['gh', 'issue', 'create', '--title', ('【確認用】' if os.environ.get('REMAKE') else '') + f'【MoDi】リール {title}', '--body', '\n'.join(body)], check=True)
