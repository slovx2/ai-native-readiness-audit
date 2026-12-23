#!/usr/bin/env python3
"""Read-only, secret-blind, symlink-safe repository scanner for AI-Native Engineering Readiness.

Outputs strictly anonymized structural engineering metrics (JSON) without reading
secrets, env values, keys, source code bodies, author names, emails, or remote URLs.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "target",
    "out",
    ".next",
    ".nuxt",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".gradle",
    ".idea",
    ".vscode",
    "coverage",
    ".local",
    ".artifacts",
    ".turbo",
    ".cache",
    "playwright-report",
    "test-results",
    "storybook-static",
    "Pods",
    "DerivedData",
}

CODE_EXT_LANG = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".mts": "TypeScript",
    ".cts": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".go": "Go",
    ".rs": "Rust",
    ".cs": "C#",
    ".cpp": "C++",
    ".cc": "C++",
    ".c": "C",
    ".h": "C/C++ Header",
    ".hpp": "C/C++ Header",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".dart": "Dart",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".scala": "Scala",
    ".sh": "Shell",
    ".sql": "SQL",
}

SECRET_NAME_TOKENS = (
    "secret",
    "credential",
    "private_key",
    "id_rsa",
    "id_ed25519",
)

SECRET_EXTENSIONS = {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".kdbx"}

TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs", "e2e", "integration"}

AI_RULE_FILES = {
    "agents.md",
    "claude.md",
    "gemini.md",
    ".cursorrules",
    "copilot-instructions.md",
    ".windsurfrules",
}

LINTER_TYPE_FILES = {
    "tsconfig.json": "TypeScript config",
    ".eslintrc": "ESLint",
    ".eslintrc.js": "ESLint",
    ".eslintrc.cjs": "ESLint",
    ".eslintrc.json": "ESLint",
    ".eslintrc.yml": "ESLint",
    "eslint.config.js": "ESLint Flat",
    "eslint.config.mjs": "ESLint Flat",
    "eslint.config.ts": "ESLint Flat",
    "biome.json": "Biome",
    ".prettierrc": "Prettier",
    ".prettierrc.json": "Prettier",
    "prettier.config.js": "Prettier",
    "ruff.toml": "Ruff",
    ".ruff.toml": "Ruff",
    "mypy.ini": "Mypy",
    ".flake8": "Flake8",
    ".golangci.yml": "golangci-lint",
    ".golangci.yaml": "golangci-lint",
    "checkstyle.xml": "Checkstyle",
    "spotbugs.xml": "SpotBugs",
    ".pre-commit-config.yaml": "pre-commit",
    "sonar-project.properties": "SonarQube",
    "clippy.toml": "Clippy",
    "rustfmt.toml": "rustfmt",
}

TEST_CONFIG_FILES = {
    "pytest.ini": "pytest",
    "conftest.py": "pytest",
    "jest.config.js": "Jest",
    "jest.config.ts": "Jest",
    "jest.config.mjs": "Jest",
    "vitest.config.ts": "Vitest",
    "vitest.config.js": "Vitest",
    "vitest.config.mts": "Vitest",
    "playwright.config.ts": "Playwright",
    "playwright.config.js": "Playwright",
    "cypress.config.ts": "Cypress",
    "cypress.config.js": "Cypress",
    ".coveragerc": "Coverage",
}

ENV_FILES = {
    "dockerfile": "Dockerfile",
    "docker-compose.yml": "Docker Compose",
    "docker-compose.yaml": "Docker Compose",
    "compose.yml": "Docker Compose",
    "compose.yaml": "Docker Compose",
    "makefile": "Makefile",
    "justfile": "Justfile",
    "taskfile.yml": "Taskfile",
    "devcontainer.json": "DevContainer",
    "nix.flake": "Nix",
    "flake.nix": "Nix Flake",
}

CONTRACT_TOKENS = ("openapi", "swagger", "schema.graphql")


def is_secret_like(name: str) -> bool:
    low = name.lower()
    if low.startswith(".env") and not any(
        tok in low for tok in ("example", "sample", "template", "dist")
    ):
        return True
    ext = Path(low).suffix
    if ext in SECRET_EXTENSIONS:
        return True
    return any(tok in low for tok in SECRET_NAME_TOKENS)


def is_test_file(rel_parts: tuple[str, ...], filename: str) -> bool:
    low_name = filename.lower()
    if any(p.lower() in TEST_DIR_NAMES for p in rel_parts[:-1]):
        return True
    if low_name.startswith("test_") or low_name.endswith(
        (
            "_test.go",
            "_test.py",
            "_test.rs",
            ".test.ts",
            ".test.tsx",
            ".test.mts",
            ".test.cts",
            ".test.js",
            ".test.jsx",
            ".test.mjs",
            ".spec.ts",
            ".spec.tsx",
            ".spec.mts",
            ".spec.cts",
            ".spec.js",
            ".spec.jsx",
            ".spec.mjs",
            "test.java",
            "tests.java",
            "test.kt",
        )
    ):
        return True
    return False


def count_lines_safe(path: Path, max_bytes: int = 2_000_000) -> int | None:
    try:
        size = path.stat().st_size
        if size > max_bytes:
            return None
        with path.open("rb") as fh:
            data = fh.read()
        if b"\x00" in data[:4096]:
            return None
        return data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    except OSError:
        return None


def collect_git_hygiene(repo: Path) -> dict[str, Any]:
    if not (repo / ".git").exists():
        return {"is_git_repo": False}

    def run_git(args: list[str]) -> str | None:
        try:
            res = subprocess.run(
                ["git", "-C", str(repo), *args],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if res.returncode != 0:
                return None
            return res.stdout
        except (OSError, subprocess.SubprocessError):
            return None

    result: dict[str, Any] = {"is_git_repo": True}

    # Check worktree count (boolean/count only, never print paths)
    wt_out = run_git(["worktree", "list", "--porcelain"])
    if wt_out is not None:
        wt_count = sum(1 for line in wt_out.splitlines() if line.startswith("worktree "))
        result["active_worktree_count"] = wt_count

    # Analyze recent 50 non-merge commits for hygiene ratios ONLY (zero hashes/authors/messages saved)
    log_out = run_git(["log", "-n", "50", "--no-merges", "--pretty=format:__COMMIT__%s", "--name-only"])
    if log_out:
        commits = [c.strip() for c in log_out.split("__COMMIT__") if c.strip()]
        conventional = 0
        touching_tests = 0
        touching_docs = 0
        files_per_commit: list[int] = []
        prefixes = ("feat", "fix", "docs", "chore", "refactor", "test", "ci", "perf", "build", "style")

        for block in commits:
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if not lines:
                continue
            subject = lines[0].lower()
            changed = lines[1:]
            if any(subject.startswith(p + ":") or subject.startswith(p + "(") for p in prefixes):
                conventional += 1
            files_per_commit.append(len(changed))
            if any(
                is_test_file(tuple(Path(f).parts), Path(f).name)
                for f in changed
            ):
                touching_tests += 1
            if any(f.lower().endswith(".md") for f in changed):
                touching_docs += 1

        total = len(commits)
        if total > 0:
            sorted_counts = sorted(files_per_commit)
            median_files = sorted_counts[len(sorted_counts) // 2] if sorted_counts else 0
            result["recent_commits_sampled"] = total
            result["conventional_commit_ratio"] = round(conventional / total, 2)
            result["commits_touching_tests_ratio"] = round(touching_tests / total, 2)
            result["commits_touching_docs_ratio"] = round(touching_docs / total, 2)
            result["median_files_per_commit"] = median_files

    return result


def scan_repository(repo: Path) -> dict[str, Any]:
    lang_files: Counter[str] = Counter()
    lang_lines: Counter[str] = Counter()
    code_files_total = 0
    test_files_total = 0
    god_files_800 = 0
    god_files_1500 = 0
    max_file_lines = 0
    style_files_ge_1500 = 0
    max_style_file_lines = 0
    symlink_count = 0

    ai_rules: set[str] = set()
    has_skills_dir = False
    linters_and_types: set[str] = set()
    test_frameworks: set[str] = set()
    env_tooling: set[str] = set()
    contract_signals: set[str] = set()
    ci_platforms: set[str] = set()
    ci_workflow_count = 0
    has_pr_template = False
    has_issue_template = False
    has_contributing = False
    has_readme = False
    has_docs_dir = False
    has_adr_dir = False
    has_env_example = False
    has_seed_or_fixtures = False
    has_migrations_dir = False
    has_iac_or_k8s = False
    has_evals_dir = False
    has_package_lock = False
    secret_files_present_unread = 0

    for root, dirs, files in os.walk(repo, followlinks=False):
        root_path = Path(root)
        rel_root = root_path.relative_to(repo)
        rel_parts = rel_root.parts

        # Prune skipped dirs and symlinks safely
        kept_dirs: list[str] = []
        for d in dirs:
            d_path = root_path / d
            if d_path.is_symlink():
                symlink_count += 1
                continue
            d_low = d.lower()
            if d in SKIP_DIRS:
                continue
            kept_dirs.append(d)

            if d_low in ("docs", "dev-docs", "documentation"):
                has_docs_dir = True
            if d_low in ("adr", "adrs", "decisions"):
                has_adr_dir = True
            if d_low in ("skills", ".agents") and (
                d_low == "skills" or (d_path / "skills").is_dir()
            ):
                has_skills_dir = True
            if d_low in ("migrations", "alembic", "flyway", "liquibase", "prisma"):
                has_migrations_dir = True
            if d_low in ("fixtures", "seeds", "seed", "testdata", "mocks", "__mocks__"):
                has_seed_or_fixtures = True
            if d_low in ("helm", "k8s", "kubernetes", "terraform", "pulumi", "cdk"):
                has_iac_or_k8s = True
            if d_low in ("evals", "evaluations", "benchmarks"):
                has_evals_dir = True
            if d_low == "issue_template":
                has_issue_template = True
        dirs[:] = kept_dirs

        for fname in files:
            fpath = root_path / fname
            if fpath.is_symlink():
                symlink_count += 1
                continue

            low = fname.lower()
            rel_file_parts = (*rel_parts, fname)
            rel_posix = "/".join(rel_file_parts).lower()

            # Secret-blind gate: never read secret files
            if is_secret_like(fname):
                secret_files_present_unread += 1
                continue

            if low.startswith(".env") and any(
                tok in low for tok in ("example", "sample", "template")
            ):
                has_env_example = True

            if low in AI_RULE_FILES:
                ai_rules.add(fname)
            if low == "skill.md":
                has_skills_dir = True
            if low == "readme.md" and len(rel_parts) == 0:
                has_readme = True
            if low == "contributing.md":
                has_contributing = True
            if "pull_request_template" in low or "merge_request_templates" in rel_posix:
                has_pr_template = True
            if "issue_template" in rel_posix:
                has_issue_template = True

            if low in LINTER_TYPE_FILES:
                linters_and_types.add(LINTER_TYPE_FILES[low])
            if low in TEST_CONFIG_FILES:
                test_frameworks.add(TEST_CONFIG_FILES[low])
            if low in ENV_FILES:
                env_tooling.add(ENV_FILES[low])

            if low in (
                "package-lock.json",
                "pnpm-lock.yaml",
                "yarn.lock",
                "poetry.lock",
                "uv.lock",
                "cargo.lock",
                "go.sum",
                "gradle.lockfile",
            ):
                has_package_lock = True

            # CI detection
            if ".github/workflows/" in rel_posix and low.endswith((".yml", ".yaml")):
                ci_platforms.add("GitHub Actions")
                ci_workflow_count += 1
            elif low == ".gitlab-ci.yml":
                ci_platforms.add("GitLab CI")
                ci_workflow_count += 1
            elif low == "jenkinsfile":
                ci_platforms.add("Jenkins")
                ci_workflow_count += 1
            elif low in ("azure-pipelines.yml", ".circleci/config.yml", "bitbucket-pipelines.yml"):
                ci_platforms.add(fname)
                ci_workflow_count += 1

            # Contract / Schema detection
            if low.endswith(".proto"):
                contract_signals.add("Protobuf")
            elif low.endswith((".graphql", ".gql")):
                contract_signals.add("GraphQL")
            elif any(tok in low for tok in CONTRACT_TOKENS) and low.endswith(
                (".yml", ".yaml", ".json")
            ):
                contract_signals.add("OpenAPI/Swagger")
            elif low == "schema.prisma":
                contract_signals.add("Prisma Schema")

            # Code & large stylesheet size stats (never store filenames or contents)
            ext = Path(low).suffix
            if ext in (".css", ".scss", ".less"):
                slc = count_lines_safe(fpath)
                if slc is not None:
                    if slc > max_style_file_lines:
                        max_style_file_lines = slc
                    if slc >= 1500:
                        style_files_ge_1500 += 1
            elif ext in CODE_EXT_LANG:
                lang = CODE_EXT_LANG[ext]
                lang_files[lang] += 1
                code_files_total += 1
                if is_test_file(rel_file_parts, fname):
                    test_files_total += 1
                else:
                    lc = count_lines_safe(fpath)
                    if lc is not None:
                        lang_lines[lang] += lc
                        if lc > max_file_lines:
                            max_file_lines = lc
                        if lc >= 800:
                            god_files_800 += 1
                        if lc >= 1500:
                            god_files_1500 += 1

    # Top languages summary
    top_langs = [
        {"language": lang, "files": cnt, "non_test_lines": lang_lines.get(lang, 0)}
        for lang, cnt in lang_files.most_common(8)
    ]

    non_test_code = max(code_files_total - test_files_total, 0)
    test_ratio = round(test_files_total / code_files_total, 3) if code_files_total else 0.0

    blind_spots: list[str] = []
    if ci_workflow_count == 0:
        blind_spots.append(
            "ci_not_found_in_repo: confirm with engineers whether external CI exists (e.g. Jenkins/Yunxiao) and whether build status/logs can be exposed to AI."
        )
    if not has_iac_or_k8s and not has_migrations_dir:
        blind_spots.append(
            "ops_and_deploy_not_found_in_repo: confirm external deployment, rollback, monitoring, and whether read-only log/status access can be exposed to AI."
        )
    if not env_tooling:
        blind_spots.append(
            "local_env_scripts_not_found_in_repo: confirm how engineers bootstrap local dev environments and external dependencies."
        )

    return {
        "schema_version": "1.0",
        "privacy_note": "Anonymized structural metrics only. Zero secrets, source code, repo names, URLs, or author identities included.",
        "overview": {
            "total_code_files": code_files_total,
            "non_test_code_files": non_test_code,
            "test_files": test_files_total,
            "test_file_ratio": test_ratio,
            "symlinks_skipped": symlink_count,
            "secret_like_files_detected_unread": secret_files_present_unread,
            "languages": top_langs,
        },
        "dimension_signals": {
            "d1_context_and_contracts": {
                "has_root_readme": has_readme,
                "has_contributing": has_contributing,
                "has_docs_dir": has_docs_dir,
                "has_adr_dir": has_adr_dir,
                "ai_rule_files_detected": sorted(ai_rules),
                "has_reusable_skills_dir": has_skills_dir,
                "contract_schemas": sorted(contract_signals),
            },
            "d2_modularity_and_static_guardrails": {
                "non_test_files_ge_800_lines": god_files_800,
                "non_test_files_ge_1500_lines": god_files_1500,
                "max_non_test_file_lines": max_file_lines,
                "style_files_ge_1500_lines": style_files_ge_1500,
                "max_style_file_lines": max_style_file_lines,
                "linters_and_typecheckers": sorted(linters_and_types),
            },
            "d3_reproducible_env_and_isolation": {
                "env_tooling": sorted(env_tooling),
                "has_env_example": has_env_example,
                "has_dependency_lockfile": has_package_lock,
                "has_seed_or_fixtures": has_seed_or_fixtures,
            },
            "d4_automated_verification": {
                "test_frameworks_detected": sorted(test_frameworks),
                "test_files": test_files_total,
                "test_file_ratio": test_ratio,
                "ci_platforms": sorted(ci_platforms),
                "ci_workflow_count": ci_workflow_count,
            },
            "d5_delivery_and_evidence": {
                "has_pr_template": has_pr_template,
                "has_issue_template": has_issue_template,
                "has_contributing": has_contributing,
            },
            "d6_release_ops_and_safety": {
                "ci_platforms": sorted(ci_platforms),
                "has_migrations_dir": has_migrations_dir,
                "has_iac_or_k8s": has_iac_or_k8s,
            },
            "ext_ai_optional": {
                "has_evals_dir": has_evals_dir,
            },
        },
        "external_blind_spots_to_confirm": blind_spots,
        "git_hygiene": collect_git_hygiene(repo),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only, anonymized AI-Native Engineering Readiness repo scanner."
    )
    parser.add_argument("--repo", default=".", help="Path to target repository (read-only).")
    parser.add_argument("--out", default="", help="Optional output JSON path.")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"Error: repository directory not found: {repo}", file=sys.stderr)
        return 1

    metrics = scan_repository(repo)
    payload = json.dumps(metrics, ensure_ascii=False, indent=2)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
        print(f"Wrote anonymized metrics to {out_path}")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
