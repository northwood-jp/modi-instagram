"""できたリールを1つの zip にまとめる（リールの動画・画像・キャプション）。
使い方：python knowledge/pack.py kf03"""
import os, re, sys, glob, zipfile
pid = sys.argv[1]
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', pid)
cap = open(os.path.join(d, 'caption.txt'), encoding='utf-8').read()
tags = ' '.join(re.findall(r'#[^\s#（）()]*[^\s#（）()0-9][^\s#（）()]*', cap))
folder = f'MoDi_{pid}/'
with zipfile.ZipFile(os.path.join(d, f'{pid}.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(d, 'reel.mp4'), f'{folder}リール.mp4')
    for p in sorted(glob.glob(os.path.join(d, '*.png')), key=lambda p: int(os.path.basename(p).split('.')[0])):
        z.write(p, f'{folder}画像_{os.path.basename(p)}')
    z.writestr(f'{folder}キャプション（全部）.txt', cap)
    z.writestr(f'{folder}キャプション（ハッシュタグだけ）.txt', tags + '\n')
print('まとめました：', pid)
