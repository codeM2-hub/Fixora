"""Tool: Apply unified diff patches and write test files to local repo.
Uses 'git apply' for cross-platform compatibility (works on Windows via Git for Windows).
Also handles branch creation, commit, push, and test file writing.
Updated: 2026-04-01
"""
import logging
import os
import subprocess
import difflib
from pathlib import Path

logger = logging.getLogger("fixora.tools.code_applicator")


def normalize_unified_diff(repo_path: str, patch_diff: str) -> str:
    """Rebuild a standard unified diff when an LLM omits hunk line numbers.

    The fallback accepts only exact, unique old-line matches in files beneath
    repo_path. If the model's context is ambiguous or doesn't match, it returns
    an empty string and leaves the checkout untouched.
    """
    lines = patch_diff.splitlines()
    file_sections: list[tuple[str, list[list[str]]]] = []
    current_path = None
    current_hunk: list[str] = []
    hunks: list[list[str]] = []

    def finish_file():
        nonlocal current_path, current_hunk, hunks
        if current_hunk:
            hunks.append(current_hunk)
        if current_path and hunks:
            file_sections.append((current_path, hunks))
        current_path, current_hunk, hunks = None, [], []

    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("--- a/") and index + 1 < len(lines) and lines[index + 1].startswith("+++ b/"):
            finish_file()
            current_path = lines[index + 1][6:].split("\t", 1)[0]
            index += 2
            continue
        if current_path and line.startswith("@@"):
            if current_hunk:
                hunks.append(current_hunk)
            current_hunk = []
            index += 1
            continue
        if current_path and current_hunk is not None:
            if line.startswith("\\ No newline at end of file"):
                index += 1
                continue
            if line.startswith((" ", "+", "-")):
                current_hunk.append(line)
        index += 1
    finish_file()

    if not file_sections:
        return ""

    repo_root = Path(repo_path).resolve()
    normalized_parts: list[str] = []
    for relative_path, hunks in file_sections:
        target = (repo_root / relative_path).resolve()
        if not target.is_relative_to(repo_root) or not target.is_file():
            return ""

        original = target.read_text(encoding="utf-8")
        original_lines = original.splitlines()
        updated_lines = list(original_lines)

        for hunk in hunks:
            old_lines = [line[1:] for line in hunk if line.startswith((" ", "-"))]
            new_lines = [line[1:] for line in hunk if line.startswith((" ", "+"))]
            if not old_lines:
                return ""

            matches = [
                start for start in range(len(updated_lines) - len(old_lines) + 1)
                if updated_lines[start:start + len(old_lines)] == old_lines
            ]
            if len(matches) != 1:
                return ""
            start = matches[0]
            updated_lines[start:start + len(old_lines)] = new_lines

        updated = "\n".join(updated_lines)
        if original.endswith("\n"):
            updated += "\n"
        normalized_parts.extend(difflib.unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f"a/{relative_path}",
            tofile=f"b/{relative_path}",
        ))

    return "".join(normalized_parts)


def apply_patch(repo_path: str, patch_diff: str) -> bool:
    """
    Apply a unified diff patch to the local repo using the `patch` CLI (Unix)
    or `git apply` (cross-platform).

    Returns True if successfully applied, False otherwise.
    """
    patch_file = Path(repo_path) / ".fixora_patch.diff"
    try:
        patch_file.write_text(patch_diff, encoding="utf-8")

        # Try `git apply` first (works on Windows too via Git for Windows)
        result = subprocess.run(
            ["git", "apply", "--check", str(patch_file)],
            cwd=repo_path,
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            # Dry-run passed — actually apply
            subprocess.run(
                ["git", "apply", str(patch_file)],
                cwd=repo_path,
                check=True,
                capture_output=True,
            )
            logger.info("[code_applicator] Patch applied via git apply.")
            return True
        else:
            logger.warning(f"[code_applicator] git apply --check failed:\n{result.stderr}")
            return False

    except subprocess.CalledProcessError as exc:
        logger.error(f"[code_applicator] Patch application failed: {exc.stderr}")
        return False
    except Exception as exc:
        logger.error(f"[code_applicator] Unexpected error: {exc}")
        return False
    finally:
        if patch_file.exists():
            patch_file.unlink()


def commit_patch(repo_path: str, issue_number: int, branch_name: str) -> bool:
    """
    Commit the applied patch on a new branch and push to origin.
    Returns True on success.
    """
    try:
        cmds = [
            ["git", "checkout", "-b", branch_name],
            ["git", "add", "-A"],
            ["git", "commit", "-m", f"fix: automated patch for issue #{issue_number} [Fixora]"],
            ["git", "push", "origin", branch_name],
        ]
        for cmd in cmds:
            subprocess.run(cmd, cwd=repo_path, check=True, capture_output=True, text=True)
        logger.info(f"[code_applicator] Committed and pushed branch: {branch_name}")
        return True
    except subprocess.CalledProcessError as exc:
        logger.error(f"[code_applicator] Git commit/push failed: {exc.stderr}")
        return False


def write_test_file(repo_path: str, issue_number: int, test_code: str) -> str:
    """
    Write the generated pytest file to the repo under tests/fixora/.
    Returns the absolute path of the written file.
    """
    test_dir = Path(repo_path) / "tests" / "fixora"
    test_dir.mkdir(parents=True, exist_ok=True)
    test_path = test_dir / f"test_issue_{issue_number}.py"
    test_path.write_text(test_code, encoding="utf-8")
    logger.info(f"[code_applicator] Test file written: {test_path}")
    return str(test_path)
