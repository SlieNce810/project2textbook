"""Small optional helpers for project-to-textbook. Requires Python 3.9+."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


RECORDS = {
    "DECISIONS.md": "工程决策",
    "DEBUGGING.md": "调试记录",
    "TECHNIQUES.md": "技术与语言特性",
    "EXPERIMENTS.md": "实验验证",
}
ASSETS = Path(__file__).resolve().parent.parent / "assets"


def inside(root, path):
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"路径超出项目目录 — {path}")
    return resolved


def init(root, agents):
    folder = inside(root, "docs/engineering")
    paths = [folder / name for name in RECORDS]
    if agents:
        paths.append(root / "AGENTS.md")
    for path in paths:
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"请手动检查非普通文件 — {path}")

    if agents:
        template = (ASSETS / "engineering-instructions.md").read_text(encoding="utf-8")
        marker = template.splitlines()[0]
        rules = root / "AGENTS.md"
        original = rules.read_bytes() if rules.exists() else b""
        installed = marker in original.decode("utf-8-sig").splitlines()

    folder.mkdir(parents=True, exist_ok=True)
    for name, title in RECORDS.items():
        path = folder / name
        if not path.exists():
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(f"# {title}\n")
            print(f"新增 {path.relative_to(root)}")

    if agents and not installed:
        newline = b"\r\n" if b"\r\n" in original else b"\n"
        gap = b"" if not original else newline if original.endswith(b"\n") else newline * 2
        block = template.strip().encode("utf-8").replace(b"\n", newline)
        with rules.open("ab") as stream:
            stream.write(gap + block + newline)
        print("写入 AGENTS.md 工程学习记录规则")


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, check=False
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", "replace").strip() or "Git 命令失败")
    return result.stdout.decode("utf-8", "surrogateescape")


def history(root, base, head):
    """List every commit reachable from head but not base, including merged branches."""
    left, right = map(int, git(
        root, "rev-list", "--left-right", "--count", f"{base}...{head}", "--"
    ).split())
    # Do not filter the walk by path. --relative limits paths, preserving merge
    # commits, empty commits and changes outside a selected subdirectory.
    log = git(
        root, "log", "--reverse", "--topo-order", "--no-color", "--no-show-signature",
        "--no-notes", "--format=%x00%H %P", "--diff-merges=first-parent", "--relative",
        "--name-only", "-z", "--no-renames", "--no-ext-diff", "--no-textconv",
        f"{base}..{head}", "--",
    )
    commits = []
    # Git terminates names with NUL. An extra NUL before each header separates
    # records without treating spaces, tabs or newlines in filenames as delimiters.
    for record in log.removeprefix("\0").split("\0\0"):
        if not record:
            continue
        header, _, files = record.partition("\0")
        commit, *parents = header.split()
        paths = list(filter(None, files.removeprefix("\n").split("\0")))
        commits.append({"commit": commit, "parents": parents, "paths": paths})
    if len(commits) != right:
        raise ValueError(f"提交清单不完整，预计 {right} 条，读取到 {len(commits)} 条")
    return {
        "shallow": git(root, "rev-parse", "--is-shallow-repository").strip() == "true",
        "base_only_count": left,
        "commit_count": right,
        "commits": commits,
    }


def changes(root, since, include_history=False):
    def commit(ref):
        return git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()

    def names(*args):
        return sorted(filter(None, git(root, *args, "--", ".").split("\0")))

    base, head = commit(since), commit("HEAD")
    diff = ("diff", "--name-only", "-z", "--relative", "--no-renames",
            "--no-ext-diff", "--no-textconv")
    staged = names(*diff, "--cached", head)
    unstaged = names(*diff)
    report = {
        "base": base,
        "head": head,
        "base_to_worktree": names(*diff, base),
        "staged": staged,
        "unstaged": unstaged,
        "untracked": names("ls-files", "-z", "--others", "--exclude-standard"),
    }
    if include_history:
        report["base_to_head"] = names(*diff, base, head)
        report.update(history(root, base, head))
    print(json.dumps(report, ensure_ascii=False, indent=2))


# A deliberately small subset of Markdown, matching the skill's citation format.
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE = re.compile(r"(`+).*?\1|\]\((?:<([^>]+)>|([^\s)]+))\)")


def links(markdown):
    fence = None
    for number, line in enumerate(markdown.splitlines(), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        for match in INLINE.finditer(line):
            if not match[1]:
                yield number, match[2] or match[3]


def validate_link(root, source, url, sizes):
    target = urlsplit(url)
    if target.scheme or target.netloc or not target.path:
        return
    path = inside(root, source.parent / unquote(target.path))
    if not path.exists():
        raise ValueError("找不到文件或目录")
    lines = re.fullmatch(r"L(\d+)(?:-L(\d+))?", target.fragment)
    if lines:
        if path not in sizes:
            with path.open("rb") as stream:
                sizes[path] = sum(1 for _ in stream)
        start, end = int(lines[1]), int(lines[2] or lines[1])
        if not 1 <= start <= end <= sizes[path]:
            raise ValueError(f"行号无效，文件共 {sizes[path]} 行")


def check(root, book):
    directory = inside(root, book)
    if not inside(root, directory / "README.md").is_file():
        raise ValueError(f"缺少教材入口 — {directory / 'README.md'}")
    errors, sizes = 0, {}
    documents = sorted(directory.rglob("*.md"))
    for path in documents:
        source = inside(root, path)
        for line, url in links(source.read_text(encoding="utf-8-sig")):
            try:
                validate_link(root, source, url, sizes)
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"{path.relative_to(root)}:{line} — {url} — {exc}", file=sys.stderr)
                errors += 1
    print(f"检查了 {len(documents)} 个 Markdown 文件，发现 {errors} 个链接问题")
    return int(errors > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("init", help="补齐工程学习记录")
    setup.add_argument("--agents", action="store_true", help="同时追加项目 AGENTS.md 规则")
    delta = commands.add_parser("changes", help="列出 Git 基线到工作树的候选变更")
    delta.add_argument("--since", required=True, help="上次教材的源码提交")
    delta.add_argument("--history", action="store_true", help="逐提交列出文件，区分 HEAD 与工作树")
    audit = commands.add_parser("check", help="检查教材入口、相对链接及源码行号范围")
    audit.add_argument("--book", default="docs/learning", help="相对项目根目录的教材目录")
    for command in (setup, delta, audit):
        command.add_argument("--root", type=Path, default=Path.cwd(), help="项目根目录")
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError(f"项目路径必须是目录 — {root}")
        if args.command == "init":
            init(root, args.agents)
        elif args.command == "changes":
            changes(root, args.since, args.history)
        else:
            return check(root, args.book)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
