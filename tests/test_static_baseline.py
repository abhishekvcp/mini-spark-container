"""Baseline static checks: everything that is merged must at least parse."""
import json
import shutil

import pytest

from conftest import DOCKER_DIR, REPO, SCRIPTS, run, tracked_files

pytestmark = pytest.mark.static

COMPOSE_FILES = sorted(p for p in DOCKER_DIR.glob("*compose*.yml"))
SHELL_SCRIPTS = (sorted(p for p in SCRIPTS.glob("*.sh")) + sorted(REPO.glob("tests/*.sh"))
                 + sorted(DOCKER_DIR.glob("build/*.sh")))
NOTEBOOKS = sorted(p for p in tracked_files() if p.suffix == ".ipynb")


def test_compose_files_exist():
    assert COMPOSE_FILES, "no docker/*compose*.yml files found"


@pytest.mark.parametrize("compose", COMPOSE_FILES, ids=lambda p: p.name)
def test_compose_file_is_valid(compose):
    # PASS: `docker compose config` accepts the file (syntax + schema)
    run(["docker", "compose", "-f", str(compose), "config", "-q"], cwd=DOCKER_DIR)


@pytest.mark.parametrize("script", SHELL_SCRIPTS, ids=lambda p: p.name)
def test_shell_script_syntax(script):
    # PASS: bash can parse the script
    run(["bash", "-n", str(script)])


@pytest.mark.parametrize("script", SHELL_SCRIPTS, ids=lambda p: p.name)
def test_shellcheck_has_no_errors(script):
    # PASS: shellcheck reports no error-level findings (warnings are allowed)
    args = ["-s", "bash", "--severity=error"]
    if shutil.which("shellcheck"):
        cmd = ["shellcheck", *args, str(script)]
    else:  # use the pinned container image instead of a local install
        cmd = ["docker", "run", "--rm", "-v", f"{script.parent}:/mnt:ro", "-w", "/mnt",
               "koalaman/shellcheck:v0.10.0", *args, script.name]
    run(cmd)


@pytest.mark.parametrize("nb", NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_is_valid_json(nb):
    # PASS: valid JSON in notebook format 4
    data = json.loads(nb.read_text())
    assert data.get("nbformat") == 4
    assert isinstance(data.get("cells"), list)
