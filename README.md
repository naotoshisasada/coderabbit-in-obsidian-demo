# GitHub to Obsidian Markdown Converter

GitHubのIssueとPull Requestを取得し、Obsidian用のマークダウンファイルに変換するツールです。レビュアーごとのフィードバック分析、双方向リンク、ネットワーク可視化に対応しています。

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## ✨ 主な機能

### 📥 データ取得・分析
- **GitHubデータ取得**: Issues、Pull Requests、コメント、レビューを一括取得
- **レビュアー分析**: レビュアーごとのフィードバックを自動集計
- **アバター取得**: レビュアーのGitHubアバター画像を自動ダウンロード

### 📝 マークダウン生成
- **Issue/PRファイル**: 各Issue/PRを個別のマークダウンファイルとして生成
- **レビュアーサマリー**: レビュアーごとの統計情報とフィードバック履歴
- **双方向リンク**: ファイル間の相互参照を自動生成
- **タグ非生成**: 半角`#`を全角`＃`に置換してObsidianのタグ機能と干渉しない

### 🧹 クリーンアップ
- **Bot除外**: GitHub Actions、Dependabot、CodeRabbitなどのBotを自動除外
- **低リンクファイル削除**: バックリンクが少ないファイルを自動削除
- **Orphanリンク削除**: 存在しないファイルへのリンクを自動削除

### 🔗 Obsidian統合
- **Wikiリンク形式**: `[[filename]]`形式でファイル間をリンク
- **フロントマター**: タグ、メタデータをYAML形式で記述
- **画像埋め込み**: レビュアーアバターをフロントマターで指定
- **Juggl対応**: ネットワークグラフ可視化に対応

## 📋 前提条件

- Python 3.8以上
- GitHub Personal Access Token
- Obsidian (推奨)

## 🚀 セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/yourusername/gh2md-demo.git
cd gh2md-demo
```

### 2. 仮想環境の作成(推奨)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 4. 環境変数の設定

`.env.example`をコピーして`.env`ファイルを作成:

```bash
cp .env.example .env
```

`.env`ファイルを編集:

```env
GITHUB_TOKEN=ghp_your_github_personal_access_token
GITHUB_REPO_OWNER=your_repo_owner
GITHUB_REPO_NAME=your_repo_name
```

#### GitHub Personal Access Tokenの取得

1. [GitHub Settings > Developer settings > Personal access tokens](https://github.com/settings/tokens)
2. "Generate new token (classic)" をクリック
3. 以下のスコープを選択:
   - `repo` (プライベートリポジトリの場合)
   - `public_repo` (パブリックリポジトリの場合)
4. トークンを生成してコピーし、`.env`に貼り付け

### 5. 設定ファイルの作成(オプション)

```bash
cp config.yaml.example config.yaml
```

`config.yaml`で出力先やフィルタ条件をカスタマイズできます。

## 📖 使い方

### 基本的な実行

```bash
cd src
python main.py
```

メニューが表示されるので、実行したいステップを選択します:

```
実行モードを選択してください:
============================================================
1. ステップ1: GitHubからデータ取得
2. ステップ2: レビュアーアバター取得
3. ステップ3: フィードバック分析
4. ステップ4: マークダウン生成
5. ステップ5: 不要ファイル削除
------------------------------------------------------------
選択 (1-5):
```

### 推奨ワークフロー

初回実行時は、ステップ1から順番に実行してください:

1. **ステップ1**: GitHubからIssue/PRデータを取得 → `Assets/data/`に保存
2. **ステップ2**: レビュアーのアバター画像を取得 → `Assets/images/`に保存
3. **ステップ3**: フィードバックをレビュアーごとに分析 → `Assets/data/`に保存
4. **ステップ4**: マークダウンファイルを生成 → `Assets/`に保存
5. **ステップ5**: 不要なファイルをクリーンアップ

### 生成されるファイル構造

```
gh2md-demo/
├── Assets/
│   ├── data/                    # JSONデータ
│   │   ├── issues.json
│   │   ├── pull_requests.json
│   │   └── reviewer_analysis.json
│   ├── images/                  # アバター画像
│   │   ├── username1.png
│   │   └── username2.png
│   ├── issues/                  # Issueマークダウン
│   │   ├── issue_1.md
│   │   └── issue_2.md
│   ├── pull_requests/           # PRマークダウン
│   │   ├── pr_1.md
│   │   └── pr_2.md
│   └── reviewers/               # レビュアーサマリー
│       ├── username1.md
│       └── username2.md
└── coderabbit.md                # CodeRabbitサマリー(ルート)
```

## 📄 生成されるファイルの例

### Issue用マークダウン

```markdown
---
tags:
  - github
  - issue
status: open
author: username
created: 2025-12-31
---

＃ Issue ＃123: バグ修正のお願い

＃＃ 基本情報

- **作成者**: [[username]]
- **ステータス**: open
- **ラベル**: bug, help wanted
- **作成日**: 2025-12-31 10:00

＃＃ 説明

バグの詳細...

＃＃ コメント一覧

＃＃＃ [[reviewer1]] (2025-12-31 11:00)

コメント内容...

---

＃＃ バックリンク

- [[reviewer1]]
- [[reviewer2]]
```

### レビュアーサマリー

```markdown
---
tags:
  - github
  - reviewer-summary
reviewer: username
repository: owner/repo
generated: 2025-12-31
image: ./Assets/images/username.png
---

＃ [[username]] のフィードバックサマリー

＃＃ 統計情報

- **総フィードバック数**: 45
- **Issue コメント**: 10
- **PR レビュー**: 20
  - Approved: 15
  - Changes Requested: 3
  - Commented: 2
- **PR コードレビューコメント**: 15

＃＃ 最近のフィードバック

＃＃＃ プルリクエストレビュー

＃＃＃＃ [[pr_123|PR ＃123: 新機能追加]]

- **日時**: 2025-12-31 10:00
- **状態**: 承認済み
- **コメント**: LGTM!

---

＃＃ バックリンク

- [[issue_10]]
- [[pr_123]]
- [[pr_456]]
```

## ⚙️ 設定のカスタマイズ

`config.yaml`で以下の設定が可能です:

```yaml
github:
  state: all              # all, open, closed
  max_issues: 100         # 取得する最大Issue数
  max_prs: 100           # 取得する最大PR数

obsidian:
  vault_path: ./Assets   # 出力先フォルダ
```

## 🔧 ステップ5のクリーンアップ詳細

### Bot/システムファイルの削除

以下のパターンに一致するレビュアーファイルを削除:
- `*bot*`, `*[bot]*`, `*_bot_*`
- `github-actions`, `dependabot`, `renovate`, `codecov`
- `claude`, `copilot`
- `*-ci`, `*-bot`

**例外**: `coderabbit.md`は保持されます

### 低リンクファイルの削除

- **Issues**: 2件未満のバックリンクしかないIssueファイルを削除
- **PRs**: 2件未満のバックリンクしかないPRファイルを削除

### Orphanリンクの削除

存在しないファイルへのリンク(例: `[[deleted_file]]`)を自動削除します。

## 🎨 Obsidianでの活用

### Jugglプラグインでネットワーク可視化

1. Obsidianに[Juggl](https://github.com/HEmile/juggl)プラグインをインストール
2. 任意のノートに以下を追加:

```markdown
# CodeRabbitネットワーク図

```juggl
local: coderabbit
depth: 5
layout: cola
query: file:.md -tag:#*
height: 600px
```
```

3. プレビューモードでネットワークグラフが表示されます

### おすすめプラグイン

- **Juggl**: ネットワークグラフ可視化
- **Dataview**: データクエリと集計
- **Templater**: テンプレート管理

## 🐛 トラブルシューティング

### エラー: GITHUB_TOKEN が設定されていません

`.env`ファイルが正しく作成されているか確認してください。

### エラー: GitHub APIからのデータ取得に失敗しました

- GitHub Personal Access Tokenが有効か確認
- リポジトリ名とオーナー名が正しいか確認
- [APIレート制限](https://docs.github.com/ja/rest/overview/resources-in-the-rest-api#rate-limiting)に達していないか確認

### 双方向リンクが生成されない

ステップ4を実行後、各マークダウンファイルの末尾に「バックリンク」セクションが追加されます。追加されない場合は、ステップ4を再実行してください。

### Orphanリンクが残っている

ステップ5を実行すると、存在しないファイルへのリンクが削除されます。

## 📝 ライセンス

MIT License
