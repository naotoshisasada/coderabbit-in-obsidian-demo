"""データ管理の共通機能モジュール"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List


class DateTimeEncoder(json.JSONEncoder):
    """datetimeオブジェクトをJSON形式に変換するエンコーダー"""
    
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def datetime_decoder(dct: Dict) -> Dict:
    """
    JSON形式の日時文字列をdatetimeオブジェクトに変換
    
    Args:
        dct: 辞書
        
    Returns:
        変換後の辞書
    """
    for key, value in dct.items():
        if isinstance(value, str):
            # ISO形式の日時文字列を検出
            if 'T' in value and (value.endswith('Z') or '+' in value or value.count(':') >= 2):
                try:
                    # ISO形式の日時をパース
                    dct[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    pass
    return dct


def save_json(filepath: str, data: Any, ensure_dir: bool = True) -> None:
    """
    データをJSONファイルに保存
    
    Args:
        filepath: 保存先ファイルパス
        data: 保存するデータ
        ensure_dir: ディレクトリが存在しない場合に作成するか
    """
    if ensure_dir:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, cls=DateTimeEncoder)
    
    print(f"  💾 保存: {filepath}")


def load_json(filepath: str) -> Any:
    """
    JSONファイルからデータを読み込み
    
    Args:
        filepath: 読み込むファイルパス
        
    Returns:
        読み込んだデータ
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"ファイルが見つかりません: {filepath}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f, object_hook=datetime_decoder)
    
    print(f"  📂 読み込み: {filepath}")
    return data


def get_data_dir() -> str:
    """
    データディレクトリのパスを取得
    
    Returns:
        データディレクトリの絶対パス
    """
    # プロジェクトルートディレクトリを取得(srcの親ディレクトリ)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    data_dir = os.path.join(project_root, 'Assets', 'data')
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_data_path(filename: str) -> str:
    """
    データファイルのパスを取得
    
    Args:
        filename: ファイル名
        
    Returns:
        データファイルの絶対パス
    """
    return os.path.join(get_data_dir(), filename)


def data_exists(filename: str) -> bool:
    """
    データファイルが存在するか確認
    
    Args:
        filename: ファイル名
        
    Returns:
        存在する場合True
    """
    return os.path.exists(get_data_path(filename))
