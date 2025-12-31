"""フィードバックを分析するモジュール"""

from typing import List, Dict, Optional
from collections import defaultdict
from datetime import datetime
import re


class FeedbackAnalyzer:
    """フィードバックデータを分析するクラス"""
    
    def __init__(self, issues: List[Dict], pull_requests: List[Dict]):
        """
        Args:
            issues: Issue情報のリスト
            pull_requests: PR情報のリスト
        """
        self.issues = issues
        self.pull_requests = pull_requests
    
    def _extract_body_category(self, body: str) -> Optional[str]:
        """
        bodyから<summary>タグの内容を抽出してbody_categoryを取得
        
        Args:
            body: コメント本文
            
        Returns:
            抽出されたカテゴリ、見つからない場合はNone
        """
        if not body:
            return None
        
        # <summary>タグの内容を抽出
        pattern = r'<summary>([^<]+)</summary>'
        match = re.search(pattern, body)
        
        if match:
            # 絵文字とスペースを除去
            category = match.group(1).strip()
            # 絵文字を除去 (Unicode絵文字の範囲)
            category = re.sub(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', '', category).strip()
            return category if category else None
        
        return None
    
    def _normalize_username(self, username: str) -> str:
        """
        ユーザー名を正規化
        
        Args:
            username: 元のユーザー名
            
        Returns:
            正規化されたユーザー名
        """
        # [bot]を削除
        normalized = username.replace('[bot]', '').strip()
        
        # @を削除
        normalized = normalized.lstrip('@')
        
        # coderabbitaiをcoderabbitに統一（大文字小文字を無視）
        if normalized.lower() == 'coderabbitai':
            normalized = 'coderabbit'
        
        return normalized
    
    def _normalize_body(self, body: str) -> str:
        """
        コメント本文内のボットメンションを正規化
        
        Args:
            body: 元のコメント本文
            
        Returns:
            正規化されたコメント本文
        """
        if not body:
            return body
        
        # @coderabbitai を @coderabbit に統一(大文字小文字を区別)
        normalized = body.replace('@coderabbitai', '@coderabbit')
        
        return normalized
    
    def analyze_by_reviewer(self) -> Dict[str, Dict]:
        """
        レビュアーごとにフィードバックを集計
        
        Returns:
            レビュアー名をキーとした集計データ
        """
        reviewer_data = defaultdict(lambda: {
            "total_feedbacks": 0,
            "issue_comments": [],
            "pr_reviews": [],
            "pr_review_comments": [],
            "pr_issue_comments": [],
            "stats": {
                "issue_comment_count": 0,
                "pr_review_count": 0,
                "pr_review_comment_count": 0,
                "pr_issue_comment_count": 0,
                "approved_count": 0,
                "changes_requested_count": 0,
                "commented_count": 0
            }
        })
        
        # Issueのコメントを集計
        for issue in self.issues:
            for comment in issue["comments"]:
                user = self._normalize_username(comment["user"])
                reviewer_data[user]["issue_comments"].append({
                    "issue_number": issue["number"],
                    "issue_title": issue["title"],
                    "created_at": comment["created_at"],
                    "body": self._normalize_body(comment["body"]),
                    "body_category": self._extract_body_category(comment["body"])
                })
                reviewer_data[user]["stats"]["issue_comment_count"] += 1
                reviewer_data[user]["total_feedbacks"] += 1
        
        # PRのレビュー・コメントを集計
        for pr in self.pull_requests:
            # レビューを集計
            for review in pr["reviews"]:
                user = self._normalize_username(review["user"])
                reviewer_data[user]["pr_reviews"].append({
                    "pr_number": pr["number"],
                    "pr_title": pr["title"],
                    "state": review["state"],
                    "submitted_at": review["submitted_at"],
                    "body": self._normalize_body(review["body"]),
                    "body_category": self._extract_body_category(review["body"])
                })
                reviewer_data[user]["stats"]["pr_review_count"] += 1
                reviewer_data[user]["total_feedbacks"] += 1
                
                # レビュー状態をカウント
                if review["state"] == "APPROVED":
                    reviewer_data[user]["stats"]["approved_count"] += 1
                elif review["state"] == "CHANGES_REQUESTED":
                    reviewer_data[user]["stats"]["changes_requested_count"] += 1
                elif review["state"] == "COMMENTED":
                    reviewer_data[user]["stats"]["commented_count"] += 1
            
            # レビューコメントを集計
            for comment in pr["review_comments"]:
                user = self._normalize_username(comment["user"])
                reviewer_data[user]["pr_review_comments"].append({
                    "pr_number": pr["number"],
                    "pr_title": pr["title"],
                    "created_at": comment["created_at"],
                    "body": self._normalize_body(comment["body"]),
                    "body_category": self._extract_body_category(comment["body"]),
                    "path": comment["path"],
                    "line": comment.get("line")
                })
                reviewer_data[user]["stats"]["pr_review_comment_count"] += 1
                reviewer_data[user]["total_feedbacks"] += 1
            
            # Issueコメント(PR上の通常コメント)を集計
            for comment in pr["issue_comments"]:
                user = self._normalize_username(comment["user"])
                reviewer_data[user]["pr_issue_comments"].append({
                    "pr_number": pr["number"],
                    "pr_title": pr["title"],
                    "created_at": comment["created_at"],
                    "body": self._normalize_body(comment["body"]),
                    "body_category": self._extract_body_category(comment["body"])
                })
                reviewer_data[user]["stats"]["pr_issue_comment_count"] += 1
                reviewer_data[user]["total_feedbacks"] += 1
        
        return dict(reviewer_data)
    
    def get_top_reviewers(self, limit: int = 10) -> List[tuple]:
        """
        フィードバック数が多いレビュアーのランキングを取得
        
        Args:
            limit: 取得する上位件数
            
        Returns:
            (レビュアー名, フィードバック数)のタプルのリスト
        """
        reviewer_data = self.analyze_by_reviewer()
        sorted_reviewers = sorted(
            reviewer_data.items(),
            key=lambda x: x[1]["total_feedbacks"],
            reverse=True
        )
        return [(name, data["total_feedbacks"]) for name, data in sorted_reviewers[:limit]]
    
    def categorize_feedback(self, reviewer_data: Dict) -> Dict[str, List]:
        """
        フィードバックを種類別に分類
        
        Args:
            reviewer_data: レビュアーのデータ
            
        Returns:
            種類別に分類されたフィードバック
        """
        categorized = {
            "approvals": [],
            "change_requests": [],
            "comments": [],
            "code_reviews": []
        }
        
        # レビューを分類
        for review in reviewer_data["pr_reviews"]:
            if review["state"] == "APPROVED":
                categorized["approvals"].append(review)
            elif review["state"] == "CHANGES_REQUESTED":
                categorized["change_requests"].append(review)
            elif review["state"] == "COMMENTED":
                categorized["comments"].append(review)
        
        # コードレビューコメント
        categorized["code_reviews"] = reviewer_data["pr_review_comments"]
        
        return categorized
    
    def get_recent_activity(self, reviewer: str, days: int = 30) -> Dict:
        """
        特定のレビュアーの最近のアクティビティを取得
        
        Args:
            reviewer: レビュアー名
            days: 取得する期間(日数)
            
        Returns:
            最近のアクティビティ
        """
        reviewer_data = self.analyze_by_reviewer()
        if reviewer not in reviewer_data:
            return {}
        
        cutoff_date = datetime.now() - timedelta(days=days)
        data = reviewer_data[reviewer]
        
        recent_activity = {
            "issue_comments": [],
            "pr_reviews": [],
            "pr_review_comments": [],
            "pr_issue_comments": []
        }
        
        # 期間内のアクティビティをフィルタ
        for comment in data["issue_comments"]:
            if comment["created_at"] >= cutoff_date:
                recent_activity["issue_comments"].append(comment)
        
        for review in data["pr_reviews"]:
            if review["submitted_at"] >= cutoff_date:
                recent_activity["pr_reviews"].append(review)
        
        for comment in data["pr_review_comments"]:
            if comment["created_at"] >= cutoff_date:
                recent_activity["pr_review_comments"].append(comment)
        
        for comment in data["pr_issue_comments"]:
            if comment["created_at"] >= cutoff_date:
                recent_activity["pr_issue_comments"].append(comment)
        
        return recent_activity
