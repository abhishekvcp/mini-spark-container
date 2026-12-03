"""The notebooks are the documented 01/02/03 set, saved clean, each with a purpose header."""
import json

import pytest

from conftest import REPO, tracked_files

pytestmark = pytest.mark.static

EXPECTED = ["01-spark-delta-s3.ipynb", "02-sql-jupysql.ipynb", "03-python-deltalake.ipynb",
            "04-iceberg-table-bucket.ipynb"]


def _notebooks():
    return sorted(p for p in tracked_files() if p.suffix == ".ipynb")


def test_exactly_the_documented_notebooks():
    assert [p.relative_to(REPO).as_posix() for p in _notebooks()] == [f"notebooks/{n}" for n in EXPECTED]


@pytest.mark.parametrize("name", EXPECTED)
def test_saved_without_outputs(name):
    nb = json.loads((REPO / "notebooks" / name).read_text())
    dirty = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"
             and (c.get("outputs") or c.get("execution_count") is not None)]
    assert dirty == [], f"{name}: cells with saved outputs: {dirty}"


@pytest.mark.parametrize("name", EXPECTED)
def test_first_cell_states_purpose(name):
    first = json.loads((REPO / "notebooks" / name).read_text())["cells"][0]
    src = "".join(first["source"])
    assert first["cell_type"] == "markdown"
    assert src.startswith(f"# {name[:2]} ")
    assert "**Purpose:**" in src


def test_readme_lists_every_notebook():
    readme = (REPO / "README.md").read_text()
    missing = [n for n in EXPECTED if n not in readme]
    assert missing == []


def test_no_runtime_jar_downloads():
    # PASS: nothing asks Spark to fetch jars at session start (they're in the image);
    # configure_spark_with_delta_pip / spark.jars.packages download from Maven every time
    offenders = [p.relative_to(REPO).as_posix() for p in tracked_files()
                 if p.suffix in (".ipynb", ".md", ".py") and not p.relative_to(REPO).as_posix().startswith("tests/")
                 and ("configure_spark_with_delta_pip" in p.read_text() or "spark.jars.packages" in p.read_text())]
    assert offenders == [], f"runtime jar downloads in: {offenders}"
