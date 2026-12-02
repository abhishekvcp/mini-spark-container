"""The Spark image build is reproducible and doesn't depend on Maven Central alone."""
import re

import pytest

from conftest import DOCKER_DIR

pytestmark = pytest.mark.static

DOCKERFILE = (DOCKER_DIR / "build" / "delta-pyspark-jupyter-sql.Dockerfile").read_text()
FETCH = (DOCKER_DIR / "build" / "fetch-jars.sh").read_text()
JARS = ["delta-spark_2.12", "delta-storage", "hadoop-aws", "aws-java-sdk-bundle"]


def test_no_remote_add():
    # ADD <url> re-checks the URL on every build (rate-limited by Maven Central)
    bad = [l for l in DOCKERFILE.splitlines() if re.match(r"\s*ADD\s+https?://", l)]
    assert bad == [], f"use a cached RUN download instead of: {bad}"


@pytest.mark.parametrize("jar", JARS)
def test_jar_download_is_checksum_pinned(jar):
    # PASS: each jar is listed for fetch-jars.sh with a 64-hex SHA-256
    assert re.search(rf"\S*/{re.escape(jar)}-\S+\.jar [0-9a-f]{{64}}", DOCKERFILE), \
        f"{jar}: no pinned SHA-256"


def test_jars_fetched_by_the_script():
    assert "COPY fetch-jars.sh" in DOCKERFILE
    assert "| bash /tmp/fetch-jars.sh" in DOCKERFILE


def test_downloads_are_verified():
    assert "sha256sum -c" in FETCH


def test_downloads_have_a_fallback_source():
    # PASS: Maven Central first, Google's mirror of it second
    repos = re.search(r'MAVEN_REPOS="\$\{MAVEN_REPOS:-([^}]*)\}"', FETCH)
    assert repos, "fetch-jars.sh must define default MAVEN_REPOS"
    assert repos.group(1).split() == [
        "https://repo1.maven.org/maven2",
        "https://maven-central.storage-download.googleapis.com/maven2",
    ]
