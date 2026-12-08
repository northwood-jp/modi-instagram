"""できた投稿を1つの zip にまとめる（フィードの画像・リールの動画・キャプション）。
開くと「こよみ_k12/」のようなフォルダになる。お知らせ（Issue）からワンクリックでダウンロードできる。
使い方：python koyomi/pack.py k12"""
import os, re, sys, glob, zipfile

pid = sys.argv[1]
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', pid)
cap = open(os.path.join(d, 'caption.txt'), encoding='utf-8').read()

folder = f'こよみ_{pid}/'
with zipfile.ZipFile(os.path.join(d, f'{pid}.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    pngs = sorted(glob.glob(os.path.join(d, '*.png')), key=lambda p: int(os.path.basename(p).split('.')[0]))
    for p in pngs:
        z.write(p, f'{folder}フィード_{os.path.basename(p)}')
    if os.path.exists(os.path.join(d, 'reel.mp4')):
        z.write(os.path.join(d, 'reel.mp4'), f'{folder}リール.mp4')
    z.writestr(f'{folder}キャプション.txt', cap)
print('まとめました：', os.path.join(d, f'{pid}.zip'))
