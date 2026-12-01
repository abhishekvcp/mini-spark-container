"""Resource limits are set once, for every notebook, in the image and compose file."""
import re

import pytest

from conftest import DOCKER_DIR, REPO

pytestmark = pytest.mark.static

CONF = (DOCKER_DIR / "build" / "spark-defaults.conf").read_text()


@pytest.mark.parametrize("key,value", [
    ("spark.cores.max", "1"),
    ("spark.executor.cores", "1"),
    ("spark.executor.memory", "1g"),
    ("spark.driver.memory", "1g"),
])
def test_spark_default_limit(key, value):
    assert re.search(rf"^{re.escape(key)}\s+{re.escape(value)}\s*$", CONF, re.M), f"{key} {value} missing"


def test_jupyter_memory_cap():
    text = (DOCKER_DIR / "spark-jupi-compose.yml").read_text()
    assert re.search(r"heavy-jupyter-service:(?:(?!\n  \S).)*\n    mem_limit: 2g", text, re.S)


def test_notebooks_do_not_override_limits():
    for nb in (REPO / "notebooks").glob("*.ipynb"):
        assert "spark.cores.max" not in nb.read_text(), f"{nb.name} overrides spark.cores.max"
