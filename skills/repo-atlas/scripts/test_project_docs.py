#!/usr/bin/env python3
"""通过隔离项目验证 CLI 的实际行为，不依赖第三方包。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("project_docs.py")


def page(title, body="", paths=None, status="implemented"):
    return (
        "---\ndescription: " + json.dumps(title, ensure_ascii=False)
        + "\nstatus: " + status + "\npaths: " + json.dumps(paths or [], ensure_ascii=False)
        + "\n---\n\n# " + title + "\n\n" + body + "\n"
    )


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="项目文档 空格 ")
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, command, *args, code=0, git=False):
        env = os.environ.copy()
        if not git:
            env["PATH"] = ""
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPT), command, "--root", str(self.root), "--json", *args],
            env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def snapshot(self):
        return {
            p.relative_to(self.root).as_posix(): p.read_bytes()
            for p in self.root.rglob("*") if p.is_file() and not p.is_symlink()
        }

    def test_empty_project_without_git_or_node(self):
        result = self.run_cli("scan")
        self.assertEqual(result["inventory"]["method"], "walk")
        self.assertEqual(result["inventory"]["files_count"], 0)
        self.assertFalse(result["changes"]["available"])
        self.assertEqual(result["documents"], [])
        self.assertEqual(self.run_cli("context")["total_matches"], 0)
        failure = self.run_cli("check", code=1)
        self.assertIn("docs_missing", {item["code"] for item in failure["errors"]})
        self.assertEqual(list(self.root.iterdir()), [])

    def test_all_commands_are_read_only_and_do_not_execute_package_scripts(self):
        self.write("package.json", json.dumps({"name": "example", "scripts": {"prepare": "touch executed"}}))
        self.write("src/main.py", "print('example')\n")
        self.write("docs/index.md", page("项目入口", "[运行说明](run.md)"))
        self.write("docs/run.md", page("运行说明", "[入口](../src/main.py#L1)", ["src/**"]))
        before = self.snapshot()
        self.run_cli("scan")
        self.run_cli("context", "--file", "src/main.py")
        self.assertTrue(self.run_cli("check")["ok"])
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.root / "executed").exists())

    def test_monorepo_and_literal_next_route_names(self):
        self.write("package.json", json.dumps({"workspaces": ["packages/*"]}))
        self.write("packages/web/package.json", json.dumps({"name": "web", "dependencies": {"react": "19"}}))
        self.write("packages/service/pyproject.toml", "[project]\nname='service'\n")
        source = "packages/web/app/(public)/[id]/page.tsx"
        self.write(source, "export default function Page() { return null; }\n")
        self.write("docs/index.md", page("入口", "[页面](page.md)"))
        self.write("docs/page.md", page("详情页面", "[源码](<../" + source + ">)", [source]))
        scan = self.run_cli("scan")
        self.assertEqual(len(scan["packages"]), 2)
        self.assertIn("packages/service/pyproject.toml", scan["manifests"])
        found = self.run_cli("context", "--file", source)
        self.assertEqual([item["path"] for item in found["matches"]], ["docs/page.md"])
        self.assertEqual(self.run_cli("context", "--file", source.replace("[id]", "a"))["matches"], [])
        self.assertTrue(self.run_cli("check")["ok"])

    def test_globs_match_zero_or_multiple_directory_segments(self):
        self.write("docs/index.md", page("入口"))
        self.write("docs/main.md", page("程序入口", paths=["src/**/main.py"]))
        for source in ("src/main.py", "src/a/b/main.py"):
            found = self.run_cli("context", "--file", source)
            self.assertEqual(found["matches"][0]["path"], "docs/main.md")

    def test_context_query_limit_and_no_match(self):
        self.write("docs/index.md", page("入口", "[甲](a.md)\n[乙](b.md)"))
        self.write("docs/a.md", page("认证入口"))
        self.write("docs/b.md", page("认证接口"))
        found = self.run_cli("context", "--query", "认证", "--limit", "1")
        self.assertEqual(found["total_matches"], 2)
        self.assertTrue(found["truncated"])
        self.assertEqual(len(found["matches"]), 1)
        self.assertEqual(self.run_cli("context", "--query", "完全无关")["matches"], [])
        self.assertIn("docs/index.md", found["entrypoints"])

    def test_markdown_links_ignore_code_and_comments(self):
        self.write("src/main.py", "pass\n")
        body = (
            "[说明](guide.md#安装-cli)\n[源码][impl]\n\n[impl]: ../src/main.py\n"
            "\n```md\n[代码中的链接](absent.md)\nTODO\n```\n"
            "\n`[行内示例](also-absent.md)`\n"
            "\n<!--\n[隐藏内容](not-here.md)\n-->\n"
        )
        self.write("docs/index.md", page("项目入口", body))
        self.write("docs/guide.md", page("使用说明", "## 安装 `cli`\n\n已有操作说明。"))
        result = self.run_cli("check")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])

    def test_duplicate_and_unicode_heading_anchors(self):
        self.write("docs/index.md", page("入口", "[第二节](guide.md#数据模型-1)"))
        self.write("docs/guide.md", page("指南", "## 数据模型\n\n## 数据模型\n"))
        self.assertTrue(self.run_cli("check")["ok"])
        self.write("docs/index.md", page("入口", "[错误锚点](guide.md#不存在)"))
        result = self.run_cli("check", code=1)
        self.assertIn("anchor_missing", {item["code"] for item in result["errors"]})

    def test_check_reports_link_metadata_and_placeholder_errors(self):
        self.write("docs/index.md", page("入口", "[错误文档](bad.md)"))
        self.write("docs/bad.md", "---\ndescription: 测试\nstatus: wrong\npaths: nope\n---\n# 内容\n[断链](missing.md)\nTODO\n")
        result = self.run_cli("check", code=1)
        codes = {item["code"] for item in result["errors"]}
        self.assertTrue({"metadata_invalid", "link_missing", "placeholder"}.issubset(codes))
        self.assertTrue(all("line" in item and "path" in item for item in result["errors"]))

    def test_existing_docs_and_plans_are_preserved(self):
        self.write("docs/index.md", page("入口", "[旧文档](legacy.md)\n[规划](plan.md)"))
        self.write("docs/legacy.md", "---\ntitle: 旧页面\ndescription: >\n  现有站点的多行介绍\n---\n# 旧页面\n已有说明。\n")
        self.write("docs/plan.md", page("未来接口", "待确认事项：接口权限尚未确定。", ["future/api/**"], "planned"))
        before = self.snapshot()
        result = self.run_cli("check")
        self.assertEqual(before, self.snapshot())
        self.assertNotIn("scope_unmatched", {item["code"] for item in result["warnings"]})
        self.assertIn("legacy_metadata", {item["code"] for item in result["warnings"]})

    def test_scope_unmatched_and_unreachable_docs_are_warnings(self):
        self.write("docs/index.md", page("入口"))
        self.write("docs/old.md", page("旧实现", paths=["removed/**"]))
        result = self.run_cli("check")
        self.assertTrue(result["ok"])
        self.assertEqual({item["code"] for item in result["warnings"]}, {"scope_unmatched", "unreachable"})

    def test_site_routes_are_explicitly_unchecked(self):
        self.write("docs/index.mdx", page("入口", "[站内路由](/guide/start)\n[外部文档](https://example.invalid/docs)"))
        result = self.run_cli("check")
        self.assertEqual(result["skipped"][0]["target"], "/guide/start")
        self.assertTrue(result["limitations"])

    def test_path_boundaries_and_invalid_limit(self):
        self.run_cli("scan", "--docs", "../outside", code=2)
        self.run_cli("context", "--file", "../outside.py", code=2)
        self.run_cli("context", "--limit", "0", code=2)

    def test_normalized_docs_path(self):
        self.write("docs/index.md", page("入口", "[指南](guide.md#内容)"))
        self.write("docs/guide.md", page("指南", "## 内容\n已有说明。"))
        self.assertTrue(self.run_cli("check", "--docs", "docs/../docs")["ok"])

    def test_undefined_reference_links_are_reported(self):
        self.write("docs/index.md", page("入口", "[文档][missing]"))
        result = self.run_cli("check", code=1)
        self.assertIn("reference_missing", {item["code"] for item in result["errors"]})

    def test_invalid_metadata_does_not_silently_route_partial_paths(self):
        self.write("docs/index.md", page("入口", "[说明](bad.md)"))
        self.write("docs/bad.md", "---\ndescription: 错误元数据\nstatus: implemented\npaths:\n  - src/**\n  - ../outside/**\n---\n# 说明\n")
        result = self.run_cli("context", "--file", "src/main.py")
        self.assertEqual(result["matches"], [])
        self.assertTrue(result["incomplete"])
        self.assertEqual(result["metadata_errors"][0]["path"], "docs/bad.md")

    def test_unclosed_routing_header_is_a_check_error(self):
        self.write("docs/index.md", "---\ndescription: 入口\nstatus: implemented\npaths: []\n# 尚未闭合的头部\n")
        result = self.run_cli("check", code=1)
        self.assertIn("metadata_invalid", {item["code"] for item in result["errors"]})

    def test_symlinks_cannot_read_external_files(self):
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "secret.md"
            external.write_text("# 项目外内容\n", encoding="utf-8")
            self.write("docs/index.md", page("入口", "[越界文件](external.md)"))
            (self.root / "docs/external.md").symlink_to(external)
            result = self.run_cli("check", code=1)
            codes = {item["code"] for item in result["errors"]}
            self.assertIn("read_error", codes)
            self.assertIn("link_outside", codes)
            found = self.run_cli("context", "--query", "项目外内容")
            self.assertEqual(found["matches"], [])
            self.assertTrue(found["read_errors"])

    def test_multiline_path_metadata_and_literal_hash(self):
        self.write("src/入口#1.py", "pass\n")
        self.write("docs/index.md", page("入口", "[来源](source.md)"))
        self.write("docs/source.md", "---\ndescription: \"入口说明\"\nstatus: implemented\npaths:\n  - \"src/入口#1.py\"\n---\n# 入口说明\n[源码](../src/入口%231.py)\n")
        self.assertTrue(self.run_cli("check")["ok"])
        found = self.run_cli("context", "--file", "src/入口#1.py")
        self.assertEqual(found["matches"][0]["path"], "docs/source.md")

    @unittest.skipUnless(shutil.which("git"), "当前环境没有 Git")
    def test_subproject_scope_does_not_expand_to_parent_repository(self):
        git = shutil.which("git")
        subprocess.run([git, "init", "-q", str(self.root)], check=True, capture_output=True)
        self.write("package.json", '{"name":"parent"}')
        self.write("sub/package.json", '{"name":"child"}')
        self.write("sub/src/main.py", "pass\n")
        result = self.run_cli("scan", "--root", str(self.root / "sub"), git=True)
        self.assertEqual([item["name"] for item in result["packages"]], ["child"])
        self.assertEqual(result["manifests"], ["package.json"])
        self.assertIn("src/main.py", result["changes"]["files"])
        self.assertNotIn("sub/src/main.py", result["changes"]["files"])

    @unittest.skipUnless(shutil.which("git"), "当前环境没有 Git")
    def test_git_ignore_and_staged_unstaged_untracked_changes(self):
        git = shutil.which("git")
        subprocess.run([git, "init", "-q", str(self.root)], check=True, capture_output=True)
        self.write(".gitignore", "ignored/\n")
        self.write("ignored/package.json", '{"name":"ignored"}')
        original = self.write("src/original.py", "pass\n")
        subprocess.run([git, "-C", str(self.root), "add", "--", "src/original.py"], check=True)
        original.rename(self.root / "src/renamed.py")
        self.write(".env", "NOT_A_REAL_TOKEN=example\n")
        self.write(".env.example", "SETTING=\n")
        result = self.run_cli("scan", git=True)
        self.assertEqual(result["inventory"]["method"], "git")
        self.assertEqual(result["packages"], [])
        self.assertNotIn("ignored", result["inventory"]["top_level"])
        self.assertNotIn(".env", result["inventory"]["top_level"])
        self.assertIn(".env.example", result["inventory"]["top_level"])
        self.assertTrue({"src/original.py", "src/renamed.py"}.issubset(result["changes"]["files"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
