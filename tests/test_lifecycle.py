"""Stop and restart the whole stack. Runs last and on its own (it takes everything down)."""
import uuid

import pytest

from conftest import BUCKET, NETWORK, SCRIPTS, aws, run, wait_for, http_status

pytestmark = pytest.mark.lifecycle

KEY = f"_tests/persist-{uuid.uuid4().hex}.txt"
BODY = "survives a restart\n"


def _project_containers():
    out = run(["docker", "ps", "-a", "--filter", "label=com.docker.compose.project",
               "--format", '{{.Names}} {{ .Label "com.docker.compose.project" }}']).stdout
    return [l for l in out.splitlines() if l.split(" ")[-1].startswith("lakehouse-")]


def test_write_marker_object(stack):
    aws("s3", "cp", "-", f"s3://{BUCKET}/{KEY}", stdin=BODY)


def test_stop_all_leaves_nothing_running():
    # PASS: stop_all.sh exits 0, no lakehouse-* containers remain, network is gone
    run([str(SCRIPTS / "stop_all.sh")], timeout=300)
    assert _project_containers() == []
    assert run(["docker", "network", "inspect", NETWORK], check=False).returncode != 0


def test_start_all_brings_everything_back():
    run([str(SCRIPTS / "start_all.sh")], timeout=900)
    wait_for(lambda: http_status("http://localhost:8888/api/status?token=password") == 200,
             timeout=120, what="Jupyter")


def test_data_survives_restart():
    # PASS: the object written before the restart reads back unchanged
    assert aws("s3", "cp", f"s3://{BUCKET}/{KEY}", "-").stdout == BODY
    aws("s3", "rm", f"s3://{BUCKET}/{KEY}")
