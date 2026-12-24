# こそだて こよみ の Instagram 投稿

- `posts.json` … 投稿の順番待ち（2026-12-05 から制度が中心、あるあるは週1本くらい）。上から順に作られる。
- `render.py` … 画像7枚（表紙・中身・最後のこよみ案内）とキャプションを `out/<id>/` に作る。文字があふれていたら `warnings.txt` に書く。
- `pack.py` … できた投稿を `out/<id>/<id>.zip` にまとめる（フィードの画像・リールの動画・キャプション全部／ハッシュタグだけ）。お知らせからワンクリックでダウンロード。
- `state.json` … 作り終えた投稿のID。
- `.github/workflows/koyomi.yml` … 毎朝6時（日本時間）に1本作って、Issue で知らせる。
- イラストは Loose Drawing（loosedrawing.com）の素材。再配布できないので、このリポジトリには置かず、作るたびにこよみのサイトから読む。

決めたこと（投稿の型・トーン＆マナー・結果）は、こよみのリポジトリ（northwood-jp/kosodate-koyomi）の CLAUDE.md「インスタの投稿の作り方とトーン＆マナー」にまとめている。

## 自動投稿（2026-12-24 作成。**いまは MODE=off で、まだ載せない**）

- `poster/worker.js` … Cloudflare Worker「koyomi-poster」（毎時10分）。その日に作った投稿を、9時ごろフィード・18時ごろリールとして Instagram の公式の仕組みで載せる。リールは音なし（公式の仕組みでは、アプリの音楽を付けられない）。
- 迷ったら載せない：作って2時間は待つ・文字あふれの注意が出た投稿は載せない・載ったか分からなければやり直さない・制限のサインが出たら全部止まる（KV の `paused` を消すと再開）。
- **止めたいとき**：お知らせのメールに「止めて」と返信（`.github/workflows/koyomi-hold.yml`）。
- `check.py` … 毎朝の見張り。きのうの分が載っていない・鍵が切れそう・動いていないときだけ Issue で知らせる。状態は Worker の `/status` で見られる。
- 鍵：Cloudflare の秘密の値 `IG_TOKEN`（**ケンさんが入れる。未**）。60日で切れるが、7日ごとに自動で延ばす。
- 試験：`node koyomi/poster/test.mjs`（にせの相手で動く）。公開：`koyomi/poster` で `wrangler deploy`。
- 始める順番：①Meta で登録して鍵を作る ②`wrangler secret put IG_TOKEN` ③`MODE` を `dry` にして1日試す（載せる直前まで）④`live` にする。
