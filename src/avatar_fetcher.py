"""レビュアーのアバター画像を取得するモジュール"""

import os
import requests
from typing import Dict, List, Set
from github import Github


class AvatarFetcher:
    """レビュアーのアバター画像を取得するクラス"""
    
    def __init__(self, token: str, output_dir: str = "avatars"):
        """
        Args:
            token: GitHub Personal Access Token
            output_dir: アバター画像の保存先ディレクトリ
        """
        self.github = Github(token)
        self.output_dir = output_dir
        
        # 出力ディレクトリを作成
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _extract_reviewers_from_data(self, reviewer_data: Dict) -> Set[str]:
        """
        レビュアーデータからユーザー名のセットを抽出
        
        Args:
            reviewer_data: レビュアーの分析データ
            
        Returns:
            レビュアー名のセット
        """
        return set(reviewer_data.keys())
    
    def fetch_avatar(self, username: str) -> str:
        """
        特定のユーザーのアバター画像を取得
        
        Args:
            username: GitHubユーザー名
            
        Returns:
            保存されたファイルのパス
        """
        try:
            # GitHubユーザー情報を取得
            user = self.github.get_user(username)
            avatar_url = user.avatar_url
            
            # アバター画像をダウンロード
            response = requests.get(avatar_url, timeout=10)
            response.raise_for_status()
            
            # ファイルに保存
            file_path = os.path.join(self.output_dir, f"{username}.png")
            with open(file_path, "wb") as f:
                f.write(response.content)
            
            return file_path
            
        except Exception as e:
            print(f"  ⚠️  @{username} のアバター取得に失敗: {e}")
            return None
    
    def fetch_all_avatars(self, reviewer_data: Dict) -> Dict[str, str]:
        """
        すべてのレビュアーのアバター画像を取得
        
        Args:
            reviewer_data: レビュアーの分析データ
            
        Returns:
            {username: file_path} の辞書
        """
        reviewers = self._extract_reviewers_from_data(reviewer_data)
        avatar_paths = {}
        
        print(f"レビュアー数: {len(reviewers)}")
        print()
        
        for username in reviewers:
            print(f"  @{username} のアバターを取得中...")
            file_path = self.fetch_avatar(username)
            if file_path:
                avatar_paths[username] = file_path
                print(f"    ✓ 保存完了: {file_path}")
        
        return avatar_paths
    
    def get_avatar_path(self, username: str) -> str:
        """
        保存されているアバター画像のパスを取得
        
        Args:
            username: GitHubユーザー名
            
        Returns:
            アバター画像のパス(存在しない場合はNone)
        """
        file_path = os.path.join(self.output_dir, f"{username}.png")
        return file_path if os.path.exists(file_path) else None
