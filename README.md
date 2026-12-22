# recruit-blog-reels

採用ブログ（recruit-blog.srce.jp）の記事から作ったリール動画を、Instagram（@srce.recruit.blog）へ投稿するための置き場です。

## 流れ

1. Claudeが記事から動画・投稿文を作り、`reels/<記事スラッグ>/` に入れてプルリクエストを出す
2. 人がプルリクエストで動画と投稿文を確認する
3. OKなら「Merge」を押す → GitHub Actionsが自動でInstagramに投稿
4. 投稿後、`meta.json` が `"status": "posted"` に書き換わり、投稿URLが記録される

## フォルダの中身

```
reels/<slug>/
  reel.mp4      動画（1080×1920）
  caption.txt   投稿文（「【投稿メモ」より下は投稿されない）
  meta.json     {"status": "ready"} → 投稿後 "posted"
```

## 必要な設定（Settings → Secrets and variables → Actions）

| 名前 | 中身 |
|---|---|
| `IG_ACCESS_TOKEN` | Instagramのアクセストークン（60日有効・月2回自動延長） |
| `IG_USER_ID` | InstagramのユーザーID（数字） |
| `GH_PAT` | （任意）トークン自動延長の保存用 |

## テスト

Actions → 「Instagramへ投稿」→ Run workflow（「テストのみ」にチェック）で、投稿せずに動画の受け渡しまで確認できる。
