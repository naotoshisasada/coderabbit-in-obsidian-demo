"""マークダウンファイルのクリーンアップモジュール"""

import os
import re
from typing import List, Set, Dict


class MarkdownCleaner:
    """不要なマークダウンファイルを削除するクラス"""
    
    # システム/ボットと思われる名称のパターン
    BOT_PATTERNS = [
        r'.*bot.*',
        r'.*\[bot\].*',
        r'.*_bot_.*',
        r'github-actions',
        r'dependabot',
        r'renovate',
        r'codecov',
        r'claude',
        r'copilot',
        r'.*-ci$',
        r'.*-bot$',
    ]
    
    def __init__(self, vault_path: str):
        """
        Args:
            vault_path: Obsidian vaultのパス
        """
        self.vault_path = vault_path
        self.reviewers_folder = os.path.join(vault_path, 'reviewers')
        self.issues_folder = os.path.join(vault_path, 'issues')
        self.prs_folder = os.path.join(vault_path, 'pull_requests')
        self.project_root = os.path.dirname(vault_path)
    
    def is_bot_or_system(self, filename: str) -> bool:
        """
        ファイル名がbot/システムと思われるかチェック
        
        Args:
            filename: ファイル名(拡張子なし)
            
        Returns:
            bot/システムの場合True
        """
        # coderabbitは除外(特別扱い)
        if filename.lower() == 'coderabbit':
            return False
        
        filename_lower = filename.lower()
        for pattern in self.BOT_PATTERNS:
            if re.match(pattern, filename_lower, re.IGNORECASE):
                return True
        return False
    
    def get_linked_files(self, md_path: str, target_folder: str) -> Set[str]:
        """
        マークダウンファイルから特定フォルダへのリンクを抽出
        
        Args:
            md_path: マークダウンファイルのパス
            target_folder: リンク先フォルダ名('issues' or 'pull_requests')
            
        Returns:
            リンクされているファイル名のセット
        """
        linked_files = set()
        
        try:
            with open(md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # [[issue_123]] or [[pr_456]] のようなリンクを検索
            if target_folder == 'issues':
                pattern = r'\[\[issue_(\d+)(?:\|[^\]]+)?\]\]'
            else:  # pull_requests
                pattern = r'\[\[pr_(\d+)(?:\|[^\]]+)?\]\]'
            
            matches = re.findall(pattern, content)
            for match in matches:
                if target_folder == 'issues':
                    linked_files.add(f"issue_{match}.md")
                else:
                    linked_files.add(f"pr_{match}.md")
        
        except Exception as e:
            print(f"  ⚠️  {os.path.basename(md_path)} の読み込みエラー: {e}")
        
        return linked_files
    
    def count_backlinks(self, target_file: str, target_folder: str) -> int:
        """
        特定のファイルへのバックリンク数をカウント
        
        Args:
            target_file: 対象ファイル名
            target_folder: 対象フォルダ('issues' or 'pull_requests')
            
        Returns:
            バックリンク数
        """
        count = 0
        
        # reviewersフォルダ内のすべてのmdファイルをチェック
        if os.path.exists(self.reviewers_folder):
            for filename in os.listdir(self.reviewers_folder):
                if filename.endswith('.md'):
                    md_path = os.path.join(self.reviewers_folder, filename)
                    linked_files = self.get_linked_files(md_path, target_folder)
                    if target_file in linked_files:
                        count += 1
        
        # coderabbit.mdもチェック
        coderabbit_path = os.path.join(self.project_root, 'coderabbit.md')
        if os.path.exists(coderabbit_path):
            linked_files = self.get_linked_files(coderabbit_path, target_folder)
            if target_file in linked_files:
                count += 1
        
        return count
    
    def clean_bot_files(self) -> List[str]:
        """
        bot/システムファイルを削除
        
        Returns:
            削除されたファイルのリスト
        """
        deleted_files = []
        
        if not os.path.exists(self.reviewers_folder):
            return deleted_files
        
        for filename in os.listdir(self.reviewers_folder):
            if filename.endswith('.md'):
                name_without_ext = filename[:-3]
                if self.is_bot_or_system(name_without_ext):
                    filepath = os.path.join(self.reviewers_folder, filename)
                    try:
                        os.remove(filepath)
                        deleted_files.append(filename)
                        print(f"  🗑️  削除: {filename} (bot/システム)")
                    except Exception as e:
                        print(f"  ⚠️  削除失敗: {filename} - {e}")
        
        return deleted_files
    
    def clean_low_linked_files(self, folder: str, min_links: int = 2) -> List[str]:
        """
        リンクが少ないファイルを削除
        
        Args:
            folder: 対象フォルダ('issues' or 'pull_requests')
            min_links: 最小リンク数(これ未満は削除)
            
        Returns:
            削除されたファイルのリスト
        """
        deleted_files = []
        folder_path = os.path.join(self.vault_path, folder)
        
        if not os.path.exists(folder_path):
            return deleted_files
        
        for filename in os.listdir(folder_path):
            if filename.endswith('.md'):
                backlink_count = self.count_backlinks(filename, folder)
                
                if backlink_count < min_links:
                    filepath = os.path.join(folder_path, filename)
                    try:
                        os.remove(filepath)
                        deleted_files.append(filename)
                        print(f"  🗑️  削除: {filename} (バックリンク数: {backlink_count})")
                    except Exception as e:
                        print(f"  ⚠️  削除失敗: {filename} - {e}")
        
        return deleted_files
    
    def add_bidirectional_links(self) -> Dict[str, int]:
        """
        一方向リンクを双方向にする
        各mdファイルの末尾に、そのファイルにリンクしている他のファイルへのリンクを追加
        
        Returns:
            更新されたファイル数の辞書
        """
        updated_counts = {
            'reviewers': 0,
            'issues': 0,
            'pull_requests': 0
        }
        
        # 1. Reviewersファイルにバックリンクを追加
        print("\n  Reviewersファイルにバックリンクを追加中...")
        updated_counts['reviewers'] += self._add_backlinks_to_reviewers()
        
        # 2. Issuesファイルにバックリンクを追加
        print("  Issuesファイルにバックリンクを追加中...")
        updated_counts['issues'] += self._add_backlinks_to_folder('issues')
        
        # 3. PRsファイルにバックリンクを追加
        print("  PRsファイルにバックリンクを追加中...")
        updated_counts['pull_requests'] += self._add_backlinks_to_folder('pull_requests')
        
        return updated_counts
    
    def _add_backlinks_to_reviewers(self) -> int:
        """
        Reviewersファイルにバックリンクを追加
        
        Returns:
            更新されたファイル数
        """
        updated_count = 0
        
        # reviewersフォルダ内のファイルを処理
        if os.path.exists(self.reviewers_folder):
            for filename in os.listdir(self.reviewers_folder):
                if filename.endswith('.md'):
                    filepath = os.path.join(self.reviewers_folder, filename)
                    if self._add_backlinks_to_file(filepath, 'reviewer'):
                        updated_count += 1
        
        # coderabbit.mdも処理
        coderabbit_path = os.path.join(self.project_root, 'coderabbit.md')
        if os.path.exists(coderabbit_path):
            if self._add_backlinks_to_file(coderabbit_path, 'reviewer'):
                updated_count += 1
        
        return updated_count
    
    def _add_backlinks_to_folder(self, folder: str) -> int:
        """
        特定フォルダ内のファイルにバックリンクを追加
        
        Args:
            folder: 'issues' or 'pull_requests'
            
        Returns:
            更新されたファイル数
        """
        updated_count = 0
        folder_path = os.path.join(self.vault_path, folder)
        
        if not os.path.exists(folder_path):
            return updated_count
        
        for filename in os.listdir(folder_path):
            if filename.endswith('.md'):
                filepath = os.path.join(folder_path, filename)
                if self._add_backlinks_to_file(filepath, folder):
                    updated_count += 1
        
        return updated_count
    
    def _add_backlinks_to_file(self, filepath: str, file_type: str) -> bool:
        """
        ファイルにバックリンクセクションを追加
        
        Args:
            filepath: ファイルパス
            file_type: 'reviewer', 'issues', or 'pull_requests'
            
        Returns:
            更新された場合True
        """
        try:
            # ファイルを読み込み
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 既にバックリンクセクションがある場合はスキップ
            if '## バックリンク' in content or '## Backlinks' in content:
                return False
            
            # バックリンクを収集
            backlinks = self._collect_backlinks(filepath, file_type)
            
            if not backlinks:
                return False
            
            # バックリンクセクションを追加
            backlink_section = "\n\n---\n\n## バックリンク\n\n"
            backlink_section += "\n".join([f"- {link}" for link in sorted(backlinks)])
            backlink_section += "\n"
            
            # ファイルに書き込み
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content + backlink_section)
            
            return True
            
        except Exception as e:
            print(f"  ⚠️  {os.path.basename(filepath)} の更新エラー: {e}")
            return False
    
    def _collect_backlinks(self, filepath: str, file_type: str) -> Set[str]:
        """
        ファイルへのバックリンクを収集
        
        Args:
            filepath: 対象ファイルのパス
            file_type: 'reviewer', 'issues', or 'pull_requests'
            
        Returns:
            バックリンクのセット
        """
        backlinks = set()
        filename = os.path.basename(filepath)
        name_without_ext = filename[:-3]
        
        if file_type == 'reviewer':
            # Reviewerファイルの場合、IssuesとPRsからのリンクを探す
            # Issuesから
            if os.path.exists(self.issues_folder):
                for issue_file in os.listdir(self.issues_folder):
                    if issue_file.endswith('.md'):
                        issue_path = os.path.join(self.issues_folder, issue_file)
                        if self._file_contains_link(issue_path, name_without_ext):
                            backlinks.add(f"[[{issue_file[:-3]}]]")
            
            # PRsから
            if os.path.exists(self.prs_folder):
                for pr_file in os.listdir(self.prs_folder):
                    if pr_file.endswith('.md'):
                        pr_path = os.path.join(self.prs_folder, pr_file)
                        if self._file_contains_link(pr_path, name_without_ext):
                            backlinks.add(f"[[{pr_file[:-3]}]]")
        
        else:  # issues or pull_requests
            # IssueまたはPRファイルの場合、Reviewersからのリンクを探す
            # reviewersフォルダから
            if os.path.exists(self.reviewers_folder):
                for reviewer_file in os.listdir(self.reviewers_folder):
                    if reviewer_file.endswith('.md'):
                        reviewer_path = os.path.join(self.reviewers_folder, reviewer_file)
                        if self._file_contains_link(reviewer_path, name_without_ext):
                            backlinks.add(f"[[{reviewer_file[:-3]}]]")
            
            # coderabbit.mdから
            coderabbit_path = os.path.join(self.project_root, 'coderabbit.md')
            if os.path.exists(coderabbit_path):
                if self._file_contains_link(coderabbit_path, name_without_ext):
                    backlinks.add("[[coderabbit]]")
        
        return backlinks
    
    def _file_contains_link(self, filepath: str, target_name: str) -> bool:
        """
        ファイルが特定のリンクを含むかチェック
        
        Args:
            filepath: チェックするファイルのパス
            target_name: リンク先の名前(拡張子なし)
            
        Returns:
            リンクを含む場合True
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # [[target_name]] または [[target_name|...]] の形式を探す
            pattern = rf'\[\[/?{re.escape(target_name)}(?:\|[^\]]+)?\]\]'
            return bool(re.search(pattern, content))
            
        except Exception:
            return False
    
    def clean_all(self) -> Dict[str, List[str]]:
        """
        すべてのクリーンアップ処理を実行
        
        Returns:
            削除されたファイルの辞書
        """
        results = {
            'bot_files': [],
            'issues': [],
            'pull_requests': []
        }
        
        print("\n1. bot/システムファイルを削除中...")
        results['bot_files'] = self.clean_bot_files()
        
        print("\n2. リンクが少ないIssueファイルを削除中...")
        results['issues'] = self.clean_low_linked_files('issues', min_links=2)
        
        print("\n3. リンクが少ないPRファイルを削除中...")
        results['pull_requests'] = self.clean_low_linked_files('pull_requests', min_links=2)
        
        print("\n4. Orphanリンクを削除中...")
        orphan_counts = self.remove_orphan_links()
        results['orphan_links'] = orphan_counts
        
        return results
    
    def remove_orphan_links(self) -> Dict[str, int]:
        """
        存在しないファイルへのリンク(Orphan/Ghost Nodes)を削除
        
        Returns:
            更新されたファイル数の辞書
        """
        updated_counts = {
            'reviewers': 0,
            'issues': 0,
            'pull_requests': 0
        }
        
        # 存在するファイルのセットを作成
        existing_files = self._get_existing_files()
        
        # Reviewersファイルを処理
        print("  Reviewersファイルを処理中...")
        if os.path.exists(self.reviewers_folder):
            for filename in os.listdir(self.reviewers_folder):
                if filename.endswith('.md'):
                    filepath = os.path.join(self.reviewers_folder, filename)
                    if self._remove_orphan_links_from_file(filepath, existing_files):
                        updated_counts['reviewers'] += 1
        
        # coderabbit.mdを処理
        coderabbit_path = os.path.join(self.project_root, 'coderabbit.md')
        if os.path.exists(coderabbit_path):
            if self._remove_orphan_links_from_file(coderabbit_path, existing_files):
                updated_counts['reviewers'] += 1
        
        # Issuesファイルを処理
        print("  Issuesファイルを処理中...")
        if os.path.exists(self.issues_folder):
            for filename in os.listdir(self.issues_folder):
                if filename.endswith('.md'):
                    filepath = os.path.join(self.issues_folder, filename)
                    if self._remove_orphan_links_from_file(filepath, existing_files):
                        updated_counts['issues'] += 1
        
        # PRsファイルを処理
        print("  PRsファイルを処理中...")
        if os.path.exists(self.prs_folder):
            for filename in os.listdir(self.prs_folder):
                if filename.endswith('.md'):
                    filepath = os.path.join(self.prs_folder, filename)
                    if self._remove_orphan_links_from_file(filepath, existing_files):
                        updated_counts['pull_requests'] += 1
        
        return updated_counts
    
    def _get_existing_files(self) -> Set[str]:
        """
        存在するすべてのマークダウンファイル名を取得
        
        Returns:
            ファイル名(拡張子なし)のセット
        """
        existing = set()
        
        # Reviewers
        if os.path.exists(self.reviewers_folder):
            for filename in os.listdir(self.reviewers_folder):
                if filename.endswith('.md'):
                    existing.add(filename[:-3])
        
        # coderabbit.md
        if os.path.exists(os.path.join(self.project_root, 'coderabbit.md')):
            existing.add('coderabbit')
        
        # Issues
        if os.path.exists(self.issues_folder):
            for filename in os.listdir(self.issues_folder):
                if filename.endswith('.md'):
                    existing.add(filename[:-3])
        
        # PRs
        if os.path.exists(self.prs_folder):
            for filename in os.listdir(self.prs_folder):
                if filename.endswith('.md'):
                    existing.add(filename[:-3])
        
        return existing
    
    def _remove_orphan_links_from_file(self, filepath: str, existing_files: Set[str]) -> bool:
        """
        ファイルからOrphanリンクを削除
        
        Args:
            filepath: ファイルパス
            existing_files: 存在するファイル名のセット
            
        Returns:
            更新された場合True
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            
            # [[...]] 形式のリンクを検索して削除
            # [[/coderabbit]] や [[issue_123|タイトル]] などに対応
            def replace_link(match):
                full_link = match.group(0)
                link_target = match.group(1)
                
                # /coderabbit のような絶対パスの場合
                if link_target.startswith('/'):
                    link_target = link_target[1:]
                
                # |でエイリアスが指定されている場合は、|の前の部分を取得
                if '|' in link_target:
                    link_target = link_target.split('|')[0]
                
                # リンク先が存在するかチェック
                if link_target in existing_files:
                    return full_link  # リンクを保持
                else:
                    # リンクを削除（テキストのみ残す場合はエイリアスを返す）
                    if '|' in match.group(1):
                        return match.group(1).split('|')[1]
                    return ''  # リンクを完全に削除
            
            # リンクを置換
            content = re.sub(r'\[\[([^\]]+)\]\]', replace_link, content)
            
            # 内容が変更された場合のみ書き込み
            if content != original_content:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                return True
            
            return False
            
        except Exception as e:
            print(f"  ⚠️  {os.path.basename(filepath)} の処理エラー: {e}")
            return False
