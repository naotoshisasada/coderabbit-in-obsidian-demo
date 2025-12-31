import re

# HTMLファイルを読み込む
with open('visualizations/tegnike_aituber-kit_reviewer_network.html', 'r', encoding='utf-8') as f:
    html_content = f.read()

print("Original file size:", len(html_content))

# 1. select-menuセクション全体を削除
html_content = re.sub(
    r'<div id="select-menu"[^>]*>.*?</div>\s*</div>\s*</div>',
    '<!-- TomSelect menu removed -->',
    html_content,
    flags=re.DOTALL
)

# 2. TomSelectの初期化コード全体を削除(let xxx = new TomSelect...)
# より広範囲にマッチするパターン
html_content = re.sub(
    r'let\s+\w+Control\s*=\s*new\s+TomSelect\s*\([^;]*?\}\s*\)\s*;',
    '// TomSelect removed',
    html_content,
    flags=re.DOTALL
)

# 3. 関数定義も削除(addValues, updateValueFilter, selectNode など)
# selectNode関数を削除
html_content = re.sub(
    r'function\s+selectNode\s*\([^)]*\)\s*\{[^}]*\}',
    '// selectNode removed',
    html_content,
    flags=re.DOTALL
)

# 4. neighbourhoodHighlight関連を削除
html_content = html_content.replace('network.on("selectNode", neighbourhoodHighlight);', '// neighbourhoodHighlight removed')
html_content = html_content.replace("network.on('selectNode', neighbourhoodHighlight);", '// neighbourhoodHighlight removed')

print("Modified file size:", len(html_content))

# 保存
with open('visualizations/tegnike_aituber-kit_reviewer_network.html', 'w', encoding='utf-8') as f:
    f.write(html_content)

print("✓ TomSelect sections removed successfully!")
print("✓ HTML file updated")
