"""Storage is RustFS on its own network project; every image is pinned."""
import re

import pytest

from conftest import DOCKER_DIR, REPO

pytestmark = pytest.mark.static

IMAGE_FILES = sorted(DOCKER_DIR.glob("*compose*.yml")) + sorted(DOCKER_DIR.glob("build/*Dockerfile"))


def _images():
    found = []
    for f in IMAGE_FILES:
        for line in f.read_text().splitlines():
            m = re.match(r"\s*(?:image:|FROM)\s+(\S+)", line)
            if m:
                found.append((f.name, m.group(1)))
    return found


def test_every_image_is_pinned():
    # PASS: every image has an explicit version tag, never "latest" or no tag
    bad = [(f, img) for f, img in _images()
           if ":" not in img.split("/")[-1] or img.endswith(":latest")]
    assert bad == [], f"unpinned images: {bad}"


def test_no_minio_images():
    bad = [(f, img) for f, img in _images() if "minio" in img.lower()]
    assert bad == [], f"MinIO images still used: {bad}"


def _config_lines(path):
    """Lines that configure something: comments are allowed to mention history."""
    return [l for l in path.read_text(errors="ignore").splitlines() if not l.strip().startswith("#")]


def test_no_minio_in_docker_config():
    # start_all.sh may mention minio-storage only to remove that old container
    offenders = [p.relative_to(REPO).as_posix() for p in DOCKER_DIR.rglob("*")
                 if p.is_file() and p.name != "start_all.sh"
                 and any("minio" in l.lower() for l in _config_lines(p))]
    assert offenders == [], f"files under docker/ still mention MinIO: {offenders}"


def test_network_compose_owns_data_exchange():
    text = (DOCKER_DIR / "network-compose.yml").read_text()
    assert "name: lakehouse-network" in text
    assert "name: data-exchange" in text


@pytest.mark.parametrize("compose", ["storage-compose.yml", "spark-jupi-compose.yml"])
def test_tiers_use_external_network(compose):
    text = (DOCKER_DIR / compose).read_text()
    assert re.search(r"data-exchange:\s*\n\s*external: true", text), f"{compose} must join data-exchange as external"


def test_spark_points_at_s3_storage():
    conf = (DOCKER_DIR / "build" / "spark-defaults.conf").read_text()
    assert re.search(r"^spark\.hadoop\.fs\.s3a\.endpoint\s+http://s3-storage:9000\s*$", conf, re.M)
