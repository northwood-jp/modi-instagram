# こそだて こよみ の Instagram 投稿

- `posts.json` … 投稿の順番待ち（2026-12-05 から制度が中心、あるあるは週1本くらい）。上から順に作られる。
- `render.py` … 画像7枚（表紙・中身・最後のこよみ案内）とキャプションを `out/<id>/` に作る。文字があふれていたら `warnings.txt` に書く。
- `state.json` … 作り終えた投稿のID。
- `.github/workflows/koyomi.yml` … 毎朝6時（日本時間）に1本作って、Issue で知らせる。
- イラストは Loose Drawing（loosedrawing.com）の素材。再配布できないので、このリポジトリには置かず、作るたびにこよみのサイトから読む。

決めたこと（投稿の型・トーン＆マナー・結果）は、こよみのリポジトリ（northwood-jp/kosodate-koyomi）の CLAUDE.md「インスタの投稿の作り方とトーン＆マナー」にまとめている。
