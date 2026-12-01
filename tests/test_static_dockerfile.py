"""The Spark image build is reproducible and doesn't hit Maven Central on every rebuild."""
import re

import pytest

from conftest import DOCKER_DIR

pytestmark = pytest.mark.static

DOCKERFILE = (DOCKER_DIR / "build" / "delta-pyspark-jupyter-sql.Dockerfile").read_text()
JARS = ["delta-spark_2.12", "delta-storage", "hadoop-aws", "aws-java-sdk-bundle"]


def test_no_remote_add():
    # ADD <url> re-checks the URL on every build (rate-limited by Maven Central)
    bad = [l for l in DOCKERFILE.splitlines() if re.match(r"\s*ADD\s+https?://", l)]
    assert bad == [], f"use a cached RUN download instead of: {bad}"


@pytest.mark.parametrize("jar", JARS)
def test_jar_download_is_checksum_pinned(jar):
    # PASS: the jar is fetched in a RUN step and followed by a 64-hex SHA-256
    assert re.search(rf"fetch \S*/{re.escape(jar)}-\S+\.jar \\\s*\n\s*[0-9a-f]{{64}}", DOCKERFILE), \
        f"{jar}: no pinned SHA-256"


def test_downloads_are_verified():
    assert "sha256sum -c" in DOCKERFILE
