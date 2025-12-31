"""Obsidian vault内のマークダウンファイルで@usernameを[[username]]リンクに変換するスクリプト"""

import os
import re
from pathlib import Path


def convert_mentions_to_links(filepath: str, dry_run: bool = False) -> int:
    """
    マークダウンファイル内の@usernameを[[username]]に変換
    
    Args:
        filepath: マークダウンファイルのパス
        dry_run: Trueの場合、実際の変更は行わず、変更内容のみ表示
        
    Returns:
        変換したメンション数
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # @usernameのパターンにマッチ
        # ユーザー名は英数字、ハイフン、アンダースコアを含む
        # 既に[[]]で囲まれている場合は除外
        pattern = r'(?<!\[)@([a-zA-Z0-9_-]+)(?!\])'
        
        # マッチしたすべての@usernameを見つける
        matches = re.findall(pattern, content)
        
        if matches:
            # @usernameを[[username]]に置換
            content = re.sub(pattern, r'[[\1]]', content)
            
            if not dry_run:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
            
            return len(matches)
        
        return 0
        
    except Exception as e:
        print(f"  ⚠️ エラー: {filepath} の処理に失敗 - {e}")
        return 0


def convert_mentions_in_vault(vault_path: str, dry_run: bool = False):
    """
    Obsidian vault内のすべてのマークダウンファイルで@usernameを[[username]]に変換
    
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
    
    total_mentions_converted = 0
    files_updated = 0
    
    for root, dirs, files in os.walk(vault_path):
        # .obsidianフォルダはスキップ
        if '.obsidian' in root:
            continue
        
        for filename in files:
            if filename.endswith('.md'):
                filepath = Path(root) / filename
                
                converted_count = convert_mentions_to_links(str(filepath), dry_run)
                
                if converted_count > 0:
                    total_mentions_converted += converted_count
                    files_updated += 1
                    
                    relative_path = filepath.relative_to(vault_path)
                    print(f"  ✓ {relative_path}: {converted_count} 個のメンションを変換")
    
    print()
    print("=" * 60)
    
    if files_updated > 0:
        if not dry_run:
            print(f"✅ 完了!")
            print(f"   - {files_updated} 個のファイルを更新")
            print(f"   - {total_mentions_converted} 個の @username を [[username]] に変換")
        else:
            print(f"ℹ️ ドライラン完了 (変更は行われていません)")
            print(f"   - {files_updated} 個のファイルが更新対象")
            print(f"   - {total_mentions_converted} 個の @username が変換対象")
            print()
            print(f"   実際に変更を適用するには、--execute オプションを付けて実行してください")
    else:
        print("✅ 変換が必要な @username は見つかりませんでした")
    
    print()


def main():
    """メイン処理"""
    import sys
    
    print("=" * 60)
    print("Obsidian Vault メンション → リンク変換ツール")
    print("@username を [[username]] に変換")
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
            print("変換例:")
            print("  @Copilot → [[Copilot]]")
            print("  @user-name → [[user-name]]")
            print("  @user_123 → [[user_123]]")
            return
        else:
            vault_path = sys.argv[1]
    
    if len(sys.argv) > 2:
        vault_path = sys.argv[2]
    
    # メンションをリンクに変換
    convert_mentions_in_vault(vault_path, dry_run)


if __name__ == "__main__":
    main()
