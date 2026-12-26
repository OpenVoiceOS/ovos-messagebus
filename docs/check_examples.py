#!/usr/bin/env python3
"""Compare the tables and blocks in README.md and docs/ with the source files.

Reads the sources as text and AST. It does not import the package.
"""
import ast
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "ovos_messagebus"
SOURCES = ["__main__.py", "load_config.py", "event_handler.py", "backends/webrockets_backend.py"]
CONFIG_NAMES = {"websocket_config", "websocket_configs", "ovos_cfg"}

errors = []


def check(name, documented, actual):
    print(f"{name}: {len(documented)} documented, {len(actual)} in code")
    if documented != actual:
        errors.append(f"{name}: documented {documented} != code {actual}")


def rows(page, header):
    """Cells of each row of the table whose header row starts with `header`."""
    out, inside = [], False
    for line in (ROOT / page).read_text().splitlines():
        if line.startswith(header):
            inside = True
        elif inside and line.startswith("|"):
            if not line.startswith("|---"):
                out.append([c.strip() for c in line.strip("|").split("|")])
        elif inside:
            break
    return out


def ticked(cell):
    return cell.strip("`")


def code_keys():
    """websocket keys that the sources read, with the fallback value of each."""
    keys = {}
    for name in SOURCES:
        for node in ast.walk(ast.parse((PKG / name).read_text())):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get" and node.args
                    and isinstance(node.args[0], ast.Constant)):
                continue
            owner = node.func.value
            is_websocket = (isinstance(owner, ast.Name) and owner.id in CONFIG_NAMES) or (
                isinstance(owner, ast.Call) and owner.args
                and isinstance(owner.args[0], ast.Constant) and owner.args[0].value == "websocket")
            if is_websocket:
                default = ast.literal_eval(node.args[1]) if len(node.args) > 1 else None
                keys.setdefault(node.args[0].value, default)
    return keys


keys = code_keys()
table = rows("docs/configuration.md", "| Key |")
check("configuration keys", sorted(ticked(r[0]) for r in table), sorted(keys))
for row in table:
    key, cell = ticked(row[0]), row[2]
    documented = None if cell in ("none", "off") else json.loads(ticked(cell))
    check(f"fallback of {key}", [documented], [keys.get(key)])

for page in ["README.md", "docs/configuration.md"]:
    for block in re.findall(r"```json\n(.*?)```", (ROOT / page).read_text(), re.S):
        data = json.loads(block)
        if "websocket" in data:
            check(f"{page} json keys not in code", sorted(set(data["websocket"]) - set(keys)), [])

handler = (PKG / "event_handler.py").read_text()
sent = sorted({node.args[0].value for node in ast.walk(ast.parse(handler))
               if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Message"
               and node.args and isinstance(node.args[0], ast.Constant)})
check("server message types",
      sorted(ticked(r[0]) for r in rows("docs/events.md", "| Message type |")), sent)
reason = re.search(r'"reason": "(\w+)"', handler).group(1)
check("rejection reason",
      re.findall(r'"reason": "(\w+)"', (ROOT / "docs/events.md").read_text()), [reason])

bench = ast.parse((ROOT / "benchmark/run_benchmark.py").read_text())
options = {}
for node in ast.walk(bench):
    if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument":
        kw = {k.arg: ast.literal_eval(k.value) for k in node.keywords if k.arg in ("default", "action")}
        options[node.args[0].value] = "off" if kw.get("action") == "store_true" else str(kw["default"])
check("benchmark options",
      sorted((ticked(r[0]), ticked(r[1])) for r in rows("docs/backends.md", "| Option |")),
      sorted(options.items()))

project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
pages = [ROOT / "README.md", ROOT / "AGENTS.md", *sorted((ROOT / "docs").glob("*.md"))]
text = "\n".join(p.read_text() for p in pages)
extras = set(re.findall(r"ovos-messagebus\[(\w+)\]", text))
for group in re.findall(r'-e "\.\[([\w,]+)\]"', text):
    extras.update(group.split(","))
check("extras not in pyproject.toml", sorted(extras - set(project["optional-dependencies"])), [])
started = re.search(r"## Start\n\n```bash\n(\S+)", (ROOT / "README.md").read_text()).group(1)
check("console script", [started], sorted(project["scripts"]))
for module in sorted(set(re.findall(r"python -m (ovos_messagebus[\w.]*)", text))):
    path = ROOT / module.replace(".", "/")
    check(f"module {module} missing",
          [] if path.with_suffix(".py").is_file() or (path / "__main__.py").is_file() else [module], [])

defs = {}
for name in SOURCES:
    module = "ovos_messagebus." + name[:-3].replace("/", ".")
    defs[module] = {node.name for node in ast.parse((PKG / name).read_text()).body
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
for module, func in re.findall(r"from (ovos_messagebus[\w.]*) import (\w+)", text):
    check(f"import {module}.{func} missing", [] if func in defs.get(module, ()) else [func], [])
for func, module in re.findall(r"`(\w+)\([^`]*\)` in `(ovos_messagebus[\w.]*)`", text):
    check(f"function {module}.{func} missing", [] if func in defs.get(module, ()) else [func], [])

for page in ["README.md", "docs/events.md"]:
    blocks = [json.loads(b) for b in re.findall(r"```json\n(.*?)```", (ROOT / page).read_text(), re.S)]
    check(f"{page} message types not in code",
          sorted({b["type"] for b in blocks if "type" in b} - set(sent)), [])

shipped = {ticked(r[0]): ticked(r[1]) for r in table}
for block in re.findall(r"```json\n(.*?)```", (ROOT / "README.md").read_text(), re.S):
    for key, value in json.loads(block).get("websocket", {}).items():
        check(f"README value of {key} and the configuration page", [json.dumps(value)], [shipped.get(key)])

for path in pages:
    links = re.findall(r"\]\((?!http)([^)#]+)", path.read_text())
    check(f"{path.name} broken links", [t for t in links if not (path.parent / t).exists()], [])

for error in errors:
    print("FAIL", error)
raise SystemExit(1 if errors else 0)
