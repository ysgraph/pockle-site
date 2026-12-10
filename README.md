# pockle-site

Pockle の公開サイト（https://pockle.frameout.jp ）。GitHub Pages で `main` の直下をそのまま公開している。

| パス | ファイル |
| -- | -- |
| `/` | `index.html` |
| `/privacy` | `privacy.html` |
| `/terms` | `terms.html` |

## 文面を直すとき

1. 正本は Linear のドキュメント「Pockle｜規約・ポリシーと提出準備」の確定版（プライバシーポリシー・利用規約）。先に Linear を直す。
2. 確定版の本文（`# タイトル` から最後まで）を `src/privacy.md` / `src/terms.md` に貼る。
3. `python3 tools/build.py` で `privacy.html` / `terms.html` / `index.html` を作り直す。
4. `main` に入ると 1〜2 分で公開される。

見た目は `assets/site.css`、目次の追従は `assets/toc.js`。デザインは Figma「Pockle」のページ「Web - Privacy Policy / Terms」。

全ページ `noindex`。アクセス解析・Cookie は使っていない（使うならプライバシーポリシーの「この公開ページについて」を先に直す）。
