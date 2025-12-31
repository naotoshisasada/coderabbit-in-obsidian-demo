"""Obsidianのグラフビュー設定を更新するスクリプト"""

import json
import os


def update_graph_settings(vault_path: str = "./obsidian_vault"):
    """
    Obsidianのグラフビュー設定を更新して、タグごとに色分けする
    
    - issues: 緑 (#00ff00)
    - pull_requests: 青 (#0000ff)
    - reviewers: 赤 (#ff0000)
    
    Args:
        vault_path: Obsidian vaultのパス
    """
    obsidian_dir = os.path.join(vault_path, ".obsidian")
    graph_json_path = os.path.join(obsidian_dir, "graph.json")
    
    # .obsidianディレクトリが存在しない場合は作成
    os.makedirs(obsidian_dir, exist_ok=True)
    
    # 既存の設定を読み込む(存在する場合)
    if os.path.exists(graph_json_path):
        try:
            with open(graph_json_path, "r", encoding="utf-8") as f:
                graph_settings = json.load(f)
            print(f"既存の設定を読み込みました: {graph_json_path}")
        except json.JSONDecodeError:
            print("既存の設定ファイルが壊れているため、新規作成します")
            graph_settings = {}
    else:
        print("新規設定ファイルを作成します")
        graph_settings = {}
    
    # グラフビューの色分け設定を追加
    # colorGroupsは配列で、各要素が1つの色グループを表す
    graph_settings["colorGroups"] = [
        {
            "query": "tag:#issue",
            "color": {
                "a": 1,
                "rgb": 65280  # 緑 (#00ff00)
            }
        },
        {
            "query": "tag:#pr OR tag:#code-review",
            "color": {
                "a": 1,
                "rgb": 255  # 青 (#0000ff)
            }
        },
        {
            "query": "tag:#reviewer-summary",
            "color": {
                "a": 1,
                "rgb": 16711680  # 赤 (#ff0000)
            }
        }
    ]
    
    # その他のデフォルト設定
    if "collapse-filter" not in graph_settings:
        graph_settings["collapse-filter"] = False
    
    if "search" not in graph_settings:
        graph_settings["search"] = ""
    
    if "showTags" not in graph_settings:
        graph_settings["showTags"] = True
    
    if "showAttachments" not in graph_settings:
        graph_settings["showAttachments"] = False
    
    if "hideUnresolved" not in graph_settings:
        graph_settings["hideUnresolved"] = False
    
    if "showOrphans" not in graph_settings:
        graph_settings["showOrphans"] = True
    
    if "collapse-color-groups" not in graph_settings:
        graph_settings["collapse-color-groups"] = False
    
    if "colorGroups" not in graph_settings:
        graph_settings["colorGroups"] = []
    
    if "collapse-display" not in graph_settings:
        graph_settings["collapse-display"] = False
    
    if "showArrow" not in graph_settings:
        graph_settings["showArrow"] = False
    
    if "textFadeMultiplier" not in graph_settings:
        graph_settings["textFadeMultiplier"] = 0
    
    if "nodeSizeMultiplier" not in graph_settings:
        graph_settings["nodeSizeMultiplier"] = 1
    
    if "lineSizeMultiplier" not in graph_settings:
        graph_settings["lineSizeMultiplier"] = 1
    
    if "collapse-forces" not in graph_settings:
        graph_settings["collapse-forces"] = False
    
    if "centerStrength" not in graph_settings:
        graph_settings["centerStrength"] = 0.518713248970312
    
    if "repelStrength" not in graph_settings:
        graph_settings["repelStrength"] = 10
    
    if "linkStrength" not in graph_settings:
        graph_settings["linkStrength"] = 1
    
    if "linkDistance" not in graph_settings:
        graph_settings["linkDistance"] = 250
    
    if "scale" not in graph_settings:
        graph_settings["scale"] = 1
    
    if "close" not in graph_settings:
        graph_settings["close"] = False
    
    # 設定をファイルに書き込む
    with open(graph_json_path, "w", encoding="utf-8") as f:
        json.dump(graph_settings, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ グラフビュー設定を更新しました: {graph_json_path}")
    print("\n色分け設定:")
    print("  🟢 Issue (tag:#issue) → 緑")
    print("  🔵 Pull Request (tag:#pr, tag:#code-review) → 青")
    print("  🔴 Reviewer Summary (tag:#reviewer-summary) → 赤")
    print("\nObsidianを再起動すると、グラフビューに色分けが反映されます。")


def main():
    """メイン処理"""
    print("=" * 60)
    print("Obsidian グラフビュー設定更新ツール")
    print("=" * 60)
    print()
    
    # デフォルトのvaultパスを使用
    import sys
    
    if len(sys.argv) > 1:
        vault_path = sys.argv[1]
    else:
        # スクリプトの場所から相対パスを計算
        script_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(script_dir)
        
        # プロジェクトルート自体をvaultとして使用
        vault_path = parent_dir
    
    print(f"対象Vault: {os.path.abspath(vault_path)}")
    
    # vaultが存在するか確認
    if not os.path.exists(vault_path):
        print(f"\n❌ エラー: Vaultが見つかりません: {vault_path}")
        print("\nカスタムパスを指定する場合:")
        print(f"  python {os.path.basename(__file__)} /path/to/vault")
        sys.exit(1)
    
    print()
    
    # グラフ設定を更新
    update_graph_settings(vault_path)


if __name__ == "__main__":
    main()
