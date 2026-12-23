#!/usr/bin/env python3
"""Verify that generated Markdown/HTML audit reports contain no accidental leaks.

Checks static PII/secret/URL/IP/commit-hash patterns and optional dynamic terms
derived locally from --repo (repo directory name, git remote tokens, recent git authors).
Never prints secret values; only reports matched rule categories and line numbers.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

STATIC_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email_address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("ipv4_address", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("url_or_git_remote", re.compile(r"(?:https?://|ssh://|git@)[^\s\"'<>]+", re.IGNORECASE)),
    ("private_key_header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("api_token_signature", re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})\b")),
    ("full_commit_hash", re.compile(r"\b[0-9a-f]{40}\b")),
    ("unix_or_mac_home_path", re.compile(r"(?:/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|C:\\Users\\[A-Za-z0-9._-]+)")),
]

# Allowed harmless strings (e.g., XML/SVG namespaces or standard schema URLs if any)
ALLOWED_SUBSTRINGS = (
    "http://www.w3.org/2000/svg",
)


def extract_dynamic_terms(repo: Path) -> list[tuple[str, str]]:
    """Collect sensitive repo-specific identifiers in memory for leak detection only."""
    terms: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(category: str, raw: str) -> None:
        val = raw.strip()
        if len(val) < 4:
            return
        low = val.lower()
        if low in seen or low in ("main", "master", "origin", "github.com", "gitlab.com", "root", "admin", "localhost"):
            return
        seen.add(low)
        terms.append((category, val))

    add("repo_dir_name", repo.name)

    if (repo / ".git").exists():
        try:
            rem = subprocess.run(
                ["git", "-C", str(repo), "remote", "-v"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if rem.returncode == 0:
                for line in rem.stdout.splitlines():
                    parts = line.split()
                    if len(parts) >= 2:
                        url = parts[1]
                        add("git_remote_url", url)
                        cleaned = re.sub(r"^(?:https?://|ssh://|git@)", "", url)
                        cleaned = cleaned.replace(":", "/").removesuffix(".git")
                        for seg in cleaned.split("/"):
                            if seg and seg not in ("github.com", "gitlab.com", "bitbucket.org"):
                                add("git_remote_segment", seg)
        except (OSError, subprocess.SubprocessError):
            pass

        try:
            auth = subprocess.run(
                ["git", "-C", str(repo), "log", "-n", "30", "--format=%an%n%ae"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if auth.returncode == 0:
                for line in auth.stdout.splitlines():
                    add("git_author_identity", line)
        except (OSError, subprocess.SubprocessError):
            pass

    return terms


def audit_file(path: Path, dynamic_terms: list[tuple[str, str]]) -> list[str]:
    findings: list[str] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    for lineno, line in enumerate(lines, start=1):
        for rule, pat in STATIC_PATTERNS:
            for match in pat.finditer(line):
                val = match.group(0)
                if any(allowed in val for allowed in ALLOWED_SUBSTRINGS):
                    continue
                findings.append(f"{path.name}:L{lineno} matched static rule [{rule}]")
                break

        low_line = line.lower()
        for cat, term in dynamic_terms:
            if term.lower() in low_line:
                findings.append(
                    f"{path.name}:L{lineno} matched repo-derived sensitive term [{cat}] (value suppressed)"
                )

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Check generated readiness reports for accidental sensitive leaks.")
    parser.add_argument("--repo", default="", help="Optional target repo path to check against repo-specific names/authors.")
    parser.add_argument("files", nargs="+", help="Report files (.md / .html) to inspect.")
    args = parser.parse_args()

    dynamic_terms: list[tuple[str, str]] = []
    if args.repo:
        repo_path = Path(args.repo).resolve()
        if repo_path.is_dir():
            dynamic_terms = extract_dynamic_terms(repo_path)

    all_findings: list[str] = []
    for f in args.files:
        p = Path(f)
        if not p.is_file():
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 2
        all_findings.extend(audit_file(p, dynamic_terms))

    if all_findings:
        print(f"REDACTION CHECK FAILED ({len(all_findings)} potential issue(s)):")
        for item in all_findings[:50]:
            print("  -", item)
        return 1

    print(f"REDACTION CHECK PASSED ({len(args.files)} file(s) clean).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
