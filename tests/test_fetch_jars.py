"""fetch-jars.sh falls back to the next source, and never accepts a file with the wrong checksum.

Runs the script in the pinned aws-cli image (it has bash, curl and sha256sum) on one
small jar, so no Spark image build is needed.
"""
import pytest

from conftest import AWS_CLI_IMAGE, DOCKER_DIR, run

pytestmark = pytest.mark.integration

SCRIPT = DOCKER_DIR / "build" / "fetch-jars.sh"
JAR = "io/delta/delta-storage/3.2.0/delta-storage-3.2.0.jar"
GOOD_SHA = "58aab63eba7736fea9e03eafb0dde6704a34a70f570c1a69ab8e4012c25a95d4"
UNREACHABLE = "http://127.0.0.1:9/maven2"  # nothing listens on port 9: connection refused at once


def fetch(line, repos=None):
    cmd = ["docker", "run", "--rm", "-i", "-v", f"{SCRIPT}:/fetch.sh:ro", "--tmpfs", "/w", "-w", "/w"]
    if repos:
        cmd += ["-e", f"MAVEN_REPOS={repos}"]
    cmd += ["--entrypoint", "bash", AWS_CLI_IMAGE, "-c", "bash /fetch.sh && ls"]
    return run(cmd, check=False, input=line + "\n", timeout=300)


def test_falls_back_when_first_source_fails():
    # PASS: first source unreachable, file comes from the second and is kept
    res = fetch(f"{JAR} {GOOD_SHA}",
                repos=f"{UNREACHABLE} https://maven-central.storage-download.googleapis.com/maven2")
    assert res.returncode == 0, res.stderr
    assert "trying the next source" in res.stderr
    assert "OK (from https://maven-central.storage-download.googleapis.com/maven2)" in res.stdout
    assert "delta-storage-3.2.0.jar" in res.stdout.splitlines()


def test_rejects_wrong_checksum_from_every_source():
    # PASS: no source can supply a file that doesn't match the pin; exit non-zero, no file left
    res = fetch(f"{JAR} {'0' * 64}")
    assert res.returncode != 0
    assert "no source returned a copy matching the pinned SHA-256" in res.stderr
    assert "delta-storage-3.2.0.jar" not in res.stdout.splitlines()
