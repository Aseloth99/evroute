"""Every text file the package, its tools and tests read or write names its encoding.

Without it Python uses the locale code page on Windows (cp1254 on Turkish systems), so JSON with Turkish
place names written by `evroute plan --json` or the experiment tables would be mojibake or fail to read.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _calls_without_encoding(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name not in ("write_text", "read_text", "open"):
            continue
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id in ("Image", "webbrowser"):
            continue  # Pillow images and the web browser are not text files
        if any(k.arg == "encoding" for k in node.keywords):
            continue
        mode = None
        if name == "open":
            pos = 1 if isinstance(func, ast.Name) else 0
            if len(node.args) > pos and isinstance(node.args[pos], ast.Constant):
                mode = node.args[pos].value
            for k in node.keywords:
                if k.arg == "mode" and isinstance(k.value, ast.Constant):
                    mode = k.value.value
            if isinstance(mode, str) and "b" in mode:
                continue
        if name == "read_text" and isinstance(func, ast.Name):
            continue  # evroute.data.read_text: package data, decodes UTF-8 itself
        yield node.lineno


def test_text_files_name_their_encoding():
    missing = []
    for folder in ("src", "tools", "tests"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            missing += [f"{path.relative_to(ROOT)}:{line}" for line in _calls_without_encoding(path)]
    assert not missing, "encoding='utf-8' missing: " + ", ".join(missing)
