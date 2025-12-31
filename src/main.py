"""GitHub Feedback Analyzer for Obsidian - メインスクリプト"""

import os
import sys
import yaml
from dotenv import load_dotenv
from github_fetcher import GitHubFetcher
from feedback_analyzer import FeedbackAnalyzer
from markdown_generator import MarkdownGenerator
from avatar_fetcher import AvatarFetcher
from markdown_cleaner import MarkdownCleaner
from data_manager import save_json, load_json, get_data_path, data_exists


def load_config(config_path: str = "config.yaml") -> dict:
    """
    設定ファイルを読み込む
    
    Args:
        config_path: 設定ファイルのパス
        
    Returns:
        設定データ
    """
    # デフォルト設定
    default_config = {
        "obsidian": {
            "vault_path": "./Assets",
            "issues_folder": "issues",
            "pull_requests_folder": "pull_requests",
            "reviewers_folder": "reviewers"
        },
        "github": {
            "issue_state": "all",
            "pr_state": "all",
            "max_issues": None,
            "max_prs": None,
            "days_back": None
        },
        "markdown": {
            "include_tags": True,
            "include_status": True,
            "include_dates": True,
            "include_github_links": True,
            "code_syntax_highlight": True
        }
    }
    
    # 設定ファイルが存在する場合は読み込む
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            user_config = yaml.safe_load(f)
            # デフォルト設定とマージ
            if user_config:
                for key in default_config:
                    if key in user_config:
                        default_config[key].update(user_config[key])
    
    return default_config


def step1_fetch_data(github_token: str, repo_owner: str, repo_name: str, config: dict) -> None:
    """
    ステップ1: GitHubからデータを取得してJSONに保存
    
    Args:
        github_token: GitHub Personal Access Token
        repo_owner: リポジトリのオーナー名
        repo_name: リポジトリ名
        config: 設定データ
    """
    print("\n" + "=" * 60)
    print("ステップ 1/4: GitHubからデータを取得中...")
    print("=" * 60)
    
    fetcher = GitHubFetcher(github_token, repo_owner, repo_name)
    
    # レート制限を確認
    rate_limit = fetcher.get_rate_limit()
    print(f"API レート制限: {rate_limit['core']['remaining']}/{rate_limit['core']['limit']}")
    print()
    
    # Issueを取得
    print("Issueを取得中...")
    issues = fetcher.fetch_issues(
        state=config["github"]["issue_state"],
        max_count=config["github"]["max_issues"],
        days_back=config["github"]["days_back"]
    )
    
    # JSONに保存
    save_json(get_data_path('issues.json'), issues)
    print()
    
    # PRを取得
    print("プルリクエストを取得中...")
    pull_requests = fetcher.fetch_pull_requests(
        state=config["github"]["pr_state"],
        max_count=config["github"]["max_prs"],
        days_back=config["github"]["days_back"]
    )
    
    # JSONに保存
    save_json(get_data_path('pull_requests.json'), pull_requests)
    print()
    
    print("✅ ステップ1完了: データをJSONファイルに保存しました")
    print()


def step2_fetch_avatars(github_token: str) -> None:
    """
    ステップ2: レビュアーのアバター画像を取得
    
    Args:
        github_token: GitHub Personal Access Token
    """
    print("\n" + "=" * 60)
    print("ステップ 2/4: レビュアーのアバター画像を取得中...")
    print("=" * 60)
    
    # データの存在確認
    if not data_exists('reviewer_analysis.json'):
        print("❌ エラー: reviewer_analysis.json が見つかりません")
        print("   先にステップ1とステップ3を実行してください")
        return
    
    # レビュアーデータを読み込み
    reviewer_data = load_json(get_data_path('reviewer_analysis.json'))
    print()
    
    # アバター取得(./Assets/imagesに保存)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    images_dir = os.path.join(project_root, 'Assets', 'images')
    fetcher = AvatarFetcher(github_token, output_dir=images_dir)
    avatar_paths = fetcher.fetch_all_avatars(reviewer_data)
    
    print()
    print(f"✅ ステップ2完了: {len(avatar_paths)}件のアバター画像を取得しました")
    print(f"📁 出力先: {os.path.abspath(images_dir)}")
    print()


def step3_analyze_feedback() -> None:
    """
    ステップ3: JSONからデータを読み込んでフィードバックを分析
    """
    print("\n" + "=" * 60)
    print("ステップ 3/4: フィードバックを分析中...")
    print("=" * 60)
    
    # データの存在確認
    if not data_exists('issues.json') or not data_exists('pull_requests.json'):
        print("❌ エラー: データファイルが見つかりません")
        print("   先にステップ1を実行してください")
        return
    
    # JSONから読み込み
    issues = load_json(get_data_path('issues.json'))
    pull_requests = load_json(get_data_path('pull_requests.json'))
    print()
    
    # 分析
    analyzer = FeedbackAnalyzer(issues, pull_requests)
    reviewer_data = analyzer.analyze_by_reviewer()
    
    print(f"レビュアー数: {len(reviewer_data)}")
    
    # トップレビュアーを表示
    top_reviewers = analyzer.get_top_reviewers(limit=10)
    if top_reviewers:
        print("\nトップレビュアー:")
        for i, (reviewer, count) in enumerate(top_reviewers, 1):
            print(f"  {i}. @{reviewer}: {count} フィードバック")
    print()
    
    # JSONに保存
    save_json(get_data_path('reviewer_analysis.json'), reviewer_data)
    print()
    
    print("✅ ステップ3完了: 分析結果をJSONファイルに保存しました")
    print()


def step4_generate_markdown(repo_owner: str, repo_name: str, config: dict) -> None:
    """
    ステップ4: JSONからデータを読み込んでマークダウンを生成
    
    Args:
        repo_owner: リポジトリのオーナー名
        repo_name: リポジトリ名
        config: 設定データ
    """
    print("\n" + "=" * 60)
    print("ステップ 4/4: マークダウンファイルを生成中...")
    print("=" * 60)
    
    # データの存在確認
    if not data_exists('issues.json') or not data_exists('pull_requests.json') or not data_exists('reviewer_analysis.json'):
        print("❌ エラー: データファイルが見つかりません")
        print("   先にステップ1とステップ2を実行してください")
        return
    
    # JSONから読み込み
    issues = load_json(get_data_path('issues.json'))
    pull_requests = load_json(get_data_path('pull_requests.json'))
    reviewer_data = load_json(get_data_path('reviewer_analysis.json'))
    print()
    
    vault_path = config["obsidian"]["vault_path"]
    generator = MarkdownGenerator(vault_path, config["obsidian"])
    
    # Issueのマークダウンを生成
    print(f"Issueのマークダウンを生成中... ({len(issues)}件)")
    for issue in issues:
        filepath = generator.generate_issue_md(issue)
        print(f"  ✓ {os.path.basename(filepath)}")
    print()
    
    # PRのマークダウンを生成
    print(f"PRのマークダウンを生成中... ({len(pull_requests)}件)")
    for pr in pull_requests:
        filepath = generator.generate_pr_md(pr)
        print(f"  ✓ {os.path.basename(filepath)}")
    print()
    
    # レビュアー別サマリーを生成
    print(f"レビュアー別サマリーを生成中... ({len(reviewer_data)}件)")
    for reviewer, data in reviewer_data.items():
        filepath = generator.generate_reviewer_summary(reviewer, data, f"{repo_owner}/{repo_name}")
        print(f"  ✓ {os.path.basename(filepath)}")
    print()
    
    # 双方向リンクを作成
    print("双方向リンクを作成中...")
    from markdown_cleaner import MarkdownCleaner
    cleaner = MarkdownCleaner(vault_path)
    updated_counts = cleaner.add_bidirectional_links()
    print(f"  ✓ Reviewers: {updated_counts['reviewers']}件更新")
    print(f"  ✓ Issues: {updated_counts['issues']}件更新")
    print(f"  ✓ PRs: {updated_counts['pull_requests']}件更新")
    print()
    
    print("✅ ステップ4完了: すべてのマークダウンファイルが生成されました")
    print(f"📁 出力先: {os.path.abspath(vault_path)}")
    print()


def step5_cleanup_files(config: dict) -> None:
    """
    ステップ5: 不要なマークダウンファイルを削除
    
    Args:
        config: 設定データ
    """
    print("\n" + "=" * 60)
    print("ステップ 5/5: 不要なファイルを削除中...")
    print("=" * 60)
    
    vault_path = config["obsidian"]["vault_path"]
    cleaner = MarkdownCleaner(vault_path)
    
    # クリーンアップ実行
    results = cleaner.clean_all()
    
    # 最終的に残ったファイル数をカウント
    reviewers_folder = os.path.join(vault_path, 'reviewers')
    issues_folder = os.path.join(vault_path, 'issues')
    prs_folder = os.path.join(vault_path, 'pull_requests')
    
    reviewers_count = len([f for f in os.listdir(reviewers_folder) if f.endswith('.md')]) if os.path.exists(reviewers_folder) else 0
    issues_count = len([f for f in os.listdir(issues_folder) if f.endswith('.md')]) if os.path.exists(issues_folder) else 0
    prs_count = len([f for f in os.listdir(prs_folder) if f.endswith('.md')]) if os.path.exists(prs_folder) else 0
    
    # coderabbit.mdもカウント
    project_root = os.path.dirname(vault_path)
    if os.path.exists(os.path.join(project_root, 'coderabbit.md')):
        reviewers_count += 1
    
    print()
    print("✅ ステップ5完了: クリーンアップが完了しました")
    print(f"  - bot/システムファイル: {len(results['bot_files'])}件削除")
    print(f"  - Issueファイル: {len(results['issues'])}件削除")
    print(f"  - PRファイル: {len(results['pull_requests'])}件削除")
    
    # Orphanリンク削除の更新数を表示
    if 'orphan_links' in results:
        ol = results['orphan_links']
        print(f"  - Orphanリンク削除: Reviewers {ol['reviewers']}件, Issues {ol['issues']}件, PRs {ol['pull_requests']}件")
    
    print()
    print("📊 最終的に残ったファイル数:")
    print(f"  - Reviewers: {reviewers_count}件")
    print(f"  - Issues: {issues_count}件")
    print(f"  - Pull Requests: {prs_count}件")
    print()



def show_menu() -> str:
    """
    メニューを表示してユーザー入力を取得
    
    Returns:
        選択された番号(1-5)
    """
    print("\n" + "=" * 60)
    print("実行モードを選択してください:")
    print("=" * 60)
    print("1. ステップ1: GitHubからデータ取得")
    print("2. ステップ2: レビュアーアバター取得")
    print("3. ステップ3: フィードバック分析")
    print("4. ステップ4: マークダウン生成")
    print("5. ステップ5: 不要ファイル削除")
    print("-" * 60)
    
    while True:
        choice = input("選択 (1-5): ").strip()
        if choice in ['1', '2', '3', '4', '5']:
            return choice
        print("❌ 無効な選択です。1-5の数字を入力してください。")


def main():
    """メイン処理"""
    print("=" * 60)
    print("GitHub Feedback Analyzer for Obsidian")
    print("=" * 60)
    print()
    
    # 環境変数を読み込む
    load_dotenv()
    
    # 必要な環境変数を取得
    github_token = os.getenv("GITHUB_TOKEN")
    repo_owner = os.getenv("GITHUB_REPO_OWNER")
    repo_name = os.getenv("GITHUB_REPO_NAME")
    
    # 環境変数のチェック
    if not github_token:
        print("エラー: GITHUB_TOKEN が設定されていません")
        print(".env ファイルを作成し、GitHub Personal Access Token を設定してください")
        sys.exit(1)
    
    if not repo_owner or not repo_name:
        print("エラー: GITHUB_REPO_OWNER または GITHUB_REPO_NAME が設定されていません")
        print(".env ファイルにリポジトリ情報を設定してください")
        sys.exit(1)
    
    print(f"対象リポジトリ: {repo_owner}/{repo_name}")
    
    # 設定ファイルを読み込む
    config = load_config()
    
    try:
        choice = show_menu()
        
        if choice == '1':
            # ステップ1: データ取得
            step1_fetch_data(github_token, repo_owner, repo_name, config)
        
        elif choice == '2':
            # ステップ1.5: アバター取得
            step2_fetch_avatars(github_token)
        
        elif choice == '3':
            # ステップ2: フィードバック分析
            step3_analyze_feedback()
        
        elif choice == '4':
            # ステップ4: マークダウン生成
            step4_generate_markdown(repo_owner, repo_name, config)
        
        elif choice == '5':
            # ステップ5: 不要ファイル削除
            step5_cleanup_files(config)
        
    except KeyboardInterrupt:
        print("\n\n👋 中断されました")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
