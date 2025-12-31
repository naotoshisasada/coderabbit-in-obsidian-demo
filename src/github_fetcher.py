"""GitHub APIからデータを取得するモジュール"""

import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from github import Github, GithubException
from dateutil import parser as date_parser


class GitHubFetcher:
    """GitHub APIを使用してissueとPRのデータを取得するクラス"""
    
    def __init__(self, token: str, repo_owner: str, repo_name: str):
        """
        Args:
            token: GitHub Personal Access Token
            repo_owner: リポジトリのオーナー名
            repo_name: リポジトリ名
        """
        self.github = Github(token)
        self.repo = self.github.get_repo(f"{repo_owner}/{repo_name}")
        self.repo_owner = repo_owner
        self.repo_name = repo_name
    
    def fetch_issues(
        self, 
        state: str = "all", 
        max_count: Optional[int] = None,
        days_back: Optional[int] = None
    ) -> List[Dict]:
        """
        Issueとそのコメントを取得
        
        Args:
            state: 取得するissueの状態 ("all", "open", "closed")
            max_count: 取得する最大件数
            days_back: 取得する期間(日数)
            
        Returns:
            Issue情報のリスト
        """
        issues_data = []
        
        try:
            # Issueを取得 (PRを除外)
            issues = self.repo.get_issues(state=state, sort="updated", direction="desc")
            
            # 期間フィルタの設定
            cutoff_date = None
            if days_back:
                cutoff_date = datetime.now() - timedelta(days=days_back)
            
            count = 0
            for issue in issues:
                # PRは除外
                if issue.pull_request:
                    continue
                
                # 期間フィルタ
                if cutoff_date and issue.updated_at < cutoff_date:
                    continue
                
                # コメントを取得
                comments = []
                for comment in issue.get_comments():
                    comments.append({
                        "user": comment.user.login,
                        "created_at": comment.created_at,
                        "updated_at": comment.updated_at,
                        "body": comment.body
                    })
                
                # Issue情報を格納
                issues_data.append({
                    "number": issue.number,
                    "title": issue.title,
                    "state": issue.state,
                    "author": issue.user.login,
                    "created_at": issue.created_at,
                    "updated_at": issue.updated_at,
                    "closed_at": issue.closed_at,
                    "labels": [label.name for label in issue.labels],
                    "body": issue.body or "",
                    "comments": comments,
                    "url": issue.html_url
                })
                
                count += 1
                if max_count and count >= max_count:
                    break
                
                print(f"✓ Issue #{issue.number} を取得しました")
            
            print(f"\n合計 {len(issues_data)} 件のIssueを取得しました")
            
        except GithubException as e:
            print(f"エラー: GitHub APIからのデータ取得に失敗しました - {e}")
            raise
        
        return issues_data
    
    def fetch_pull_requests(
        self,
        state: str = "all",
        max_count: Optional[int] = None,
        days_back: Optional[int] = None
    ) -> List[Dict]:
        """
        プルリクエストとそのレビュー・コメントを取得
        
        Args:
            state: 取得するPRの状態 ("all", "open", "closed")
            max_count: 取得する最大件数
            days_back: 取得する期間(日数)
            
        Returns:
            PR情報のリスト
        """
        prs_data = []
        
        try:
            # PRを取得
            pulls = self.repo.get_pulls(state=state, sort="updated", direction="desc")
            
            # 期間フィルタの設定
            cutoff_date = None
            if days_back:
                cutoff_date = datetime.now() - timedelta(days=days_back)
            
            count = 0
            for pr in pulls:
                # 期間フィルタ
                if cutoff_date and pr.updated_at < cutoff_date:
                    continue
                
                # レビューを取得
                reviews = []
                for review in pr.get_reviews():
                    reviews.append({
                        "user": review.user.login,
                        "state": review.state,  # APPROVED, CHANGES_REQUESTED, COMMENTED
                        "submitted_at": review.submitted_at,
                        "body": review.body or ""
                    })
                
                # レビューコメントを取得
                review_comments = []
                for comment in pr.get_review_comments():
                    review_comments.append({
                        "user": comment.user.login,
                        "created_at": comment.created_at,
                        "updated_at": comment.updated_at,
                        "body": comment.body,
                        "path": comment.path,
                        "line": comment.line
                    })
                
                # 通常のコメントを取得
                issue_comments = []
                for comment in pr.get_issue_comments():
                    issue_comments.append({
                        "user": comment.user.login,
                        "created_at": comment.created_at,
                        "updated_at": comment.updated_at,
                        "body": comment.body
                    })
                
                # レビュアーを取得
                reviewers = []
                if pr.requested_reviewers:
                    reviewers = [reviewer.login for reviewer in pr.requested_reviewers]
                
                # PR情報を格納
                prs_data.append({
                    "number": pr.number,
                    "title": pr.title,
                    "state": pr.state,
                    "author": pr.user.login,
                    "created_at": pr.created_at,
                    "updated_at": pr.updated_at,
                    "closed_at": pr.closed_at,
                    "merged_at": pr.merged_at,
                    "merged": pr.merged,
                    "labels": [label.name for label in pr.labels],
                    "body": pr.body or "",
                    "reviewers": reviewers,
                    "reviews": reviews,
                    "review_comments": review_comments,
                    "issue_comments": issue_comments,
                    "url": pr.html_url
                })
                
                count += 1
                if max_count and count >= max_count:
                    break
                
                print(f"✓ PR #{pr.number} を取得しました")
            
            print(f"\n合計 {len(prs_data)} 件のPRを取得しました")
            
        except GithubException as e:
            print(f"エラー: GitHub APIからのデータ取得に失敗しました - {e}")
            raise
        
        return prs_data
    
    def get_rate_limit(self) -> Dict:
        """
        GitHub APIのレート制限情報を取得
        
        Returns:
            レート制限情報
        """
        try:
            rate_limit = self.github.get_rate_limit()
            # PyGitHubのバージョンによって属性アクセス方法が異なる
            if hasattr(rate_limit, 'core'):
                core = rate_limit.core
                return {
                    "core": {
                        "limit": core.limit,
                        "remaining": core.remaining,
                        "reset": core.reset
                    }
                }
            else:
                # 辞書形式でアクセス
                core = rate_limit['core']
                return {
                    "core": {
                        "limit": core['limit'],
                        "remaining": core['remaining'],
                        "reset": core['reset']
                    }
                }
        except Exception as e:
            # エラーが発生した場合はデフォルト値を返す
            print(f"警告: レート制限の取得に失敗しました - {e}")
            return {
                "core": {
                    "limit": 5000,
                    "remaining": "不明",
                    "reset": "不明"
                }
            }
