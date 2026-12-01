"""Shared helpers for the test suite.

Static tests only read files. Integration, e2e and lifecycle tests talk to the
running stack through the docker CLI and the published localhost ports.
"""
import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
DOCKER_DIR = REPO / "docker"
SCRIPTS = DOCKER_DIR / "management_scripts"

# Names used across the stack
NETWORK = "data-exchange"
STORAGE = "s3-storage"
JUPYTER = "heavy-jupyter-container"
BUCKET = "lakehouse"
AWS_CLI_IMAGE = "amazon/aws-cli:2.39.7"


def run(cmd, check=True, timeout=600, **kw):
    """Run a command, return CompletedProcess with text output."""
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)
    if check and res.returncode != 0:
        raise AssertionError(
            f"command failed ({res.returncode}): {' '.join(map(str, cmd))}\n"
            f"stdout:\n{res.stdout[-2000:]}\nstderr:\n{res.stderr[-2000:]}"
        )
    return res


def tracked_files():
    """Files tracked by git (what would be merged), relative to the repo root."""
    out = run(["git", "-C", str(REPO), "ls-files"]).stdout.split("\n")
    return [REPO / p for p in out if p and (REPO / p).exists()]


def http_status(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError):
        return None


def http_json(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.load(r)


def wait_for(predicate, timeout=120, interval=2, what="condition"):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = predicate()
        if last:
            return last
        time.sleep(interval)
    raise AssertionError(f"timed out after {timeout}s waiting for {what} (last value: {last!r})")


def aws(*args, stdin=None, check=True):
    """Run the AWS CLI against the stack's S3 storage, inside the data-exchange network."""
    cmd = ["docker", "run", "--rm", "-i", "--network", NETWORK,
           "-e", "AWS_ACCESS_KEY_ID=admin", "-e", "AWS_SECRET_ACCESS_KEY=password",
           "-e", "AWS_DEFAULT_REGION=us-east-1",
           AWS_CLI_IMAGE, "--endpoint-url", f"http://{STORAGE}:9000", *args]
    return run(cmd, check=check, input=stdin)


def spark_master():
    return http_json("http://localhost:8080/json/")


def docker_exec(container, *args, check=True, timeout=600):
    return run(["docker", "exec", container, *args], check=check, timeout=timeout)


@pytest.fixture(scope="session")
def stack():
    """Fail fast with a clear message if the stack isn't up (run_tests.sh starts it)."""
    res = run(["docker", "inspect", "-f", "{{.State.Running}}", JUPYTER, STORAGE], check=False)
    if res.returncode != 0 or "false" in res.stdout:
        pytest.fail("stack is not running: start it with docker/management_scripts/start_all.sh "
                    "or use tests/run_tests.sh integration")
    return True
