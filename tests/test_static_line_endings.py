"""Unix line endings everywhere, so a Windows (WSL2) checkout runs the same as the Mac."""
import pytest

from conftest import REPO, run

pytestmark = pytest.mark.static

KEY_FILES = [
    "docker/management_scripts/start_all.sh",
    "docker/build/fetch-jars.sh",
    "docker/build/spark-defaults.conf",
    "docker/build/delta-pyspark-jupyter-sql.Dockerfile",
    "tests/run_tests.sh",
]


def test_gitattributes_forces_lf():
    rules = [l.split() for l in (REPO / ".gitattributes").read_text().splitlines()
             if l.strip() and not l.startswith("#")]
    assert ["*", "text=auto", "eol=lf"] in rules


@pytest.mark.parametrize("path", KEY_FILES)
def test_key_file_checks_out_with_lf(path):
    # PASS: Git resolves eol=lf for the file, whatever the OS
    out = run(["git", "-C", str(REPO), "check-attr", "eol", "--", path]).stdout
    assert out.strip().endswith("eol: lf"), out


def test_no_crlf_committed():
    # PASS: no tracked text file is stored with Windows line endings
    out = run(["git", "-C", str(REPO), "ls-files", "--eol"]).stdout
    crlf = [l.split("\t")[-1] for l in out.splitlines() if "i/crlf" in l or "i/mixed" in l]
    assert crlf == [], f"files committed with CRLF: {crlf}"
