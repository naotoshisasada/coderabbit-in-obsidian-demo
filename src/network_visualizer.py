import os
import csv
import re
import json
from collections import defaultdict
from pyvis.network import Network
from typing import Dict, List, Tuple


class NetworkVisualizer:
    def __init__(self, output_dir: str = "visualizations"):
        """
        ネットワーク可視化クラスの初期化
        
        Args:
            output_dir: 出力ディレクトリのパス
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def extract_review_category_from_md(self, md_path: str) -> Dict[str, int]:
        """
        MDファイルからreview_categoryとcountを抽出
        
        Args:
            md_path: MDファイルのパス
            
        Returns:
            {
                'Review failed': 1 or 0,
                'Review skipped': 1 or 0,
                'Actionable comments posted': x (合計値)
            }
        """
        result = {
            'Review failed': 0,
            'Review skipped': 0,
            'Actionable comments posted': 0
        }
        
        try:
            with open(md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # ## Review failed を検索
            if re.search(r'##\s+Review\s+failed', content):
                result['Review failed'] = 1
            
            # ## Review skipped を検索
            if re.search(r'##\s+Review\s+skipped', content):
                result['Review skipped'] = 1
            
            # **Actionable comments posted: x** を検索
            actionable_pattern = r'\*\*Actionable\s+comments\s+posted:\s+(\d+)\*\*'
            matches = re.findall(actionable_pattern, content)
            if matches:
                # 全てのxの値を合計
                result['Actionable comments posted'] = sum(int(m) for m in matches)
        
        except Exception as e:
            print(f"Warning: Failed to read {md_path}: {e}")
        
        return result
    
    def extract_coderabbit_summary(self, md_path: str) -> str:
        """
        MDファイルからCodeRabbitのサマリを抽出
        
        Args:
            md_path: MDファイルのパス
            
        Returns:
            CodeRabbitのサマリテキスト (最大500文字)
        """
        try:
            with open(md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # ## Summary by CodeRabbit セクションを抽出
            match = re.search(
                r'## Summary by CodeRabbit\s*\n(.*?)(?=\n##|\Z)',
                content,
                re.DOTALL
            )
            if match:
                summary = match.group(1).strip()
                # 最大500文字に制限
                if len(summary) > 500:
                    summary = summary[:497] + "..."
                return summary
            return "サマリなし"
        
        except Exception as e:
            print(f"Warning: Failed to read {md_path}: {e}")
            return "サマリ取得失敗"
    
    def extract_review_details_from_md(self, md_path: str) -> Dict[str, any]:
        """
        MDファイルからreview_categoryとreview_detailsを抽出
        
        Args:
            md_path: MDファイルのパス
            
        Returns:
            {
                'Review failed': {
                    'count': 1 or 0,
                    'details': ['Review failed']  # カテゴリ名と同じ
                },
                'Review skipped': {
                    'count': 1 or 0,
                    'details': ['Review skipped']
                },
                'Actionable comments posted': {
                    'count': x,
                    'details': ['具体的なコメント1', '具体的なコメント2', ...]
                }
            }
        """
        result = {
            'Review failed': {'count': 0, 'details': []},
            'Review skipped': {'count': 0, 'details': []},
            'Actionable comments posted': {'count': 0, 'details': []}
        }
        
        try:
            with open(md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # ## Review failed を検索
            if re.search(r'##\s+Review\s+failed', content):
                result['Review failed']['count'] = 1
                result['Review failed']['details'] = ['Review failed']
            
            # ## Review skipped を検索
            if re.search(r'##\s+Review\s+skipped', content):
                result['Review skipped']['count'] = 1
                result['Review skipped']['details'] = ['Review skipped']
            
            # **Actionable comments posted: x** とその後の具体的なコメントを検索
            # パターン: **Actionable comments posted: x** の後に続く **...** を抽出
            actionable_sections = re.finditer(
                r'\*\*Actionable\s+comments\s+posted:\s+(\d+)\*\*',
                content
            )
            
            details_set = set()  # 重複を避けるためにsetを使用
            total_count = 0
            
            for match in actionable_sections:
                count = int(match.group(1))
                total_count += count
                
                # このセクションの後に続く内容を取得
                start_pos = match.end()
                # 次の大きなセクション(##)までの内容を取得
                next_section = re.search(r'\n##\s+', content[start_pos:])
                if next_section:
                    section_content = content[start_pos:start_pos + next_section.start()]
                else:
                    section_content = content[start_pos:start_pos + 5000]  # 適当な長さ
                
                # **...** パターンでコメントタイトルを抽出
                # ただし、不要なパターンは除外
                # [^*\r\n] で改行を含まないようにする
                comment_titles = re.findall(
                    r'\*\*([^*\r\n]+?)\*\*',
                    section_content
                )
                
                # 除外すべきパターン
                exclude_patterns = [
                    'Actionable comments posted',
                    'Review details',
                    'Configuration used',
                    'Review profile',
                    'Commits',
                    'Files selected',
                    'Additional comments',
                    'Tools',
                    'Scripts executed',
                    'Verification successful',
                    'LGTM',
                    'Committable suggestion',
                    'Outside diff range',
                    'Codebase verification',
                    'nitpick comments',
                    'Summary',
                    'Walkthrough'
                ]
                
                for title in comment_titles:
                    # 不要なパターンを除外
                    title = title.strip()
                    
                    # 空文字列チェック
                    if not title:
                        continue
                    
                    # 除外パターンチェック
                    if any(pattern.lower() in title.lower() for pattern in exclude_patterns):
                        continue
                    
                    # 長さチェック(短すぎる、長すぎる)
                    if len(title) < 5 or len(title) > 200:
                        continue
                    
                    # 数字のみ、記号のみを除外
                    if title.isdigit() or not any(c.isalnum() for c in title):
                        continue
                    
                    details_set.add(title)
            
            result['Actionable comments posted']['count'] = total_count
            result['Actionable comments posted']['details'] = list(details_set)
        
        except Exception as e:
            print(f"Warning: Failed to read {md_path}: {e}")
        
        return result
    
    def create_reviewer_network(
        self,
        reviewer_data: Dict[str, Dict],
        repo_name: str = "Repository"
    ) -> str:
        """
        レビュアーのネットワークグラフを作成
        
        Args:
            reviewer_data: レビュアーごとのフィードバックデータ
            repo_name: リポジトリ名
            
        Returns:
            生成されたHTMLファイルのパス
        """
        # PyVisネットワークを作成
        net = Network(
            height="900px",
            width="100%",
            bgcolor="#222222",
            font_color="white",
            directed=True
        )
        
        # 物理演算の設定
        net.set_options("""
        {
          "physics": {
            "enabled": true,
            "forceAtlas2Based": {
              "gravitationalConstant": -50,
              "centralGravity": 0.01,
              "springLength": 200,
              "springConstant": 0.08
            },
            "maxVelocity": 50,
            "solver": "forceAtlas2Based",
            "timestep": 0.35,
            "stabilization": {
              "enabled": true,
              "iterations": 1000,
              "updateInterval": 25
            }
          }
        }
        """)
        
        # ノードとエッジを追加
        for reviewer, data in reviewer_data.items():
            # レビュアーノードを追加
            total_comments = sum(data.get('body_category_counts', {}).values())
            node_size = min(10 + total_comments / 10, 50)
            
            net.add_node(
                reviewer,
                label=reviewer,
                title=f"{reviewer}\n総コメント数: {total_comments}",
                size=node_size,
                color="#4ecdc4"
            )
            
            # カテゴリごとのエッジを追加
            for category, count in data.get('body_category_counts', {}).items():
                if count > 0:
                    net.add_edge(
                        reviewer,
                        category,
                        value=count,
                        title=f"{count}件"
                    )
        
        # HTMLファイルとして保存
        html_path = os.path.join(self.output_dir, f"{repo_name}_network.html")
        net.save_graph(html_path)
        
        return html_path
    
    def create_reviewer_issue_pr_network(
        self,
        reviewer_data: Dict[str, Dict],
        issues: List[Dict],
        pull_requests: List[Dict],
        repo_name: str = "Repository"
    ) -> Tuple[str, str]:
        """
        Reviewer-Issue/PR関係のネットワークグラフを作成
        
        Args:
            reviewer_data: レビュアーごとのフィードバックデータ
            issues: Issueのリスト
            pull_requests: Pull Requestのリスト
            repo_name: リポジトリ名
            
        Returns:
            (HTMLファイルのパス, CSVファイルのパス)
        """
        # Bot/システムアカウントのリスト
        bot_accounts = {
            'github-actions', 
            'vercel', 
            'cloudflare-workers-and-pages',
            'devin-ai-integration',
            'copilot-pull-request-reviewer',
            'Copilot',
            'claude-ai'  # Claude AIボット
        }
        
        # Reviewer → Issue/PR の関係を収集
        reviewer_relations = defaultdict(lambda: {'issues': set(), 'prs': set()})
        
        for reviewer, data in reviewer_data.items():
            # Botアカウントをスキップ
            if reviewer in bot_accounts:
                continue
                
            # Issue comments
            for comment in data.get('issue_comments', []):
                issue_number = comment.get('issue_number')
                if issue_number:
                    reviewer_relations[reviewer]['issues'].add(issue_number)
            
            # PR reviews
            for review in data.get('pr_reviews', []):
                pr_number = review.get('pr_number')
                if pr_number:
                    reviewer_relations[reviewer]['prs'].add(pr_number)
            
            # PR review comments
            for comment in data.get('pr_review_comments', []):
                pr_number = comment.get('pr_number')
                if pr_number:
                    reviewer_relations[reviewer]['prs'].add(pr_number)
            
            # PR issue comments
            for comment in data.get('pr_issue_comments', []):
                pr_number = comment.get('pr_number')
                if pr_number:
                    reviewer_relations[reviewer]['prs'].add(pr_number)
        
        # Issue/PRのマップを作成
        issue_map = {issue['number']: issue for issue in issues}
        pr_map = {pr['number']: pr for pr in pull_requests}
        
        # PyVisネットワークを作成(オプション機能は無効化)
        net = Network(
            height="900px",
            width="100%",
            bgcolor="#1a1a1a",
            font_color="#ffffff",
            directed=True,
            select_menu=False,  # TomSelectを使用しない
            filter_menu=False   # フィルターメニューを使用しない
        )
        
        # 物理演算の設定
        net.set_options("""
        {
          "physics": {
            "enabled": true,
            "barnesHut": {
              "gravitationalConstant": -5000,
              "centralGravity": 0.3,
              "springLength": 200,
              "springConstant": 0.04,
              "damping": 0.09,
              "avoidOverlap": 0.5
            },
            "maxVelocity": 30,
            "minVelocity": 0.75,
            "solver": "barnesHut",
            "timestep": 0.5,
            "stabilization": {
              "enabled": true,
              "iterations": 500,
              "updateInterval": 25
            }
          },
          "nodes": {
            "font": {
              "size": 16,
              "color": "#ffffff",
              "face": "arial"
            },
            "borderWidth": 2,
            "borderWidthSelected": 4
          },
          "edges": {
            "smooth": {
              "enabled": true,
              "type": "curvedCW",
              "roundness": 0.2
            },
            "font": {
              "size": 12,
              "color": "#ffffff",
              "align": "top"
            },
            "arrows": {
              "to": {
                "enabled": true,
                "scaleFactor": 0.5
              }
            }
          },
          "interaction": {
            "hover": true,
            "tooltipDelay": 100,
            "zoomView": true,
            "dragView": true,
            "navigationButtons": true
          }
        }
        """)
        
        # Reviewerノードを追加
        for reviewer, relations in reviewer_relations.items():
            total_count = len(relations['issues']) + len(relations['prs'])
            node_size = min(30 + total_count * 3, 80)
            
            reviewer_title = f"""
            <b>{reviewer}</b><br>
            総関与数: {total_count}<br>
            Issue: {len(relations['issues'])}件<br>
            PR: {len(relations['prs'])}件
            """
            
            # CodeRabbitの場合は画像アイコンを使用
            if reviewer.lower() == 'coderabbit':
                net.add_node(
                    f"reviewer_{reviewer}",
                    label=reviewer,
                    title=reviewer_title,
                    size=node_size,
                    shape="image",
                    image="https://avatars.githubusercontent.com/ml/1?s=140"
                )
            else:
                net.add_node(
                    f"reviewer_{reviewer}",
                    label=reviewer,
                    title=reviewer_title,
                    size=node_size,
                    color="#4ecdc4",
                    shape="dot"
                )
        
        # Issueノードを追加
        for issue in issues:
            issue_number = issue['number']
            # このIssueに関与しているレビュアーがいるかチェック
            has_reviewer = any(issue_number in relations['issues'] 
                             for relations in reviewer_relations.values())
            if not has_reviewer:
                continue
            
            issue_title = f"""
            <b>Issue #{issue_number}</b><br>
            {issue.get('title', 'No title')}<br>
            作成者: {issue.get('author', 'Unknown')}<br>
            状態: {issue.get('state', 'unknown')}<br>
            作成日: {issue.get('created_at', 'unknown')}
            """
            
            net.add_node(
                f"issue_{issue_number}",
                label=f"#{issue_number}",
                title=issue_title,
                size=25,
                color="#ff9800",
                shape="box"
            )
        
        # PRノードを追加
        for pr in pull_requests:
            pr_number = pr['number']
            # このPRに関与しているレビュアーがいるかチェック
            has_reviewer = any(pr_number in relations['prs'] 
                             for relations in reviewer_relations.values())
            if not has_reviewer:
                continue
            
            pr_title = f"""
            <b>PR #{pr_number}</b><br>
            {pr.get('title', 'No title')}<br>
            作成者: {pr.get('author', 'Unknown')}<br>
            状態: {pr.get('state', 'unknown')}<br>
            マージ: {'はい' if pr.get('merged') else 'いいえ'}<br>
            作成日: {pr.get('created_at', 'unknown')}
            """
            
            net.add_node(
                f"pr_{pr_number}",
                label=f"#{pr_number}",
                title=pr_title,
                size=25,
                color="#2196f3",
                shape="box"
            )
        
        # CSV出力用のデータを準備
        csv_data = []
        
        # エッジを追加 (Reviewer → Issue)
        for reviewer, relations in reviewer_relations.items():
            for issue_number in relations['issues']:
                if issue_number not in issue_map:
                    continue
                
                issue = issue_map[issue_number]
                
                # MDファイルからCodeRabbitサマリを取得
                md_path = os.path.join('obsidian_vault', 'issues', f"issue_{issue_number}.md")
                summary = self.extract_coderabbit_summary(md_path)
                
                edge_title = f"""
                <b>{issue.get('title', 'No title')}</b><br>
                <hr>
                {summary}
                """
                
                net.add_edge(
                    f"reviewer_{reviewer}",
                    f"issue_{issue_number}",
                    title=edge_title,
                    color="#ff9800",
                    width=2
                )
                
                csv_data.append({
                    'reviewer': reviewer,
                    'type': 'issue',
                    'number': issue_number,
                    'title': issue.get('title', 'No title'),
                    'author': issue.get('author', 'Unknown'),
                    'state': issue.get('state', 'unknown')
                })
        
        # エッジを追加 (Reviewer → PR)
        for reviewer, relations in reviewer_relations.items():
            for pr_number in relations['prs']:
                if pr_number not in pr_map:
                    continue
                
                pr = pr_map[pr_number]
                
                # MDファイルからCodeRabbitサマリを取得
                md_path = os.path.join('obsidian_vault', 'pull_requests', f"pr_{pr_number}.md")
                summary = self.extract_coderabbit_summary(md_path)
                
                edge_title = f"""
                <b>{pr.get('title', 'No title')}</b><br>
                <hr>
                {summary}
                """
                
                net.add_edge(
                    f"reviewer_{reviewer}",
                    f"pr_{pr_number}",
                    title=edge_title,
                    color="#2196f3",
                    width=2
                )
                
                csv_data.append({
                    'reviewer': reviewer,
                    'type': 'pr',
                    'number': pr_number,
                    'title': pr.get('title', 'No title'),
                    'author': pr.get('author', 'Unknown'),
                    'state': pr.get('state', 'unknown'),
                    'merged': pr.get('merged', False)
                })
        
        # HTMLファイルとして保存
        html_path = os.path.join(self.output_dir, f"{repo_name}_reviewer_network.html")
        html_content = net.generate_html()
        
        # ローカルファイル依存とオプション機能を削除
        import re
        
        # 1. lib/bindings/utils.jsへの参照を削除
        html_content = html_content.replace('<script src="lib/bindings/utils.js"></script>', '')
        
        # 2. TomSelectのscriptタグとlinkタグを削除
        html_content = html_content.replace('<script src="lib/tom-select/tom-select.complete.min.js"></script>', '')
        html_content = html_content.replace('<link href="lib/tom-select/tom-select.css" rel="stylesheet">', '')
        
        # 3. select-menuセクション全体を削除(ドロップダウンメニュー)
        html_content = re.sub(
            r'<div id="select-menu"[^>]*>.*?</div>\s*</div>\s*</div>',
            '<!-- TomSelect dropdown menu removed -->',
            html_content,
            flags=re.DOTALL
        )
        
        # 4. TomSelectの初期化コードを削除
        # let xxxControl = new TomSelect(...); の形式
        # 複数行にまたがる可能性があるため、より柔軟なパターンを使用
        html_content = re.sub(
            r'let\s+\w+Control\s*=\s*new\s+TomSelect\s*\([^;]*?\}\s*\)\s*;',
            '// TomSelect initialization removed',
            html_content,
            flags=re.DOTALL
        )
        
        # 5. selectNode関数を削除
        html_content = re.sub(
            r'function\s+selectNode\s*\([^)]*\)\s*\{[^}]*\}',
            '// selectNode function removed',
            html_content,
            flags=re.DOTALL
        )
        
        # 6. neighbourhoodHighlight関連のコードを削除
        html_content = html_content.replace('network.on("selectNode", neighbourhoodHighlight);', '// neighbourhoodHighlight removed')
        html_content = html_content.replace("network.on('selectNode', neighbourhoodHighlight);", '// neighbourhoodHighlight removed')
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # CSVファイルとして保存
        csv_path = os.path.join(self.output_dir, f"{repo_name}_reviewer_network.csv")
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['reviewer', 'type', 'number', 'title', 'author', 'state', 'merged']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(csv_data)
        
        return html_path, csv_path
    
    def create_coderabbit_centric_html(
        self,
        reviewer_data: Dict[str, Dict],
        issues: List[Dict],
        pull_requests: List[Dict],
        repo_name: str = "Repository"
    ) -> Tuple[str, str]:
        """
        CodeRabbit中心のネットワークグラフを作成
        
        Args:
            reviewer_data: レビュアーごとのフィードバックデータ
            issues: Issueのリスト
            pull_requests: Pull Requestのリスト
            repo_name: リポジトリ名
            
        Returns:
            (HTMLファイルのパス, CSVファイルのパス)
        """
        # CodeRabbitのデータを取得
        if 'coderabbit' not in reviewer_data:
            print("CodeRabbitのデータが見つかりません")
            return None, None
        
        coderabbit_data = reviewer_data['coderabbit']
        
        # Issue/PRのマップを作成 (number -> author)
        issue_author_map = {issue['number']: issue.get('author', 'Unknown') for issue in issues}
        pr_author_map = {pr['number']: pr.get('author', 'Unknown') for pr in pull_requests}
        
        # PR番号ごとにMDファイルからreview_detailsを抽出
        # 構造: {pr_number: {'Review failed': {'count': 0/1, 'details': [...]}, ...}}
        pr_review_details = {}
        md_dir = os.path.join('obsidian_vault', 'pull_requests')
        
        for pr in pull_requests:
            pr_number = pr['number']
            md_path = os.path.join(md_dir, f"pr_{pr_number}.md")
            if os.path.exists(md_path):
                pr_review_details[pr_number] = self.extract_review_details_from_md(md_path)
            else:
                # MDファイルが存在しない場合はデフォルト値
                pr_review_details[pr_number] = {
                    'Review failed': {'count': 0, 'details': []},
                    'Review skipped': {'count': 0, 'details': []},
                    'Actionable comments posted': {'count': 0, 'details': []}
                }
        
        # 4層構造のデータを構築
        # 構造: {review_category: {data_source: {review_detail: {target: {'count': x, 'pr_numbers': [...]}}}}}
        four_layer_data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {'count': 0, 'pr_numbers': []}))))
        
        # PR reviews
        for review in coderabbit_data.get('pr_reviews', []):
            pr_number = review.get('pr_number')
            author = pr_author_map.get(pr_number, 'Unknown')
            
            # このPRのreview_detailsを取得
            review_details = pr_review_details.get(pr_number, {})
            for review_category, data in review_details.items():
                if data['count'] > 0:
                    details = data['details'] if data['details'] else [review_category]
                    for detail in details:
                        four_layer_data[review_category]['pr_reviews'][detail][author]['count'] += 1
                        if pr_number not in four_layer_data[review_category]['pr_reviews'][detail][author]['pr_numbers']:
                            four_layer_data[review_category]['pr_reviews'][detail][author]['pr_numbers'].append(pr_number)
        
        # PR review comments
        for comment in coderabbit_data.get('pr_review_comments', []):
            pr_number = comment.get('pr_number')
            author = pr_author_map.get(pr_number, 'Unknown')
            
            review_details = pr_review_details.get(pr_number, {})
            for review_category, data in review_details.items():
                if data['count'] > 0:
                    details = data['details'] if data['details'] else [review_category]
                    for detail in details:
                        four_layer_data[review_category]['pr_review_comments'][detail][author]['count'] += 1
                        if pr_number not in four_layer_data[review_category]['pr_review_comments'][detail][author]['pr_numbers']:
                            four_layer_data[review_category]['pr_review_comments'][detail][author]['pr_numbers'].append(pr_number)
        
        # PR issue comments
        for comment in coderabbit_data.get('pr_issue_comments', []):
            pr_number = comment.get('pr_number')
            author = pr_author_map.get(pr_number, 'Unknown')
            
            review_details = pr_review_details.get(pr_number, {})
            for review_category, data in review_details.items():
                if data['count'] > 0:
                    details = data['details'] if data['details'] else [review_category]
                    for detail in details:
                        four_layer_data[review_category]['pr_issue_comments'][detail][author]['count'] += 1
                        if pr_number not in four_layer_data[review_category]['pr_issue_comments'][detail][author]['pr_numbers']:
                            four_layer_data[review_category]['pr_issue_comments'][detail][author]['pr_numbers'].append(pr_number)
        
        # CSV1: source, review_category, data_source, count, ref
        csv1_data = []
        csv1_aggregated = defaultdict(lambda: {'count': 0, 'pr_numbers': []})
        
        for review_category, data_sources in four_layer_data.items():
            for data_source, details in data_sources.items():
                for detail, targets in details.items():
                    for target, info in targets.items():
                        key = ('coderabbit', review_category, data_source)
                        csv1_aggregated[key]['count'] += info['count']
                        csv1_aggregated[key]['pr_numbers'].extend(info['pr_numbers'])
        
        for (source, review_category, data_source), info in csv1_aggregated.items():
            pr_numbers = sorted(set(info['pr_numbers']))
            ref = json.dumps([f"pr_{num}" for num in pr_numbers])
            csv1_data.append({
                'source': source,
                'review_category': review_category,
                'data_source': data_source,
                'count': info['count'],
                'ref': ref
            })
        
        # CSV2: review_category, review_detail, data_source, count, ref
        csv2_data = []
        csv2_aggregated = defaultdict(lambda: {'count': 0, 'pr_numbers': []})
        
        for review_category, data_sources in four_layer_data.items():
            for data_source, details in data_sources.items():
                for detail, targets in details.items():
                    key = (review_category, detail, data_source)
                    for target, info in targets.items():
                        csv2_aggregated[key]['count'] += info['count']
                        csv2_aggregated[key]['pr_numbers'].extend(info['pr_numbers'])
        
        for (review_category, review_detail, data_source), info in csv2_aggregated.items():
            pr_numbers = sorted(set(info['pr_numbers']))
            ref = json.dumps([f"pr_{num}" for num in pr_numbers])
            csv2_data.append({
                'review_category': review_category,
                'review_detail': review_detail,
                'data_source': data_source,
                'count': info['count'],
                'ref': ref
            })
        
        # CSV3: review_detail, target, data_source, count, ref
        csv3_data = []
        
        for review_category, data_sources in four_layer_data.items():
            for data_source, details in data_sources.items():
                for detail, targets in details.items():
                    for target, info in targets.items():
                        pr_numbers = sorted(set(info['pr_numbers']))
                        ref = json.dumps([f"pr_{num}" for num in pr_numbers])
                        csv3_data.append({
                            'review_detail': detail,
                            'target': target,
                            'data_source': data_source,
                            'count': info['count'],
                            'ref': ref
                        })
        
        # CSV1を保存: source, review_category, data_source, count, ref
        csv1_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_analysis_1.csv")
        with open(csv1_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['source', 'review_category', 'data_source', 'count', 'ref']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv1_data)
        
        # CSV2を保存: review_category, review_detail, data_source, count, ref
        csv2_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_analysis_2.csv")
        with open(csv2_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['review_category', 'review_detail', 'data_source', 'count', 'ref']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv2_data)
        
        # CSV3を保存: review_detail, target, data_source, count, ref
        csv3_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_analysis_3.csv")
        with open(csv3_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['review_detail', 'target', 'data_source', 'count', 'ref']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv3_data)
        
        
        # 戻り値: CSV1, CSV2, CSV3のパスを返す
        return csv1_path, csv2_path, csv3_path
    
    def create_coderabbit_centric_html(
        self,
        csv1_path: str,
        csv2_path: str,
        csv3_path: str,
        repo_name: str = "Repository"
    ) -> str:
        """
        4層ネットワークグラフのHTMLを生成(後で実装)
        """
        # TODO: 4層ネットワーク図の実装
        return None
    
    
    
    def create_three_layer_network(
        self,
        reviewer_data: Dict[str, Dict],
        repo_name: str = "Repository"
    ) -> str:
        """
        旧2層レビュアーネットワークグラフを作成(後方互換性のため残す)
        """
        md_dir = os.path.join('obsidian_vault', 'pull_requests')
        
        for pr in pull_requests:
            pr_number = pr['number']
            md_path = os.path.join(md_dir, f"pr_{pr_number}.md")
            if os.path.exists(md_path):
                pr_review_categories[pr_number] = self.extract_review_category_from_md(md_path)
            else:
                # MDファイルが存在しない場合はデフォルト値
                pr_review_categories[pr_number] = {
                    'Review failed': 0,
                    'Review skipped': 0,
                    'Actionable comments posted': 0
                }
        
        # review_categoryごとにauthorとコメント数を集計
        # 構造: {author: {review_category: {data_source: count}}}
        author_category_source_counts = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        
        # Issue comments (これはbody_categoryを使用)
        for comment in coderabbit_data.get('issue_comments', []):
            category = comment.get('body_category') or 'その他'
            issue_number = comment.get('issue_number')
            author = issue_author_map.get(issue_number, 'Unknown')
            author_category_source_counts[author][category]['issue_comments'] += 1
        
        # PR reviews - MDファイルのreview_categoryを使用
        for review in coderabbit_data.get('pr_reviews', []):
            pr_number = review.get('pr_number')
            author = pr_author_map.get(pr_number, 'Unknown')
            
            # このPRのreview_categoryを取得
            review_cats = pr_review_categories.get(pr_number, {})
            for review_category, count in review_cats.items():
                if count > 0:  # countが0より大きい場合のみ追加
                    author_category_source_counts[author][review_category]['pr_reviews'] += count
        
        # PR review comments - MDファイルのreview_categoryを使用
        for comment in coderabbit_data.get('pr_review_comments', []):
            pr_number = comment.get('pr_number')
            author = pr_author_map.get(pr_number, 'Unknown')
            
            # このPRのreview_categoryを取得
            review_cats = pr_review_categories.get(pr_number, {})
            for review_category, count in review_cats.items():
                if count > 0:
                    author_category_source_counts[author][review_category]['pr_review_comments'] += count
        
        # PR issue comments - MDファイルのreview_categoryを使用
        for comment in coderabbit_data.get('pr_issue_comments', []):
            pr_number = comment.get('pr_number')
            author = pr_author_map.get(pr_number, 'Unknown')
            
            # このPRのreview_categoryを取得
            review_cats = pr_review_categories.get(pr_number, {})
            for review_category, count in review_cats.items():
                if count > 0:
                    author_category_source_counts[author][review_category]['pr_issue_comments'] += count
        
        # CSV出力用のデータを準備
        import re
        
        # まず生データを収集
        raw_csv_data = []
        for author, categories in author_category_source_counts.items():
            for category, sources in categories.items():
                for data_source, count in sources.items():
                    # body_categoryから括弧内の数値を抽出
                    match = re.search(r'\((\d+)\)', category)
                    if match:
                        # 括弧内の数値を取得
                        multiplier = int(match.group(1))
                        # 括弧部分を削除したカテゴリ名
                        clean_category = re.sub(r'\s*\(\d+\)', '', category).strip()
                        # countに掛け算
                        adjusted_count = count * multiplier
                    else:
                        clean_category = category
                        adjusted_count = count
                    
                    raw_csv_data.append({
                        'source': 'coderabbit',
                        'target': author,
                        'review_category': clean_category,
                        'data_source': data_source,
                        'count': adjusted_count
                    })
        
        # 同一レコードを集約
        aggregated_data = defaultdict(int)
        for record in raw_csv_data:
            key = (record['source'], record['target'], record['review_category'], record['data_source'])
            aggregated_data[key] += record['count']
        
        # 最終的なCSVデータ
        csv_data = []
        for (source, target, review_category, data_source), count in aggregated_data.items():
            csv_data.append({
                'source': source,
                'target': target,
                'review_category': review_category,
                'data_source': data_source,
                'count': count
            })
        
        # 元のCSVファイルに保存
        csv_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_analysis.csv")
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['source', 'target', 'review_category', 'data_source', 'count']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_data)
        
        # 分割CSV 1: source, review_category, data_source, count
        # (source, review_category, data_source)でグループ化
        csv1_aggregated = defaultdict(int)
        for (source, target, review_category, data_source), count in aggregated_data.items():
            key = (source, review_category, data_source)
            csv1_aggregated[key] += count
        
        csv1_data = []
        for (source, review_category, data_source), count in csv1_aggregated.items():
            csv1_data.append({
                'source': source,
                'review_category': review_category,
                'data_source': data_source,
                'count': count
            })
        
        csv1_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_analysis_1.csv")
        with open(csv1_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['source', 'review_category', 'data_source', 'count']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv1_data)
        
        # 分割CSV 2: review_category, target, data_source, count
        # (review_category, target, data_source)でグループ化
        csv2_aggregated = defaultdict(int)
        for (source, target, review_category, data_source), count in aggregated_data.items():
            key = (review_category, target, data_source)
            csv2_aggregated[key] += count
        
        csv2_data = []
        for (review_category, target, data_source), count in csv2_aggregated.items():
            csv2_data.append({
                'review_category': review_category,
                'target': target,
                'data_source': data_source,
                'count': count
            })
        
        csv2_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_analysis_2.csv")
        with open(csv2_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['review_category', 'target', 'data_source', 'count']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv2_data)
        
        # 可視化用に処理済みデータを再構築
        # 構造: {author: {category: {data_source: count}}}
        clean_author_category_source_counts = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        for (source, target, review_category, data_source), count in aggregated_data.items():
            clean_author_category_source_counts[target][review_category][data_source] = count
        
        # PyVisネットワークを作成
        net = Network(
            height="900px",
            width="100%",
            bgcolor="#1a1a1a",
            font_color="#ffffff",
            directed=True,
            select_menu=True,  # 選択メニューを追加
            filter_menu=True   # フィルターメニューを追加
        )
        
        # 視認性を高めるための物理演算設定
        net.set_options("""
        {
          "physics": {
            "enabled": true,
            "barnesHut": {
              "gravitationalConstant": -8000,
              "centralGravity": 0.1,
              "springLength": 300,
              "springConstant": 0.02,
              "damping": 0.5,
              "avoidOverlap": 0.5
            },
            "maxVelocity": 30,
            "minVelocity": 0.75,
            "solver": "barnesHut",
            "timestep": 0.5,
            "stabilization": {
              "enabled": true,
              "iterations": 300,
              "updateInterval": 25
            }
          },
          "nodes": {
            "font": {
              "size": 18,
              "color": "#ffffff",
              "face": "arial"
            },
            "borderWidth": 2,
            "borderWidthSelected": 4
          },
          "edges": {
            "smooth": {
              "enabled": true,
              "type": "curvedCW",
              "roundness": 0.2
            },
            "font": {
              "size": 14,
              "color": "#ffffff",
              "align": "top",
              "strokeWidth": 3,
              "strokeColor": "#1a1a1a",
              "enabled": true
            },
            "arrows": {
              "to": {
                "enabled": true,
                "scaleFactor": 0.5
              }
            },
            "selectionWidth": 3
          },
          "interaction": {
            "hover": true,
            "tooltipDelay": 100,
            "zoomView": true,
            "dragView": true,
            "navigationButtons": true,
            "keyboard": {
              "enabled": true
            }
          },
          "configure": {
            "enabled": true,
            "filter": "physics,interaction",
            "showButton": true
          }
        }
        """)
        
        # CodeRabbitノードを追加(赤色)
        total_comments = sum(
            sum(sum(sources.values()) for sources in categories.values()) 
            for categories in clean_author_category_source_counts.values()
        )
        
        coderabbit_title = f"""
        <b>@coderabbit</b><br>
        総コメント数: {total_comments}
        """
        
        net.add_node(
            "coderabbit",
            label="@coderabbit",
            title=coderabbit_title,
            size=80,
            shape="image",
            image="https://pbs.twimg.com/profile_images/1867641822979452928/FruuM7Mr_400x400.jpg",
            x=0,
            y=0,
            fixed=False
        )
        
        # Authorノードを追加(青色) - 円形に配置
        import math
        num_authors = len(clean_author_category_source_counts)
        radius = 400  # 配置半径を大きくして間隔を広げる
        
        for idx, (author, categories) in enumerate(clean_author_category_source_counts.items()):
            # 各authorの総コメント数を計算
            total_count = sum(sum(sources.values()) for sources in categories.values())
            node_size = min(30 + total_count * 2, 70)
            
            # 円形配置の角度を計算
            angle = (2 * math.pi * idx) / num_authors
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            
            # カテゴリ別の内訳を作成
            category_breakdown_list = []
            for cat, sources in sorted(categories.items(), key=lambda x: sum(x[1].values()), reverse=True):
                cat_total = sum(sources.values())
                category_breakdown_list.append(f"{cat}: {cat_total}件")
            category_breakdown = "<br>".join(category_breakdown_list)
            
            author_title = f"""
            <b>{author}</b><br>
            総コメント数: {total_count}<br>
            <hr>
            {category_breakdown}
            """
            
            net.add_node(
                author,
                label=author,
                title=author_title,
                size=node_size,
                color="#4ecdc4",
                shape="dot",
                x=x,
                y=y,
                fixed=False
            )
            
            # エッジを追加(body_category × data_sourceごと)
            edge_idx = 0
            for category, sources in categories.items():
                for data_source, count in sources.items():
                    edge_width = min(1 + count * 0.3, 12)
                    
                    # データソースごとに色を変える
                    data_source_colors = {
                        'issue_comments': '#feca57',      # 黄色系
                        'pr_reviews': '#48dbfb',          # 青系
                        'pr_review_comments': '#ff6b6b',  # 赤系
                        'pr_issue_comments': '#1dd1a1'    # 緑系
                    }
                    edge_color = data_source_colors.get(data_source, '#888888')
                    
                    # エッジのラベルを簡潔に
                    edge_label = f"{category[:10]}" if len(category) > 10 else category
                    edge_title = f"{category} ({data_source}): {count}件"
                    
                    # エッジのroundnessを調整して重なりを軽減
                    roundness = 0.1 + (edge_idx * 0.15)
                    edge_idx += 1
                    
                    net.add_edge(
                        "coderabbit",
                        author,
                        width=edge_width,
                        title=edge_title,
                        label=edge_label,
                        color=edge_color,
                        smooth={'type': 'curvedCW', 'roundness': roundness}
                    )
        
        # HTMLファイルとして保存
        html_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_centric.html")
        net.save_graph(html_path)
        
        # HTMLファイルを読み込んで、初期表示でfitするJavaScriptを追加
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # ローカルライブラリ参照をCDNに置き換え
        # TomSelectのローカルパスをCDNに変更
        html_content = html_content.replace(
            '<link href="lib/tom-select/tom-select.css" rel="stylesheet">',
            '<link href="https://cdn.jsdelivr.net/npm/tom-select@2.2.2/dist/css/tom-select.css" rel="stylesheet">'
        )
        html_content = html_content.replace(
            '<script src="lib/tom-select/tom-select.complete.min.js"></script>',
            '<script src="https://cdn.jsdelivr.net/npm/tom-select@2.2.2/dist/js/tom-select.complete.min.js"></script>'
        )
        
        # utils.jsのローカルパスも削除(不要な場合)
        html_content = html_content.replace(
            '<script src="lib/bindings/utils.js"></script>',
            '<!-- utils.js not needed for standalone usage -->'
        )
        
        # drawGraph()関数の最後にfit()を追加
        # network.on()の後に追加
        fit_script = """
                  
                  // 初期表示ですべてのノードとエッジを表示
                  network.once("stabilizationIterationsDone", function() {
                      network.fit({
                          animation: {
                              duration: 1000,
                              easingFunction: "easeInOutQuad"
                          }
                      });
                  });
"""
        
        # return network; の前に挿入
        html_content = html_content.replace(
            'return network;',
            fit_script + '\n                  return network;'
        )
        
        # 修正したHTMLを保存
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return html_path, csv_path
    
    def create_three_layer_network(
        self,
        csv1_path: str,
        csv2_path: str,
        repo_name: str = "Repository"
    ) -> str:
        """
        3層ネットワークグラフを作成
        CodeRabbit → Body Category → Target
        
        Args:
            csv1_path: coderabbit_analysis_1.csvのパス
            csv2_path: coderabbit_analysis_2.csvのパス
            repo_name: リポジトリ名
            
        Returns:
            生成されたHTMLファイルのパス
        """
        # CSV1を読み込み (source, body_category, data_source, count)
        csv1_data = []
        with open(csv1_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                csv1_data.append(row)
        
        # CSV2を読み込み (body_category, target, data_source, count)
        csv2_data = []
        with open(csv2_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                csv2_data.append(row)
        
        # PyVisネットワークを作成
        net = Network(
            height="900px",
            width="100%",
            bgcolor="#1a1a1a",
            font_color="#ffffff",
            directed=True,
            select_menu=True,
            filter_menu=True
        )
        
        # 階層レイアウトの設定
        net.set_options("""
        {
          "layout": {
            "hierarchical": {
              "enabled": true,
              "direction": "UD",
              "sortMethod": "directed",
              "nodeSpacing": 200,
              "levelSeparation": 300,
              "treeSpacing": 200
            }
          },
          "physics": {
            "enabled": false
          },
          "nodes": {
            "font": {
              "size": 16,
              "color": "#ffffff",
              "face": "arial"
            },
            "borderWidth": 2,
            "borderWidthSelected": 4
          },
          "edges": {
            "smooth": {
              "enabled": true,
              "type": "cubicBezier",
              "forceDirection": "vertical",
              "roundness": 0.5
            },
            "font": {
              "size": 12,
              "color": "#ffffff",
              "align": "middle",
              "strokeWidth": 3,
              "strokeColor": "#1a1a1a",
              "enabled": true
            },
            "arrows": {
              "to": {
                "enabled": true,
                "scaleFactor": 0.5
              }
            },
            "selectionWidth": 3
          },
          "interaction": {
            "hover": true,
            "tooltipDelay": 100,
            "zoomView": true,
            "dragView": true,
            "navigationButtons": true,
            "keyboard": {
              "enabled": true
            }
          },
          "configure": {
            "enabled": true,
            "filter": "layout,interaction",
            "showButton": true
          }
        }
        """)
        
        # データソース別の色定義
        data_source_colors = {
            'issue_comments': '#feca57',      # 黄色系
            'pr_reviews': '#48dbfb',          # 青系
            'pr_review_comments': '#ff6b6b',  # 赤系
            'pr_issue_comments': '#1dd1a1'    # 緑系
        }
        
        # 1. CodeRabbitノードを追加
        total_comments_csv1 = sum(int(row['count']) for row in csv1_data)
        net.add_node(
            "coderabbit",
            label="@coderabbit",
            title=f"<b>@coderabbit</b><br>総コメント数: {total_comments_csv1}",
            size=80,
            shape="image",
            image="https://pbs.twimg.com/profile_images/1867641822979452928/FruuM7Mr_400x400.jpg",
            level=0
        )
        
        # 2. Review Categoryノードを追加
        category_counts = defaultdict(int)
        for row in csv1_data:
            category_counts[row['review_category']] += int(row['count'])
        
        for category, total_count in category_counts.items():
            node_size = min(20 + total_count * 0.5, 60)
            net.add_node(
                f"cat_{category}",
                label=category[:20] if len(category) > 20 else category,
                title=f"<b>{category}</b><br>総コメント数: {total_count}",
                size=node_size,
                color="#9b59b6",
                shape="dot",
                level=1
            )
        
        # 3. Targetノードを追加
        target_counts = defaultdict(int)
        for row in csv2_data:
            target_counts[row['target']] += int(row['count'])
        
        for target, total_count in target_counts.items():
            node_size = min(20 + total_count * 0.5, 60)
            net.add_node(
                f"target_{target}",
                label=target,
                title=f"<b>{target}</b><br>総コメント数: {total_count}",
                size=node_size,
                color="#4ecdc4",
                shape="dot",
                level=2
            )
        
        # 4. CodeRabbit → Review Category のエッジを追加
        for row in csv1_data:
            count = int(row['count'])
            edge_width = min(1 + count * 0.1, 10)
            edge_color = data_source_colors.get(row['data_source'], '#888888')
            
            net.add_edge(
                "coderabbit",
                f"cat_{row['review_category']}",
                width=edge_width,
                title=f"{row['review_category']} ({row['data_source']}): {count}件",
                color=edge_color
            )
        
        # 5. Review Category → Target のエッジを追加
        for row in csv2_data:
            count = int(row['count'])
            edge_width = min(1 + count * 0.1, 10)
            edge_color = data_source_colors.get(row['data_source'], '#888888')
            
            net.add_edge(
                f"cat_{row['review_category']}",
                f"target_{row['target']}",
                width=edge_width,
                title=f"{row['review_category']} → {row['target']} ({row['data_source']}): {count}件",
                color=edge_color
            )
        
        # HTMLファイルとして保存
        html_path = os.path.join(self.output_dir, f"{repo_name}_coderabbit_centric.html")
        
        # PyVisのgenerate_html()を使用してHTML文字列を取得(cp932エラーを回避)
        html_content = net.generate_html()
        
        # UTF-8エンコーディングで保存
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # HTMLファイルを読み込んで、CDN参照とfit機能を追加
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # ローカルライブラリ参照をCDNに置き換え
        html_content = html_content.replace(
            '<link href="lib/tom-select/tom-select.css" rel="stylesheet">',
            '<link href="https://cdn.jsdelivr.net/npm/tom-select@2.2.2/dist/css/tom-select.css" rel="stylesheet">'
        )
        html_content = html_content.replace(
            '<script src="lib/tom-select/tom-select.complete.min.js"></script>',
            '<script src="https://cdn.jsdelivr.net/npm/tom-select@2.2.2/dist/js/tom-select.complete.min.js"></script>'
        )
        html_content = html_content.replace(
            '<script src="lib/bindings/utils.js"></script>',
            '<!-- utils.js not needed for standalone usage -->'
        )
        
        # 初期表示でfitする
        fit_script = """
                  
                  // 初期表示ですべてのノードとエッジを表示
                  network.once("stabilizationIterationsDone", function() {
                      network.fit({
                          animation: {
                              duration: 1000,
                              easingFunction: "easeInOutQuad"
                          }
                      });
                  });
"""
        
        html_content = html_content.replace(
            'return network;',
            fit_script + '\n                  return network;'
        )
        
        # 修正したHTMLを保存
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return html_path
