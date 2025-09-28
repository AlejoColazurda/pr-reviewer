import re, json, yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set
from git import Repo

# ==== util ====
def clean_path(p: str) -> str:
    return p.replace("\\", "/")

def first_int(s: str) -> Optional[int]:
    import re as _re
    m = _re.search(r'(\d+)', s)
    return int(m.group(1)) if m else None

def major_from_spec(spec: str) -> Optional[int]:
    import re as _re
    s = spec.strip()
    s = _re.sub(r'^[\^~<>=*\s]+', '', s)
    m = _re.match(r'(\d+)(?:\.\d+)?(?:\.\d+)?', s)
    if not m:
        return first_int(s)
    return int(m.group(1))

def compare_major(old: Optional[str], new: Optional[str]) -> Optional[Tuple[Optional[int], Optional[int]]]:
    if not old or not new:
        return None
    return (major_from_spec(old), major_from_spec(new))

def is_routes_php(path: str) -> bool:
    return path.endswith("routes.php") or "routes.php" in path

def is_openapi_file(path: str) -> bool:
    lower = path.lower()
    return lower.endswith("openapi.yaml") or lower.endswith("openapi.yml") or lower.endswith("openapi.json") or "openapi" in lower

def is_graphql_file(path: str) -> bool:
    lower = path.lower()
    return lower.endswith(".graphql") or lower.endswith(".gql")

def is_sql_migration(path: str) -> bool:
    lower = path.lower()
    return lower.endswith(".sql") or "/migrations/" in lower or "\\migrations\\" in path

def is_package_json(path: str) -> bool:
    return path.endswith("package.json")

def is_composer_json(path: str) -> bool:
    return path.endswith("composer.json")

def is_dockerfile(path: str) -> bool:
    return path.endswith("Dockerfile") or "Dockerfile" in path

def is_config_file(path: str) -> bool:
    lower = path.lower()
    config_patterns = ['.env', '.yaml', '.yml', '.json', '.toml', '.ini', '.conf']
    return any(lower.endswith(p) for p in config_patterns) or 'config' in lower

def is_proto_file(path: str) -> bool:
    return path.endswith(".proto")

def is_kubernetes_file(path: str) -> bool:
    lower = path.lower()
    return (lower.endswith('.yaml') or lower.endswith('.yml')) and \
           ('k8s' in lower or 'kubernetes' in lower or 'deployment' in lower or 'service' in lower)

# ==== extractors ====
JS_EXPORT_FUNC = re.compile(
    r'(?:export\s+function\s+(?P<n1>[A-Za-z0-9_]+)\s*\((?P<a1>[^\)]*)\))|'
    r'(?:export\s+const\s+(?P<n2>[A-Za-z0-9_]+)\s*=\s*\((?P<a2>[^\)]*)\)\s*=>)|'
    r'(?:exports\.(?P<n3>[A-Za-z0-9_]+)\s*=\s*function\s*\((?P<a3>[^\)]*)\))',
    re.MULTILINE
)

def extract_js_ts_exports(src: str) -> Dict[str, int]:
    out = {}
    for m in JS_EXPORT_FUNC.finditer(src):
        name = m.group('n1') or m.group('n2') or m.group('n3')
        args = m.group('a1') or m.group('a2') or m.group('a3') or ''
        argc = len([p for p in [a.strip() for a in args.split(',')] if p])
        out[name] = argc
    return out

PHP_PUBLIC_FUNC = re.compile(
    r'public\s+function\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)',
    re.MULTILINE
)

def extract_php_public_methods(src: str) -> Dict[str, int]:
    out = {}
    for name, args in PHP_PUBLIC_FUNC.findall(src):
        argc = len([p for p in [a.strip() for a in args.split(',')] if p])
        out[name] = argc
    return out

ROUTE_JS = re.compile(
    r'\b(app|router)\.(get|post|put|delete|patch)\s*\(\s*([\'"])(.*?)\3',
    re.IGNORECASE | re.MULTILINE
)

def extract_routes_js(src: str) -> Set[str]:
    return set([f"{m.group(2).upper()} {m.group(4)}" for m in ROUTE_JS.finditer(src)])

ROUTE_CAKE = re.compile(
    r'\$routes->connect\(\s*([\'"])(.*?)\1\s*,',
    re.MULTILINE
)

def extract_routes_php(src: str) -> Set[str]:
    return set([m.group(2) for m in ROUTE_CAKE.finditer(src)])

TYPE_BLOCK = re.compile(r'type\s+([A-Za-z0-9_]+)\s*\{([^}]*)\}', re.MULTILINE | re.DOTALL)

def extract_graphql_schema(src: str) -> Dict[str, Set[str]]:
    schema = {}
    for tname, body in TYPE_BLOCK.findall(src):
        fields = set()
        for line in body.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r'^([A-Za-z0-9_]+)\s*[:(]', line)
            if m:
                fields.add(m.group(1))
        schema[tname] = fields
    return schema

def extract_openapi_min(src: str, path: Path) -> Dict[str, Set[str]]:
    try:
        if path.suffix.lower() == ".json":
            data = json.loads(src)
        else:
            data = yaml.safe_load(src)
    except Exception:
        return {}
    out = {}
    paths = data.get("paths") or {}
    for pth, ops in paths.items():
        if not isinstance(ops, dict):
            continue
        out[pth] = set([k.lower() for k in ops.keys() if isinstance(ops.get(k), dict)])
    return out

SQL_DROP_PATTERNS = [
    r'\bDROP\s+TABLE\b',
    r'\bDROP\s+COLUMN\b',
    r'\bALTER\s+TABLE\b.*\bDROP\b',
    r'\bALTER\s+TABLE\b.*\bALTER\s+COLUMN\b.*\bTYPE\b',
    r'\bALTER\s+TABLE\b.*\bALTER\s+COLUMN\b.*\bSET\s+NOT\s+NULL\b',
    r'\bDROP\s+CONSTRAINT\b'
]
SQL_DROP_RE = re.compile("|".join(SQL_DROP_PATTERNS), re.IGNORECASE | re.DOTALL)

@dataclass
class ChangeItem:
    file: str
    kind: str
    detail: str
    severity: str  # high|medium|low

@dataclass
class FileDiff:
    path_old: Optional[str]
    path_new: Optional[str]
    change_type: str   # 'A','M','D','R'
    a_blob_text: str
    b_blob_text: str

def compare_signatures(old: Dict[str,int], new: Dict[str,int], file: str, lang: str) -> List[ChangeItem]:
    changes = []
    old_names = set(old.keys()); new_names = set(new.keys())
    removed = old_names - new_names
    for fn in sorted(removed):
        changes.append(ChangeItem(file, f"{lang}_signature_removed", f"{fn}()", "high"))
    for fn in sorted(old_names & new_names):
        if old[fn] != new[fn]:
            changes.append(ChangeItem(file, f"{lang}_signature_param_changed", f"{fn}(): {old[fn]} → {new[fn]} params", "high"))
    return changes

def compare_routes(old: Set[str], new: Set[str], file: str, flavor: str) -> List[ChangeItem]:
    return [ChangeItem(file, f"{flavor}_route_removed", r, "high") for r in sorted(old - new)]

def compare_openapi(old: Dict[str,Set[str]], new: Dict[str,Set[str]], file: str) -> List[ChangeItem]:
    changes = []
    for p in sorted(set(old.keys()) - set(new.keys())):
        changes.append(ChangeItem(file, "openapi_path_removed", f"{p}", "high"))
    for p in sorted(set(old.keys()) & set(new.keys())):
        for op in sorted(old[p] - new[p]):
            changes.append(ChangeItem(file, "openapi_operation_removed", f"{op.upper()} {p}", "high"))
    return changes

def detect_sql_breaks(sql_new: str, file: str) -> List[ChangeItem]:
    changes = []
    
    # Enhanced SQL destructive patterns
    sql_patterns = [
        (r'\bDROP\s+TABLE\b', "DROP TABLE detectado", "high"),
        (r'\bDROP\s+COLUMN\b', "DROP COLUMN detectado", "high"),
        (r'\bTRUNCATE\s+TABLE\b', "TRUNCATE detectado", "high"),
        (r'\bALTER\s+TABLE\b.*\bDROP\b', "ALTER TABLE DROP detectado", "high"),
        (r'\bALTER\s+TABLE\b.*\bALTER\s+COLUMN\b.*\bTYPE\b', "Cambio de tipo de columna", "high"),
        (r'\bALTER\s+TABLE\b.*\bSET\s+NOT\s+NULL\b', "Restricción NOT NULL agregada", "medium"),
        (r'\bDROP\s+CONSTRAINT\b', "DROP CONSTRAINT detectado", "medium"),
        (r'\bDROP\s+INDEX\b', "DROP INDEX detectado", "low")
    ]
    
    for pattern, description, severity in sql_patterns:
        if re.search(pattern, sql_new, re.IGNORECASE):
            changes.append(ChangeItem(file, "sql_destructive_change", description, severity))
    
    return changes

def get_file_type(path: str) -> str:
    """Classify file type for statistics"""
    lower = path.lower()
    
    if lower.endswith(('.js', '.ts', '.jsx', '.tsx')):
        return 'javascript'
    elif lower.endswith(('.py', '.pyw')):
        return 'python'
    elif lower.endswith('.php'):
        return 'php'
    elif lower.endswith(('.java', '.kt')):
        return 'jvm'
    elif lower.endswith(('.go')):
        return 'go'
    elif lower.endswith(('.rs')):
        return 'rust'
    elif lower.endswith(('.c', '.cpp', '.h', '.hpp')):
        return 'c_cpp'
    elif lower.endswith(('.yaml', '.yml')):
        return 'yaml'
    elif lower.endswith('.json'):
        return 'json'
    elif lower.endswith(('.sql')):
        return 'sql'
    elif lower.endswith(('.graphql', '.gql')):
        return 'graphql'
    elif lower.endswith(('.proto')):
        return 'protobuf'
    elif 'dockerfile' in lower:
        return 'docker'
    elif lower.endswith(('.md', '.txt')):
        return 'documentation'
    else:
        return 'other'

def compare_deps_major_bumps(old: Dict[str,str], new: Dict[str,str], file: str, eco: str) -> List[ChangeItem]:
    changes = []
    for dep, new_spec in new.items():
        old_spec = old.get(dep)
        cm = compare_major(old_spec, new_spec) if old_spec else None
        if cm and cm[0] is not None and cm[1] is not None and cm[1] > cm[0]:
            changes.append(ChangeItem(file, f"{eco}_major_bump", f"{dep}: {old_spec} → {new_spec}", "medium"))
    return changes

def collect_diffs(repo_path: str, base_ref: str, head_ref: str) -> List[FileDiff]:
    repo = Repo(repo_path)
    repo.git.fetch('--all', '--prune')
    base = repo.commit(base_ref)
    head = repo.commit(head_ref)
    diffs = head.diff(base, create_patch=True)
    out: List[FileDiff] = []
    for d in diffs:
        ct = 'M'
        if d.new_file and not d.renamed: ct = 'A'
        elif d.deleted_file: ct = 'D'
        elif d.renamed: ct = 'R'
        path_old = clean_path(d.a_path) if d.a_path else None
        path_new = clean_path(d.b_path) if d.b_path else None
        a_text = b_text = ""
        try:
            if d.a_blob: a_text = d.a_blob.data_stream.read().decode("utf-8", errors="ignore")
        except Exception: pass
        try:
            if d.b_blob: b_text = d.b_blob.data_stream.read().decode("utf-8", errors="ignore")
        except Exception: pass
        out.append(FileDiff(path_old, path_new, ct, a_text, b_text))
    return out

def analyze(repo_path: str, base_ref: str, head_ref: str) -> dict:
    diffs = collect_diffs(repo_path, base_ref, head_ref)
    findings: List[ChangeItem] = []
    file_summary = []

    for fd in diffs:
        path = fd.path_new or fd.path_old or ""
        if not path: continue

        if path.endswith((".js",".ts",".tsx",".jsx")) and fd.change_type in ("A","M","R"):
            findings += compare_signatures(
                extract_js_ts_exports(fd.a_blob_text or ""),
                extract_js_ts_exports(fd.b_blob_text or ""),
                path, "js_ts"
            )

        if path.endswith(".php") and fd.change_type in ("A","M","R"):
            findings += compare_signatures(
                extract_php_public_methods(fd.a_blob_text or ""),
                extract_php_public_methods(fd.b_blob_text or ""),
                path, "php"
            )

        if path.endswith((".js",".ts",".tsx")) and fd.change_type in ("A","M","R"):
            findings += compare_routes(
                extract_routes_js(fd.a_blob_text or ""),
                extract_routes_js(fd.b_blob_text or ""),
                path, "express"
            )

        if is_routes_php(path) and fd.change_type in ("A","M","R"):
            old_r = extract_routes_php(fd.a_blob_text or ""); new_r = extract_routes_php(fd.b_blob_text or "")
            for r in sorted(old_r - new_r):
                findings.append(ChangeItem(path, "cakephp_route_removed", r, "high"))

        if is_openapi_file(path) and fd.change_type in ("A","M","R"):
            findings += compare_openapi(
                extract_openapi_min(fd.a_blob_text or "", Path(path)),
                extract_openapi_min(fd.b_blob_text or "", Path(path)),
                path
            )

        if is_graphql_file(path) and fd.change_type in ("A","M","R"):
            old_g = extract_graphql_schema(fd.a_blob_text or ""); new_g = extract_graphql_schema(fd.b_blob_text or "")
            for t in sorted(set(old_g.keys()) & set(new_g.keys())):
                for f in sorted(old_g[t] - new_g[t]):
                    findings.append(ChangeItem(path, "graphql_field_removed", f"{t}.{f}", "high"))
            for t in sorted(set(old_g.keys()) - set(new_g.keys())):
                findings.append(ChangeItem(path, "graphql_type_removed", t, "high"))

        if is_sql_migration(path) and fd.change_type in ("A","M","R"):
            findings += detect_sql_breaks(fd.b_blob_text or "", path)

        if is_package_json(path) and fd.change_type in ("A","M","R"):
            try:
                old = json.loads(fd.a_blob_text) if fd.a_blob_text else {}
                new = json.loads(fd.b_blob_text) if fd.b_blob_text else {}
            except Exception:
                old, new = {}, {}
            for sect in ("dependencies","devDependencies","peerDependencies"):
                findings += compare_deps_major_bumps(old.get(sect, {}), new.get(sect, {}), path, f"node_{sect}")

        if is_composer_json(path) and fd.change_type in ("A","M","R"):
            try:
                old = json.loads(fd.a_blob_text) if fd.a_blob_text else {}
                new = json.loads(fd.b_blob_text) if fd.b_blob_text else {}
            except Exception:
                old, new = {}, {}
            findings += compare_deps_major_bumps(old.get("require", {}), new.get("require", {}), path, "php_require")
            findings += compare_deps_major_bumps(old.get("require-dev", {}), new.get("require-dev", {}), path, "php_require_dev")

        file_summary.append({
            "file": path, "change": fd.change_type,
            "added_bytes": len(fd.b_blob_text or ""), "removed_bytes": len(fd.a_blob_text or "")
        })

    sev_score = {"high": 3, "medium": 2, "low": 1}
    total_score = sum(sev_score.get(f.severity,1) for f in findings)

    return {
        "files_changed": len(file_summary),
        "score": total_score,
        "findings": [f.__dict__ for f in findings],
        "file_summary": file_summary
    }
