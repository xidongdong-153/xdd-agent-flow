#!/usr/bin/env python3
"""为 Agent 扫描项目、查询相关文档和执行只读检查；仅使用 Python 标准库。"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

MAX_FILES = 50000
MAX_TEXT_BYTES = 512 * 1024
STATUSES = {"implemented", "planned", "mixed", "unconfirmed"}
IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".cache", ".next", ".nuxt",
    ".turbo", "dist", "build", "coverage", "target", "vendor",
}
MANIFESTS = {
    "package.json", "pyproject.toml", "requirements.txt", "setup.cfg", "setup.py",
    "Pipfile", "Cargo.toml", "go.mod", "go.work", "Gemfile", "composer.json",
    "pom.xml", "build.gradle", "build.gradle.kts", "Makefile", "justfile",
    "Dockerfile", "docker-compose.yml", "compose.yaml", "pnpm-workspace.yaml",
    "deno.json", "deno.jsonc", "bunfig.toml", "mix.exs", "Package.swift",
    "CMakeLists.txt", "pubspec.yaml",
}
INDEX_NAMES = ("index.md", "README.md", "index.mdx", "README.mdx")


class InputError(Exception):
    """可以直接说明给用户的输入或读取问题。"""


def inside(root, path):
    try:
        path.resolve().relative_to(root)
        return True
    except (ValueError, OSError, RuntimeError):
        return False


def project_path(root, value):
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = root / path
    if not inside(root, path):
        raise InputError("路径必须位于项目内，且不能通过软链接指向项目外：" + str(value))
    return Path(os.path.abspath(path))


def relative(root, path):
    return path.relative_to(root).as_posix()


def readable_text(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise InputError("不是普通文件，未读取正文：" + str(path))
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags)
    try:
        # 复查已打开的文件，避免检查后被替换为 FIFO 等特殊文件而阻塞。
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise InputError("不是普通文件，未读取正文：" + str(path))
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            data = stream.read(MAX_TEXT_BYTES + 1)
    finally:
        os.close(descriptor)
    if len(data) > MAX_TEXT_BYTES:
        raise InputError("文件超过 512 KiB，未读取正文：" + str(path))
    try:
        return data.decode("utf-8-sig")
    except UnicodeError as error:
        raise InputError("文件不是有效的 UTF-8 文本：" + str(path)) from error


def git_output(root, *args):
    if not shutil.which("git"):
        return None
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *args],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def split_paths(data):
    return [os.fsdecode(item) for item in data.split(b"\0") if item]


def excluded(name):
    parts = Path(name).parts
    if any(part in IGNORED_DIRS for part in parts):
        return True
    base = parts[-1] if parts else ""
    if base.startswith(".env"):
        return not base.endswith((".example", ".sample", ".template"))
    return base.endswith((".pem", ".key", ".p12", ".pfx"))


def inventory(root):
    data = git_output(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    method = "git" if data is not None else "walk"
    files = set()
    count = 0
    truncated = False
    if data is not None:
        candidates = split_paths(data)
    else:
        def walk():
            def on_error(error):
                raise InputError("目录扫描失败：" + str(error))
            for directory, dirs, names in os.walk(root, followlinks=False, onerror=on_error):
                dirs[:] = sorted(
                    d for d in dirs
                    if d not in IGNORED_DIRS and not (Path(directory) / d).is_symlink()
                )
                for name in sorted(names):
                    yield relative(root, Path(directory) / name)
        candidates = walk()
    for name in candidates:
        count += 1
        if count > MAX_FILES:
            truncated = True
            break
        path = root / name
        if not excluded(name) and inside(root, path) and path.is_file():
            files.add(name)
    return sorted(files), method, truncated


def changed_files(root):
    outputs = [
        git_output(root, "diff", "--name-only", "--relative", "-z"),
        git_output(root, "diff", "--cached", "--name-only", "--relative", "-z"),
        git_output(root, "ls-files", "--others", "--exclude-standard", "-z"),
    ]
    if any(output is None for output in outputs):
        return {"available": False, "files": [], "note": "Git 不可用、读取失败或当前目录不属于仓库。"}
    names = set()
    for output in outputs:
        names.update(split_paths(output))
    return {
        "available": True,
        "files": sorted(name for name in names if not excluded(name)),
        "note": "仅包含未提交变更，不代表上次生成文档以来的全部变化。",
    }


def scalar(value):
    value = value.strip()
    if value.startswith('"'):
        result = json.loads(value)
        if not isinstance(result, str):
            raise ValueError("字段必须是字符串")
        return result
    if value.startswith("'"):
        if not value.endswith("'") or len(value) < 2:
            raise ValueError("单引号字符串未闭合")
        return value[1:-1].replace("''", "'")
    if value in {"|", ">", "|-", ">-", "|+", ">+"} or value.startswith(("&", "*")):
        raise ValueError("不支持多行字符串、锚点或别名，请由 Agent 读取原文")
    return re.split(r"\s+#", value, maxsplit=1)[0].strip()


def valid_pattern(pattern):
    if not isinstance(pattern, str) or not pattern.strip():
        raise ValueError("paths 中的每项必须是非空字符串")
    if (
        pattern.startswith("/") or "\\" in pattern or re.match(r"^[A-Za-z]:", pattern)
        or any(part in {"..", ".", ""} for part in pattern.rstrip("/").split("/"))
        or any(ord(char) < 32 or ord(char) == 127 for char in pattern)
    ):
        raise ValueError("paths 必须是使用 / 的项目相对路径，不能包含 ..、空路径段或控制字符")
    return pattern


def pattern_regex(pattern):
    pattern = valid_pattern(pattern)
    if pattern.endswith("/"):
        pattern += "**"
    segments = pattern.split("/")
    result = "^"
    for number, segment in enumerate(segments):
        last = number == len(segments) - 1
        if segment == "**":
            result += ".*" if last else "(?:[^/]+/)*"
        else:
            for char in segment:
                result += "[^/]*" if char == "*" else "[^/]" if char == "?" else re.escape(char)
            if not last:
                result += "/"
    return re.compile(result + "$")


def frontmatter(text):
    lines = text.splitlines()
    metadata, errors = {}, []
    if not lines or lines[0] != "---":
        return metadata, errors, 0
    end = next((i for i, line in enumerate(lines[1:201], 1) if line == "---"), None)
    if end is None:
        return metadata, [(1, "文档头部的 --- 未在前 200 行闭合")], 0
    pending = None
    for index, line in enumerate(lines[1:end], 2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        field = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        try:
            if field:
                key, value = field.groups()
                pending = None
                if key not in {"description", "status", "paths"}:
                    continue
                if key in metadata:
                    raise ValueError("元数据字段重复：" + key)
                metadata[key] = [] if key == "paths" else ""
                if key == "paths":
                    if not value:
                        pending = "paths"
                    else:
                        paths = json.loads(value)
                        if not isinstance(paths, list):
                            raise ValueError("paths 必须是块列表或 JSON 字符串数组")
                        metadata[key] = [valid_pattern(item) for item in paths]
                else:
                    metadata[key] = scalar(value)
            elif pending == "paths":
                if not stripped.startswith("- "):
                    raise ValueError("paths 的每项需要以 - 开头")
                metadata["paths"].append(valid_pattern(scalar(stripped[2:])))
        except (ValueError, TypeError) as error:
            errors.append((index, "元数据格式错误：" + str(error)))
    if "status" in metadata and metadata["status"] not in STATUSES:
        errors.append((2, "status 只支持 implemented、planned、mixed、unconfirmed"))
    return metadata, errors, end + 1


def prose_lines(text, header_lines=0, strip_inline=True):
    """保留原行号，屏蔽元数据、代码和 HTML 注释。"""
    result, fence, comment = [], None, False
    for number, original in enumerate(text.splitlines(), 1):
        line = original
        if number <= header_lines:
            result.append((number, ""))
            continue
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            token, tail = marker.groups()
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not tail.strip():
                fence = None
            result.append((number, ""))
            continue
        if fence:
            result.append((number, ""))
            continue
        visible = ""
        while line:
            if comment:
                end = line.find("-->")
                if end < 0:
                    line = ""
                else:
                    line, comment = line[end + 3:], False
            else:
                start = line.find("<!--")
                if start < 0:
                    visible += line
                    line = ""
                else:
                    visible += line[:start]
                    line, comment = line[start + 4:], True
        if strip_inline:
            visible = re.sub(r"(`+).*?\1", "", visible)
        result.append((number, visible))
    return result


def load_documents(root, docs):
    if not docs.exists():
        return []
    if not docs.is_dir():
        raise InputError("文档路径不是目录：" + str(docs))
    documents = []
    def on_error(error):
        raise InputError("文档目录读取失败：" + str(error))
    for directory, dirs, names in os.walk(docs, followlinks=False, onerror=on_error):
        dirs[:] = sorted(
            d for d in dirs if d not in IGNORED_DIRS and not (Path(directory) / d).is_symlink()
        )
        for name in sorted(names):
            if Path(name).suffix.lower() not in {".md", ".mdx"}:
                continue
            path = Path(directory) / name
            item = {
                "path": relative(root, path), "title": path.stem, "description": "",
                "status": "", "paths": [], "metadata_errors": [],
                "_text": "", "_header": 0, "_metadata": {}, "_managed": False,
            }
            try:
                if not inside(root, path):
                    raise InputError("文档软链接指向项目外，未读取")
                text = readable_text(path)
                metadata, errors, header = frontmatter(text)
                title = next(
                    (line[2:].strip() for _, line in prose_lines(text, header, False) if line.startswith("# ")),
                    path.stem,
                )
                item.update({
                    "title": title, "description": metadata.get("description", ""),
                    "status": metadata.get("status", ""), "paths": metadata.get("paths", []),
                    "metadata_errors": [{"line": line, "message": message} for line, message in errors],
                    "_text": text, "_header": header, "_metadata": metadata,
                    "_managed": (
                        "paths" in metadata or metadata.get("status") in STATUSES
                        or bool(errors and not header and re.search(r"(?m)^paths:", text[:16384]))
                    ),
                })
            except (OSError, InputError) as error:
                item["_read_error"] = str(error)
            documents.append(item)
    return sorted(documents, key=lambda item: item["path"])


def public_document(doc):
    result = {key: value for key, value in doc.items() if not key.startswith("_")}
    if "_read_error" in doc:
        result["read_error"] = doc["_read_error"]
    return result


def entrypoints(root, docs, documents):
    names = {doc["path"] for doc in documents}
    return [relative(root, docs / name) for name in INDEX_NAMES if relative(root, docs / name) in names]


def scan(root, docs):
    files, method, truncated = inventory(root)
    documents = load_documents(root, docs)
    manifests = [name for name in files if Path(name).name in MANIFESTS]
    packages = []
    for name in manifests:
        if Path(name).name != "package.json":
            continue
        item = {"path": name}
        try:
            data = json.loads(readable_text(root / name))
            if not isinstance(data, dict):
                raise ValueError("JSON 根节点不是对象")
            for key in ("name", "packageManager", "workspaces", "engines", "scripts"):
                if key in data:
                    item[key] = data[key]
            for key in ("dependencies", "devDependencies"):
                if isinstance(data.get(key), dict):
                    item[key] = sorted(data[key])
        except (OSError, ValueError, InputError) as error:
            item["read_error"] = str(error)
        packages.append(item)
    candidates = [
        name for name in files
        if re.search(r"(^|/)(main|index|app|server|cli)\.[^/]+$|(^|/)(schema|migrations|routes|tests?)(/|\.)|^\.github/workflows/", name)
        and Path(name).suffix.lower() not in {".md", ".mdx"}
    ]
    return {
        "command": "scan", "root": str(root), "docs": relative(root, docs),
        "inventory": {
            "method": method, "files_count": len(files), "truncated": truncated,
            "note": "使用 Git 忽略规则。" if method == "git" else "按目录扫描，未解析 .gitignore。",
            "extensions": dict(Counter(Path(name).suffix or "无扩展名" for name in files).most_common(20)),
            "top_level": sorted({Path(name).parts[0] for name in files})[:80],
        },
        "manifests": manifests[:100], "manifests_truncated": len(manifests) > 100,
        "packages": packages[:60], "packages_truncated": len(packages) > 60,
        "instructions": [name for name in files if Path(name).name in {"AGENTS.md", "CLAUDE.md", "GEMINI.md"}],
        "source_candidates": candidates[:80], "source_candidates_truncated": len(candidates) > 80,
        "documents": [public_document(doc) for doc in documents],
        "entrypoints": entrypoints(root, docs, documents), "changes": changed_files(root),
    }


def context(root, docs, file_args, query, limit):
    documents = load_documents(root, docs)
    files = []
    for value in file_args:
        path = project_path(root, value)
        files.append(relative(root, path))
    words = query.casefold().split()
    matches = []
    for doc in documents:
        reasons, score = [], 0
        if "_read_error" in doc:
            continue
        for pattern in ([] if doc["metadata_errors"] else doc["paths"]):
            for name in files:
                if pattern_regex(pattern).fullmatch(name):
                    reasons.append("源码路径匹配：" + name + " → " + pattern)
                    score = max(score, 100 + len(pattern.replace("*", "")))
        searchable = " ".join((doc["path"], doc["title"], doc["description"])).casefold()
        found = [word for word in words if word in searchable]
        if found:
            reasons.append("标题、简介或文档路径命中：" + "、".join(found))
            score += len(found)
        if not files and not words:
            reasons.append("文档目录浏览")
        if reasons:
            matches.append({**public_document(doc), "reasons": reasons, "_score": score})
    matches.sort(key=lambda item: (-item["_score"], item["path"]))
    visible = [{key: value for key, value in item.items() if key != "_score"} for item in matches[:limit]]
    return {
        "command": "context", "root": str(root), "entrypoints": entrypoints(root, docs, documents),
        "files": files, "query": query, "total_matches": len(matches),
        "truncated": len(matches) > limit, "matches": visible,
        "read_errors": [{"path": doc["path"], "message": doc["_read_error"]} for doc in documents if "_read_error" in doc],
        "metadata_errors": [{"path": doc["path"], "errors": doc["metadata_errors"]} for doc in documents if doc["metadata_errors"]],
        "incomplete": any(doc.get("_read_error") or doc["metadata_errors"] for doc in documents),
        "note": "只返回路径和简介，请按需读取正文；无匹配不代表项目中没有相关实现。",
    }


def markdown_links(lines):
    """提取常见行内链接和显式引用式链接，不解释完整 Markdown 或 MDX。"""
    definitions = {}
    for _, line in lines:
        found = re.match(r"^\s{0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))", line)
        if found:
            definitions[found[1].strip().casefold()] = found[2] or found[3]
    links = []
    for number, line in lines:
        for match in re.finditer(r"!?\[[^\]\n]*\]\(", line):
            tail = line[match.end():].lstrip()
            if tail.startswith("<"):
                end = tail.find(">")
                if end >= 0:
                    links.append((number, tail[1:end]))
                continue
            destination, depth, escaped = "", 0, False
            for char in tail:
                if escaped:
                    destination += char
                    escaped = False
                    continue
                if char == "\\":
                    escaped = True
                    continue
                if char == ")" and depth == 0 or char.isspace() and depth == 0:
                    break
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                destination += char
            if destination:
                links.append((number, destination))
        for match in re.finditer(r"!?\[([^\]]+)\]\[([^\]]*)\]", line):
            label = (match[2] or match[1]).strip().casefold()
            links.append((number, definitions.get(label)))
    return links


def anchors(doc):
    result, counts = set(), Counter()
    for _, line in prose_lines(doc["_text"], doc["_header"], False):
        match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if match:
            title = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", match[1])
            # 保留行内代码、转义字符和标识符，只去掉成对的下划线强调标记。
            title = re.sub(
                r"(`+)(.+?)\1|\\([\\`_])|(?<![\w\\])(_{1,3})(?=[^\s_])(.+?)(?<=[^\s_\\])\4(?!\w)",
                lambda match: match[2] if match[1] else match[3] if match[3] else match[5],
                title,
            )
            slug = re.sub(r"[^\w\-\s]", "", title.casefold())
            slug = re.sub(r"\s", "-", slug)
            count = counts[slug]
            counts[slug] += 1
            result.add(slug + ("-" + str(count) if count else ""))
        result.update(re.findall(r'''(?:id|name)=["']([^"']+)["']''', line))
    return result


def check(root, docs):
    documents = load_documents(root, docs)
    by_path = {doc["path"]: doc for doc in documents}
    errors, warnings, skipped = [], [], []
    graph = {doc["path"]: set() for doc in documents}
    files, method, truncated = inventory(root)
    def issue(collection, path, line, code, message):
        collection.append({"path": path, "line": line, "code": code, "message": message})
    indexes = entrypoints(root, docs, documents)
    if not docs.exists():
        issue(errors, relative(root, docs), 0, "docs_missing", "文档目录不存在")
    elif not indexes:
        issue(errors, relative(root, docs), 0, "index_missing", "缺少总索引 index.md 或 README.md（也支持 MDX）")
    if truncated:
        issue(warnings, ".", 0, "scan_truncated", "候选文件超过扫描上限，源码路径关联检查不完整")
    for doc in documents:
        name = doc["path"]
        if "_read_error" in doc:
            issue(errors, name, 0, "read_error", doc["_read_error"])
            continue
        severity = errors if doc["_managed"] else warnings
        for error in doc["metadata_errors"]:
            issue(severity, name, error["line"], "metadata_invalid", error["message"])
        if doc["_managed"]:
            for field in ("description", "status", "paths"):
                if field not in doc["_metadata"] or field != "paths" and not doc["_metadata"][field]:
                    issue(errors, name, 1, "metadata_missing", "缺少元数据字段或字段为空：" + field)
        else:
            issue(warnings, name, 1, "legacy_metadata", "已有文档未采用路径元数据，保留原格式；按源码查询时可能无法找到")
        if doc["status"] in {"implemented", "mixed"}:
            for pattern in doc["paths"]:
                if not any(pattern_regex(pattern).fullmatch(file) for file in files):
                    issue(warnings, name, 1, "scope_unmatched", "路径规则未匹配当前清单中的文件：" + pattern)
        lines = prose_lines(doc["_text"], doc["_header"])
        for number, line in lines:
            if re.search(r"\bTODO\b|\bTBD\b|待填写|待补充|To be filled by", line):
                issue(severity, name, number, "placeholder", "正文包含模板占位，请核实并替换为事实或具体待确认事项")
        for number, target in markdown_links(lines):
            if target is None:
                issue(errors, name, number, "reference_missing", "引用式链接缺少对应的链接定义")
                continue
            try:
                url = urlsplit(target)
            except ValueError:
                issue(errors, name, number, "link_invalid", "链接格式无法解析：" + target)
                continue
            if url.scheme or url.netloc:
                continue
            if url.path.startswith("/"):
                skipped.append({"path": name, "line": number, "target": target, "reason": "文档站根路由未检查"})
                continue
            path = root / name if not url.path else (root / name).parent / unquote(url.path)
            if not inside(root, path):
                issue(errors, name, number, "link_outside", "本地链接指向项目外：" + target)
                continue
            if not path.exists():
                issue(errors, name, number, "link_missing", "本地链接目标不存在：" + target)
                continue
            normalized = relative(root, path.resolve())
            if normalized in by_path:
                graph[name].add(normalized)
                target_doc = by_path[normalized]
                if url.fragment and not target_doc.get("_read_error") and unquote(url.fragment) not in anchors(target_doc):
                    issue(errors, name, number, "anchor_missing", "Markdown 标题或显式锚点不存在：" + target)
    reachable, pending = set(), list(indexes)
    while pending:
        name = pending.pop()
        if name not in reachable:
            reachable.add(name)
            pending.extend(graph.get(name, set()) - reachable)
    for name in sorted(set(by_path) - reachable):
        issue(warnings, name, 0, "unreachable", "无法从总索引通过已识别的 Markdown 链接到达此文档")
    return {
        "command": "check", "root": str(root), "ok": not errors,
        "documents_checked": len(documents), "entrypoints": indexes,
        "inventory_method": method, "errors": errors, "warnings": warnings,
        "skipped": skipped,
        "limitations": ["未检查外部 URL、动态 MDX、Mermaid 语法或业务准确性。", "Markdown 链接与锚点按常见语法检查，文档站扩展语法以原项目工具为准。"],
    }


class ChineseParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "参数错误：" + message + "\n")


def main(argv=None):
    parser = ChineseParser(description="只读扫描项目、查询文档和检查本地引用（Python 标准库）")
    commands = parser.add_subparsers(dest="command", required=True, title="子命令")
    for name, help_text in (("scan", "扫描项目与已有文档"), ("context", "查找相关文档"), ("check", "检查文档一致性")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--root", default=".", help="项目根目录，默认当前目录")
        command.add_argument("--docs", default="docs", help="项目内的文档目录，默认 docs")
        command.add_argument("--json", action="store_true", help="输出 JSON")
        if name == "context":
            command.add_argument("--file", action="append", default=[], help="源码路径，可重复传入")
            command.add_argument("--query", default="", help="按空白分隔的关键词")
            command.add_argument("--limit", type=int, default=12, help="最多返回多少份文档，默认 12")
    args = parser.parse_args(argv)
    try:
        root = Path(args.root).expanduser().resolve()
        if not root.is_dir():
            raise InputError("项目根目录不存在或不是目录：" + str(root))
        docs = project_path(root, args.docs)
        if args.command == "scan":
            result = scan(root, docs)
        elif args.command == "context":
            if args.limit < 1:
                raise InputError("--limit 必须大于 0")
            result = context(root, docs, args.file, args.query, args.limit)
        else:
            result = check(root, docs)
    except (OSError, InputError) as error:
        if args.json:
            print(json.dumps({"command": args.command, "ok": False, "error": str(error)}, ensure_ascii=False))
        else:
            print("执行失败：" + str(error), file=sys.stderr)
        return 2
    if not args.json:
        summaries = {"scan": "项目扫描结果", "context": "相关文档查询结果", "check": "文档检查结果"}
        print(summaries[args.command])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if args.command == "check" and not result["ok"] else 0


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("需要 Python 3.9 及以上版本。")
    sys.exit(main())
