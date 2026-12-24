"""「止めて」と返信された投稿を、自動投稿から外す：python koyomi/hold.py "【こよみ】k23 …" """
import json, os, re, sys
m = re.match(r'(?:【確認用】)?【こよみ】(k\d+)\b', sys.argv[1])
if m:
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'state.json')
    s = json.load(open(p))
    s['hold'] = sorted(set(s.get('hold', [])) | {m[1]})
    json.dump(s, open(p, 'w'), ensure_ascii=False, indent=1)
    print(m[1])
