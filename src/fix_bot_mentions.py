"""既存のObsidian vaultファイルで[bot]を_bot_に修正するスクリプト"""

import os
import re
from pathlib import Path


def fix_bot_mentions_in_file(filepath: str, dry_run: bool = False) -> dict:
    """
    マークダウンファイル内の[[username]][bot]を[[username_bot_]]に修正
    
    Args:
        filepath: マークダウンファイルのパス
        dry_run: Trueの場合、実際の変更は行わず、変更内容のみ表示
        
    Returns:
        変更の統計情報
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        changes = {
            'links_fixed': 0,
            'mentions_fixed': 0,
            'frontmatter_fixed': 0
        }
        
        # パターン1: [[username]][bot] -> [[username_bot_]]
        pattern1 = r'\[\[([^\]]+)\]\]\[bot\]'
        matches1 = re.findall(pattern1, content)
        if matches1:
            content = re.sub(pattern1, r'[[\1_bot_]]', content)
            changes['links_fixed'] = len(matches1)
        
        # パターン2: @username[bot] -> [[username_bot_]]
        pattern2 = r'@([a-zA-Z0-9_-]+)\[bot\]'
        matches2 = re.findall(pattern2, content)
        if matches2:
            content = re.sub(pattern2, r'[[\1_bot_]]', content)
            changes['mentions_fixed'] = len(matches2)
        
        # パターン3: フロントマターやリスト内の username[bot] -> username_bot_
        # YAMLフロントマター内やリスト項目内の場合
        pattern3 = r'([a-zA-Z0-9_-]+)\[bot\]'
        # ただし、既に[[]]で囲まれているものは除外
        pattern3_exclude = r'(?<!\[\[)([a-zA-Z0-9_-]+)\[bot\](?!\]\])'
        matches3 = re.findall(pattern3_exclude, content)
        if matches3:
            content = re.sub(pattern3_exclude, r'\1_bot_', content)
            changes['frontmatter_fixed'] = len(matches3)
        
        # 内容が変更された場合のみファイルを更新
        if content != original_content:
            if not dry_run:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
            return changes
        
        return None
        
    except Exception as e:
        print(f"  ⚠️ エラー: {filepath} の処理に失敗 - {e}")
        return None


def fix_bot_in_vault(vault_path: str, dry_run: bool = False):
    """
    Obsidian vault内のすべてのマークダウンファイルで[bot]を修正
    
    Args:
        vault_path: Obsidian vaultのパス
        dry_run: Trueの場合、実際の変更は行わず、変更内容のみ表示
    """
    vault_path = Path(vault_path)
    
    if not vault_path.exists():
        print(f"❌ エラー: Vaultが見つかりません: {vault_path}")
        return
    
    print(f"対象Vault: {vault_path.absolute()}")
    print(f"モード: {'ドライラン (変更なし)' if dry_run else '実行'}")
    print()
    
    print("マークダウンファイルを処理中...")
    print("-" * 60)
    
    total_changes = {
        'links_fixed': 0,
        'mentions_fixed': 0,
        'frontmatter_fixed': 0
    }
    files_updated = 0
    
    for root, dirs, files in os.walk(vault_path):
        # .obsidianフォルダはスキップ
        if '.obsidian' in root:
            continue
        
        for filename in files:
            if filename.endswith('.md'):
                filepath = Path(root) / filename
                
                changes = fix_bot_mentions_in_file(str(filepath), dry_run)
                
                if changes:
                    files_updated += 1
                    total_changes['links_fixed'] += changes['links_fixed']
                    total_changes['mentions_fixed'] += changes['mentions_fixed']
                    total_changes['frontmatter_fixed'] += changes['frontmatter_fixed']
                    
                    relative_path = filepath.relative_to(vault_path)
                    change_details = []
                    if changes['links_fixed'] > 0:
                        change_details.append(f"リンク: {changes['links_fixed']}")
                    if changes['mentions_fixed'] > 0:
                        change_details.append(f"メンション: {changes['mentions_fixed']}")
                    if changes['frontmatter_fixed'] > 0:
                        change_details.append(f"その他: {changes['frontmatter_fixed']}")
                    
                    print(f"  ✓ {relative_path}: {', '.join(change_details)}")
    
    print()
    print("=" * 60)
    
    if files_updated > 0:
        if not dry_run:
            print(f"✅ 完了!")
            print(f"   - {files_updated} 個のファイルを更新")
            print(f"   - [[username]][bot] → [[username_bot_]]: {total_changes['links_fixed']} 箇所")
            print(f"   - @username[bot] → [[username_bot_]]: {total_changes['mentions_fixed']} 箇所")
            print(f"   - その他 username[bot] → username_bot_: {total_changes['frontmatter_fixed']} 箇所")
        else:
            print(f"ℹ️ ドライラン完了 (変更は行われていません)")
            print(f"   - {files_updated} 個のファイルが更新対象")
            print(f"   - [[username]][bot] → [[username_bot_]]: {total_changes['links_fixed']} 箇所")
            print(f"   - @username[bot] → [[username_bot_]]: {total_changes['mentions_fixed']} 箇所")
            print(f"   - その他 username[bot] → username_bot_: {total_changes['frontmatter_fixed']} 箇所")
            print()
            print(f"   実際に変更を適用するには、--execute オプションを付けて実行してください")
    else:
        print("✅ 修正が必要な [bot] は見つかりませんでした")
    
    print()


def main():
    """メイン処理"""
    import sys
    
    print("=" * 60)
    print("Obsidian Vault [bot] 修正ツール")
    print("[[username]][bot] を [[username_bot_]] に修正")
    print("=" * 60)
    print()
    
    # デフォルトのvaultパス
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    vault_path = os.path.join(parent_dir, "obsidian_vault")
    
    # srcフォルダ内のobsidian_vaultも確認
    if not os.path.exists(vault_path):
        vault_path = os.path.join(script_dir, "obsidian_vault")
    
    # コマンドライン引数の処理
    dry_run = True
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--execute":
            dry_run = False
        elif sys.argv[1] == "--help":
            print("使い方:")
            print(f"  python {os.path.basename(__file__)} [オプション] [vault_path]")
            print()
            print("オプション:")
            print("  --execute    実際に変更を適用 (デフォルトはドライラン)")
            print("  --help       このヘルプを表示")
            print()
            print("例:")
            print(f"  python {os.path.basename(__file__)}                    # ドライラン")
            print(f"  python {os.path.basename(__file__)} --execute          # 実行")
            print(f"  python {os.path.basename(__file__)} --execute /path/to/vault")
            print()
            print("修正例:")
            print("  [[github-actions]][bot] → [[github-actions_bot_]]")
            print("  @github-actions[bot] → [[github-actions_bot_]]")
            print("  github-actions[bot] → github-actions_bot_ (フロントマター内)")
            return
        else:
            vault_path = sys.argv[1]
    
    if len(sys.argv) > 2:
        vault_path = sys.argv[2]
    
    # [bot]を修正
    fix_bot_in_vault(vault_path, dry_run)


if __name__ == "__main__":
    main()
