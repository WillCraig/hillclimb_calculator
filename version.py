"""App version, calculated from git (see AGENTS.md "Versioning (hard rule)").

The one checked-in version file is VERSION (MAJOR_MINOR, BASELINE_COMMIT,
STARTING_PATCH). PATCH is calculated, never hand-edited:
PATCH(c) = startingPatch + count(c) - count(B), with count(c) the
first-parent commit count of c. This repo's default branch is `master`.

"Am I on master?" is decided from history, never the branch name: a
checkout is on master when HEAD is on the first-parent chain of
origin/master; otherwise it is a side branch (or PR merge ref) and the
version is the landing version (merge-base count + 1).
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).parent


def _git(args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


def _first_parent_count(commit):
    return int(_git(["rev-list", "--first-parent", "--count", commit]))


def _read_baseline():
    text = (ROOT / "VERSION").read_text()
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return (
        values["MAJOR_MINOR"],
        values["BASELINE_COMMIT"],
        int(values["STARTING_PATCH"]),
    )


def _resolve_main_ref():
    for ref in ("origin/master", "master"):
        try:
            _git(["rev-parse", "--verify", ref])
            return ref
        except Exception:
            continue
    return None


def _is_shallow():
    try:
        return _git(["rev-parse", "--is-shallow-repository"]) == "true"
    except Exception:
        return True


def _on_master_chain(main_ref):
    commit = _git(["rev-parse", "HEAD"])
    chain = _git(["rev-list", "--first-parent", main_ref])
    return commit in chain.splitlines()


def app_version():
    """Calculated version of the current checkout, e.g. "0.1.11".

    Never raises: the app must not crash over a missing git history
    (no origin/master ref, no .git at all, a shallow clone, ...).
    When the version cannot be calculated from git, fall back to
    "MAJOR.MINOR.0+unknown" so the display still shows the checked-in
    line. The Bun --check stays strict and fails loudly instead.
    """
    try:
        major_minor, baseline, starting_patch = _read_baseline()
    except Exception:
        return "unknown"
    fallback = f"{major_minor}.0+unknown"
    try:
        if _is_shallow():
            return fallback
        main_ref = _resolve_main_ref()
        if main_ref is None:
            return fallback
        count_b = _first_parent_count(baseline)
        if _on_master_chain(main_ref):
            count_c = _first_parent_count("HEAD")
        else:
            base = _git(["merge-base", "HEAD", main_ref])
            count_c = _first_parent_count(base) + 1
    except Exception:
        return fallback
    patch = starting_patch + count_c - count_b
    return f"{major_minor}.{patch}"


APP_VERSION = app_version()


if __name__ == "__main__":
    print(APP_VERSION)
