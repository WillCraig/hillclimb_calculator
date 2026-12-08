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


def _on_master_chain():
    commit = _git(["rev-parse", "HEAD"])
    main_ref = None
    for ref in ("origin/master", "master"):
        try:
            _git(["rev-parse", "--verify", ref])
            main_ref = ref
            break
        except subprocess.CalledProcessError:
            continue
    if main_ref is None:
        return False
    chain = _git(["rev-list", "--first-parent", main_ref])
    return commit in chain.splitlines()


def app_version():
    """Calculated version of the current checkout, e.g. "0.1.11"."""
    major_minor, baseline, starting_patch = _read_baseline()
    count_b = _first_parent_count(baseline)
    if _on_master_chain():
        count_c = _first_parent_count("HEAD")
    else:
        base = _git(["merge-base", "HEAD", "origin/master"])
        count_c = _first_parent_count(base) + 1
    patch = starting_patch + count_c - count_b
    return f"{major_minor}.{patch}"


try:
    APP_VERSION = app_version()
except Exception:
    # Streamlit Cloud and other hosts may run without git; never crash
    # the app over a missing git checkout.
    APP_VERSION = "unknown"


if __name__ == "__main__":
    print(APP_VERSION)
