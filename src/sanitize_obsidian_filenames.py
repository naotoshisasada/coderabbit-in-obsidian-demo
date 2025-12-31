"""Obsidian vaultのファイル名とリンク内の角括弧を置換するスクリプト"""

import os
import re
from pathlib import Path


def sanitize_filename(filename: str) -> str:
    """
    ファイル名から角括弧を削除してアンダースコアに置換
    
    Args:
        filename: 元のファイル名
        
    Returns:
        サニタイズされたファイル名
    """
    return filename.replace('[', '_').replace(']', '_')


def update_links_in_file(filepath: str, old_to_new_mapping: dict) -> int:
    """
    マークダウンファイル内のリンクを更新
    
    Args:
        filepath: マークダウンファイルのパス
        old_to_new_mapping: 旧ファイル名 -> 新ファイル名のマッピング
        
    Returns:
        更新したリンクの数
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        updated_count = 0
        
        # [[old_name]] 形式のリンクを更新
        for old_name, new_name in old_to_new_mapping.items():
            # 拡張子なしのファイル名を取得
            old_base = os.path.splitext(old_name)[0]
            new_base = os.path.splitext(new_name)[0]
            
            # [[old_base|...]] または [[old_base]] のパターンを置換
            pattern1 = re.compile(r'\[\[' + re.escape(old_base) + r'\|([^\]]+)\]\]')
            pattern2 = re.compile(r'\[\[' + re.escape(old_base) + r'\]\]')
            
            # パターン1: [[old_base|display_text]]
            matches1 = pattern1.findall(content)
            if matches1:
                content = pattern1.sub(r'[[' + new_base + r'|\1]]', content)
                updated_count += len(matches1)
            
            # パターン2: [[old_base]]
            matches2 = pattern2.findall(content)
            if matches2:
                content = pattern2.sub(r'[[' + new_base + r']]', content)
                updated_count += len(matches2)
        
        # 内容が変更された場合のみファイルを更新
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return updated_count
        
        return 0
        
    except Exception as e:
        print(f"  ⚠️ エラー: {filepath} の更新に失敗 - {e}")
        return 0


def rename_files_in_vault(vault_path: str, dry_run: bool = False):
    """
    Obsidian vault内のファイル名をサニタイズし、リンクを更新
    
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
    
    # ステップ1: リネームが必要なファイルを収集
    print("ステップ 1/3: リネームが必要なファイルを検索中...")
    print("-" * 60)
    
    files_to_rename = []
    old_to_new_mapping = {}
    
    for root, dirs, files in os.walk(vault_path):
        # .obsidianフォルダはスキップ
        if '.obsidian' in root:
            continue
        
        for filename in files:
            if '[' in filename or ']' in filename:
                old_path = Path(root) / filename
                new_filename = sanitize_filename(filename)
                new_path = Path(root) / new_filename
                
                files_to_rename.append((old_path, new_path))
                old_to_new_mapping[filename] = new_filename
                
                print(f"  📝 {filename}")
                print(f"     → {new_filename}")
    
    if not files_to_rename:
        print("  ✅ リネームが必要なファイルはありません")
        return
    
    print(f"\n合計 {len(files_to_rename)} 個のファイルをリネームします")
    print()
    
    # ステップ2: マークダウンファイル内のリンクを更新
    print("ステップ 2/3: マークダウンファイル内のリンクを更新中...")
    print("-" * 60)
    
    total_links_updated = 0
    md_files_updated = 0
    
    for root, dirs, files in os.walk(vault_path):
        # .obsidianフォルダはスキップ
        if '.obsidian' in root:
            continue
        
        for filename in files:
            if filename.endswith('.md'):
                filepath = Path(root) / filename
                
                if not dry_run:
                    updated_count = update_links_in_file(str(filepath), old_to_new_mapping)
                    if updated_count > 0:
                        total_links_updated += updated_count
                        md_files_updated += 1
                        print(f"  ✓ {filepath.name}: {updated_count} 個のリンクを更新")
                else:
                    print(f"  📄 {filepath.name}")
    
    if not dry_run:
        print(f"\n合計 {md_files_updated} 個のファイルで {total_links_updated} 個のリンクを更新しました")
    print()
    
    # ステップ3: ファイルをリネーム
    print("ステップ 3/3: ファイルをリネーム中...")
    print("-" * 60)
    
    renamed_count = 0
    
    for old_path, new_path in files_to_rename:
        try:
            if not dry_run:
                old_path.rename(new_path)
                print(f"  ✓ {old_path.name} → {new_path.name}")
                renamed_count += 1
            else:
                print(f"  📝 {old_path.name} → {new_path.name}")
        except Exception as e:
            print(f"  ❌ エラー: {old_path.name} のリネームに失敗 - {e}")
    
    print()
    print("=" * 60)
    if not dry_run:
        print(f"✅ 完了!")
        print(f"   - {renamed_count} 個のファイルをリネーム")
        print(f"   - {md_files_updated} 個のファイルで {total_links_updated} 個のリンクを更新")
    else:
        print(f"ℹ️ ドライラン完了 (変更は行われていません)")
        print(f"   実際に変更を適用するには、--execute オプションを付けて実行してください")
    print()


def main():
    """メイン処理"""
    import sys
    
    print("=" * 60)
    print("Obsidian Vault ファイル名サニタイザー")
    print("角括弧 [ ] をアンダースコア _ に置換")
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
            return
        else:
            vault_path = sys.argv[1]
    
    if len(sys.argv) > 2:
        vault_path = sys.argv[2]
    
    # ファイルをリネーム
    rename_files_in_vault(vault_path, dry_run)


if __name__ == "__main__":
    main()
