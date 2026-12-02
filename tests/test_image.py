"""The Spark/Jupyter image has a working, pinned Python data stack."""
import pytest

from conftest import JUPYTER, docker_exec

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("stack")]


def _version(pkg):
    return docker_exec(JUPYTER, "python", "-c",
                       f"import importlib.metadata as m; print(m.version('{pkg}'))").stdout.strip()


@pytest.mark.parametrize("pkg,expected", [
    ("pyarrow", "17.0.0"),
    ("deltalake", "0.25.5"),
    ("delta-spark", "3.2.0"),
    ("pyiceberg", "0.11.1"),
    ("boto3", "1.44.3"),
])
def test_pinned_package_versions(pkg, expected):
    assert _version(pkg) == expected


def test_numpy_is_1x():
    # pyarrow 17 supports NumPy 1.x; the base image ships NumPy 1.24
    assert _version("numpy").startswith("1.")


def test_python_data_stack_imports():
    # PASS: the imports that failed before the pin (pyarrow needed NumPy 2) now work
    out = docker_exec(JUPYTER, "python", "-c",
                      "import numpy, pyarrow, pandas, deltalake, pyiceberg.catalog.rest, boto3; "
                      "import pyarrow as pa; print(pa.table({'x':[1,2]}).num_rows)").stdout.strip()
    assert out == "2"
