"""Obsidian用のマークダウンファイルを生成するモジュール"""

import os
from typing import Dict, List
from datetime import datetime


class MarkdownGenerator:
    """Obsidian用のマークダウンファイルを生成するクラス"""
    
    def __init__(self, vault_path: str, config: Dict):
        """
        Args:
            vault_path: Obsidian vaultのパス
            config: マークダウン生成の設定
        """
        self.vault_path = vault_path
        self.config = config
        
        # フォルダパスを設定
        self.issues_folder = os.path.join(vault_path, config.get("issues_folder", "issues"))
        self.prs_folder = os.path.join(vault_path, config.get("pull_requests_folder", "pull_requests"))
        self.reviewers_folder = os.path.join(vault_path, config.get("reviewers_folder", "reviewers"))
        
        # フォルダを作成
        os.makedirs(self.issues_folder, exist_ok=True)
        os.makedirs(self.prs_folder, exist_ok=True)
        os.makedirs(self.reviewers_folder, exist_ok=True)
    
    def _sanitize_username(self, username: str) -> str:
        """
        ユーザー名をObsidianのリンクに適した形式にサニタイズ
        
        Args:
            username: 元のユーザー名
            
        Returns:
            サニタイズされたユーザー名
        """
        # [bot]を_bot_に置換
        return username.replace('[', '_').replace(']', '_')
    
    def _get_reviewer_link(self, username: str) -> str:
        """
        レビュアーへのリンクを生成
        
        Args:
            username: レビュアー名
            
        Returns:
            Obsidianリンク形式の文字列
        """
        sanitized = self._sanitize_username(username)
        return f"[[{sanitized}]]"
    
    def _replace_hash_signs(self, content: str) -> str:
        """
        コンテンツ内の半角シャープを全角シャープに置換
        
        Args:
            content: 元のコンテンツ
            
        Returns:
            置換後のコンテンツ
        """
        return content.replace('#', '＃')
    
    def generate_issue_md(self, issue: Dict) -> str:
        """
        Issue用のマークダウンファイルを生成
        
        Args:
            issue: Issue情報
            
        Returns:
            生成されたファイルのパス
        """
        filename = f"issue_{issue['number']}.md"
        filepath = os.path.join(self.issues_folder, filename)
        
        # フロントマターを生成
        frontmatter = self._generate_frontmatter({
            "tags": ["github", "issue"],
            "status": issue["state"],
            "author": self._sanitize_username(issue["author"]),
            "participants": [self._sanitize_username(u) for u in list(set([c["user"] for c in issue["comments"]] + [issue["author"]]))],
            "created": issue["created_at"].strftime("%Y-%m-%d"),
            "updated": issue["updated_at"].strftime("%Y-%m-%d")
        })
        
        # マークダウン本文を生成
        content = f"{frontmatter}\n"
        content += f"# Issue #{issue['number']}: {issue['title']}\n\n"
        
        # 基本情報
        content += "## 基本情報\n\n"
        content += f"- **作成者**: {self._get_reviewer_link(issue['author'])}\n"
        content += f"- **ステータス**: {issue['state']}\n"
        if issue["labels"]:
            content += f"- **ラベル**: {', '.join(issue['labels'])}\n"
        content += f"- **作成日**: {issue['created_at'].strftime('%Y-%m-%d %H:%M')}\n"
        content += f"- **最終更新**: {issue['updated_at'].strftime('%Y-%m-%d %H:%M')}\n"
        if issue["closed_at"]:
            content += f"- **クローズ日**: {issue['closed_at'].strftime('%Y-%m-%d %H:%M')}\n"
        content += "\n"
        
        # 本文
        if issue["body"]:
            content += "## 説明\n\n"
            content += f"{issue['body']}\n\n"
        
        # コメント
        if issue["comments"]:
            content += "## コメント一覧\n\n"
            for comment in issue["comments"]:
                content += f"### {self._get_reviewer_link(comment['user'])} ({comment['created_at'].strftime('%Y-%m-%d %H:%M')})\n\n"
                content += f"{comment['body']}\n\n"
        
        # GitHubリンク
        if self.config.get("include_github_links", True):
            content += "## リンク\n\n"
            content += f"- [GitHubで見る]({issue['url']})\n"
        
        # ファイルに書き込み
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self._replace_hash_signs(content))
        
        return filepath
    
    def generate_pr_md(self, pr: Dict) -> str:
        """
        PR用のマークダウンファイルを生成
        
        Args:
            pr: PR情報
            
        Returns:
            生成されたファイルのパス
        """
        filename = f"pr_{pr['number']}.md"
        filepath = os.path.join(self.prs_folder, filename)
        
        # レビュアーのリストを作成
        reviewers = [self._sanitize_username(u) for u in list(set([r["user"] for r in pr["reviews"]] + pr["reviewers"]))]
        
        # フロントマターを生成
        frontmatter = self._generate_frontmatter({
            "tags": ["github", "pr", "code-review"],
            "status": pr["state"],
            "merged": pr["merged"],
            "author": self._sanitize_username(pr["author"]),
            "reviewers": reviewers,
            "created": pr["created_at"].strftime("%Y-%m-%d"),
            "updated": pr["updated_at"].strftime("%Y-%m-%d")
        })
        
        # マークダウン本文を生成
        content = f"{frontmatter}\n"
        content += f"# PR #{pr['number']}: {pr['title']}\n\n"
        
        # 基本情報
        content += "## 基本情報\n\n"
        content += f"- **作成者**: {self._get_reviewer_link(pr['author'])}\n"
        content += f"- **ステータス**: {pr['state']}\n"
        content += f"- **マージ済み**: {'はい' if pr['merged'] else 'いいえ'}\n"
        if reviewers:
            content += f"- **レビュアー**: {', '.join([self._get_reviewer_link(r) for r in reviewers])}\n"
        if pr["labels"]:
            content += f"- **ラベル**: {', '.join(pr['labels'])}\n"
        content += f"- **作成日**: {pr['created_at'].strftime('%Y-%m-%d %H:%M')}\n"
        content += f"- **最終更新**: {pr['updated_at'].strftime('%Y-%m-%d %H:%M')}\n"
        if pr["merged_at"]:
            content += f"- **マージ日**: {pr['merged_at'].strftime('%Y-%m-%d %H:%M')}\n"
        content += "\n"
        
        # 本文
        if pr["body"]:
            content += "## 説明\n\n"
            content += f"{pr['body']}\n\n"
        
        # レビューサマリー
        if pr["reviews"]:
            content += "## レビューサマリー\n\n"
            
            # レビュアーごとにグループ化
            reviews_by_user = {}
            for review in pr["reviews"]:
                user = review["user"]
                if user not in reviews_by_user:
                    reviews_by_user[user] = []
                reviews_by_user[user].append(review)
            
            for user, reviews in reviews_by_user.items():
                content += f"### {self._get_reviewer_link(user)} からのフィードバック\n\n"
                
                # 最新のレビュー状態を表示
                latest_review = max(reviews, key=lambda r: r["submitted_at"])
                state_ja = self._translate_review_state(latest_review["state"])
                content += f"**承認状況**: {state_ja}\n\n"
                
                # レビューコメント
                for review in sorted(reviews, key=lambda r: r["submitted_at"]):
                    if review["body"]:
                        content += f"#### レビュー ({review['submitted_at'].strftime('%Y-%m-%d %H:%M')})\n\n"
                        content += f"{review['body']}\n\n"
        
        # コードレビューコメント
        if pr["review_comments"]:
            content += "## コードレビューコメント\n\n"
            
            # ユーザーごとにグループ化
            comments_by_user = {}
            for comment in pr["review_comments"]:
                user = comment["user"]
                if user not in comments_by_user:
                    comments_by_user[user] = []
                comments_by_user[user].append(comment)
            
            for user, comments in comments_by_user.items():
                content += f"### {self._get_reviewer_link(user)}\n\n"
                for comment in sorted(comments, key=lambda c: c["created_at"]):
                    content += f"#### {comment['path']}"
                    if comment.get("line"):
                        content += f" (L{comment['line']})"
                    content += f" - {comment['created_at'].strftime('%Y-%m-%d %H:%M')}\n\n"
                    content += f"{comment['body']}\n\n"
        
        # 通常のコメント
        if pr["issue_comments"]:
            content += "## コメント\n\n"
            for comment in pr["issue_comments"]:
                content += f"### {self._get_reviewer_link(comment['user'])} ({comment['created_at'].strftime('%Y-%m-%d %H:%M')})\n\n"
                content += f"{comment['body']}\n\n"
        
        # GitHubリンク
        if self.config.get("include_github_links", True):
            content += "## リンク\n\n"
            content += f"- [GitHubで見る]({pr['url']})\n"
        
        # ファイルに書き込み
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self._replace_hash_signs(content))
        
        return filepath
    
    def generate_reviewer_summary(self, reviewer: str, data: Dict, repo_name: str) -> str:
        """
        レビュアー別サマリーのマークダウンファイルを生成
        
        Args:
            reviewer: レビュアー名
            data: レビュアーのフィードバックデータ
            repo_name: リポジトリ名
            
        Returns:
            生成されたファイルのパス
        """
        filename = f"{self._sanitize_username(reviewer)}.md"
        
        # CodeRabbitの場合はプロジェクトルートに配置、それ以外はreviewersフォルダに配置
        is_coderabbit = reviewer.lower() in ['coderabbitai', 'coderabbit']
        if is_coderabbit:
            # プロジェクトルート(vault_pathの親ディレクトリ)に配置
            project_root = os.path.dirname(self.vault_path)
            filepath = os.path.join(project_root, filename)
        else:
            filepath = os.path.join(self.reviewers_folder, filename)
        
        # 画像パスを決定(すべてプロジェクトルートからの相対パス)
        sanitized_name = self._sanitize_username(reviewer)
        image_path = f"./Assets/images/{sanitized_name}.png"
        
        # フロントマターを生成(画像パスを含む)
        frontmatter = self._generate_frontmatter({
            "tags": ["github", "reviewer-summary"],
            "reviewer": self._sanitize_username(reviewer),
            "repository": repo_name,
            "generated": datetime.now().strftime("%Y-%m-%d"),
            "image": image_path
        })
        
        # マークダウン本文を生成
        content = f"{frontmatter}\n"
        
        content += f"# [[{sanitized_name}]] のフィードバックサマリー\n\n"
        
        # 統計情報
        stats = data["stats"]
        content += "## 統計情報\n\n"
        content += f"- **総フィードバック数**: {data['total_feedbacks']}\n"
        content += f"- **Issue コメント**: {stats['issue_comment_count']}\n"
        content += f"- **PR レビュー**: {stats['pr_review_count']}\n"
        content += f"  - Approved: {stats['approved_count']}\n"
        content += f"  - Changes Requested: {stats['changes_requested_count']}\n"
        content += f"  - Commented: {stats['commented_count']}\n"
        content += f"- **PR コードレビューコメント**: {stats['pr_review_comment_count']}\n"
        content += f"- **PR コメント**: {stats['pr_issue_comment_count']}\n\n"
        
        # 最近のフィードバック
        content += "## 最近のフィードバック\n\n"
        
        # PRレビュー
        if data["pr_reviews"]:
            content += "### プルリクエストレビュー\n\n"
            # 最新10件を表示
            recent_reviews = sorted(data["pr_reviews"], key=lambda r: r["submitted_at"], reverse=True)[:10]
            for review in recent_reviews:
                state_ja = self._translate_review_state(review["state"])
                content += f"#### [[pr_{review['pr_number']}|PR #{review['pr_number']}: {review['pr_title']}]]\n\n"
                content += f"- **日時**: {review['submitted_at'].strftime('%Y-%m-%d %H:%M')}\n"
                content += f"- **状態**: {state_ja}\n"
                if review["body"]:
                    content += f"- **コメント**: {review['body'][:100]}{'...' if len(review['body']) > 100 else ''}\n"
                content += "\n"
        
        # コードレビューコメント
        if data["pr_review_comments"]:
            content += "### コードレビューコメント\n\n"
            recent_comments = sorted(data["pr_review_comments"], key=lambda c: c["created_at"], reverse=True)[:10]
            for comment in recent_comments:
                content += f"#### [[pr_{comment['pr_number']}|PR #{comment['pr_number']}: {comment['pr_title']}]]\n\n"
                content += f"- **日時**: {comment['created_at'].strftime('%Y-%m-%d %H:%M')}\n"
                content += f"- **ファイル**: `{comment['path']}`"
                if comment.get("line"):
                    content += f" (L{comment['line']})"
                content += "\n"
                content += f"- **コメント**: {comment['body'][:100]}{'...' if len(comment['body']) > 100 else ''}\n\n"
        
        # Issueコメント
        if data["issue_comments"]:
            content += "### Issueコメント\n\n"
            recent_comments = sorted(data["issue_comments"], key=lambda c: c["created_at"], reverse=True)[:10]
            for comment in recent_comments:
                content += f"#### [[issue_{comment['issue_number']}|Issue #{comment['issue_number']}: {comment['issue_title']}]]\n\n"
                content += f"- **日時**: {comment['created_at'].strftime('%Y-%m-%d %H:%M')}\n"
                content += f"- **コメント**: {comment['body'][:100]}{'...' if len(comment['body']) > 100 else ''}\n\n"
        
        # ファイルに書き込み
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self._replace_hash_signs(content))
        
        return filepath
    
    def _generate_frontmatter(self, metadata: Dict) -> str:
        """
        Obsidian用のフロントマター(YAML)を生成
        
        Args:
            metadata: メタデータ
            
        Returns:
            フロントマター文字列
        """
        frontmatter = "---\n"
        for key, value in metadata.items():
            if isinstance(value, list):
                if value:
                    frontmatter += f"{key}:\n"
                    for item in value:
                        frontmatter += f"  - {item}\n"
            elif isinstance(value, bool):
                frontmatter += f"{key}: {str(value).lower()}\n"
            else:
                frontmatter += f"{key}: {value}\n"
        frontmatter += "---\n"
        return frontmatter
    
    def _translate_review_state(self, state: str) -> str:
        """
        レビュー状態を日本語に変換
        
        Args:
            state: レビュー状態
            
        Returns:
            日本語のレビュー状態
        """
        translations = {
            "APPROVED": "承認",
            "CHANGES_REQUESTED": "変更要求",
            "COMMENTED": "コメント",
            "DISMISSED": "却下"
        }
        return translations.get(state, state)
