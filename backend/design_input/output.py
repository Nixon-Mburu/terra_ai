import os
import json
from datetime import datetime
from typing import Dict, Any, List

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'saved_designs'))
os.makedirs(_BASE_DIR, exist_ok=True)

def _safe_name(name: str) -> str:
    return ''.join(c for c in name.replace(' ', '_') if c.isalnum() or c in ('_', '-'))[:64]

def _file_path(filename: str) -> str:
    return os.path.join(_BASE_DIR, filename)

def save_design(design: Dict[str, Any], project_name: str) -> Dict[str, Any]:
    ts = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
    safe = _safe_name(project_name or 'untitled')
    filename = f"{ts}_{safe}.json"
    path = _file_path(filename)

    payload = {
        'project_name': project_name,
        'timestamp': ts,
        'data': design,
    }

    with open(path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return {
        'success': True,
        'message': 'Design saved',
        'filepath': path,
        'filename': filename,
        'ec2_status': 'skipped',
        'ec2_message': 'EC2 integration not configured',
    }

def get_all_designs() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for name in sorted(os.listdir(_BASE_DIR)):
        if not name.endswith('.json'):
            continue
        try:
            with open(_file_path(name), 'r', encoding='utf-8') as f:
                data = json.load(f)
            items.append({
                'filename': name,
                'timestamp': data.get('timestamp'),
                'project_name': data.get('project_name', 'untitled'),
            })
        except Exception:
            continue
    items.sort(key=lambda x: x.get('timestamp') or '', reverse=True)
    return items

def get_latest_design() -> Dict[str, Any] | None:
    designs = get_all_designs()
    if not designs:
        return None
    latest = designs[0]
    try:
        with open(_file_path(latest['filename']), 'r', encoding='utf-8') as f:
            data = json.load(f)
        return {
            'filename': latest['filename'],
            'timestamp': data.get('timestamp'),
            'project_name': data.get('project_name', 'untitled'),
            'data': data.get('data'),
        }
    except Exception:
        return None

class _DesignHandler:
    save_design = staticmethod(save_design)
    get_all_designs = staticmethod(get_all_designs)
    get_latest_design = staticmethod(get_latest_design)

design_handler = _DesignHandler()
