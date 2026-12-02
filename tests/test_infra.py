"""Live checks of the running stack: network, storage, Spark, Jupyter."""
import json
import uuid

import pytest

from conftest import (BUCKET, NETWORK, SCRIPTS, STORAGE, aws, http_status, run,
                      spark_master, wait_for)

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("stack")]


def test_network_owned_by_network_project():
    # PASS: data-exchange exists and belongs to the lakehouse-network compose project
    label = run(["docker", "network", "inspect", "-f",
                 '{{ index .Labels "com.docker.compose.project" }}', NETWORK]).stdout.strip()
    assert label == "lakehouse-network"


def test_storage_is_healthy():
    status = run(["docker", "inspect", "-f", "{{.State.Health.Status}}", STORAGE]).stdout.strip()
    assert status == "healthy"


def test_bucket_exists():
    aws("s3api", "head-bucket", "--bucket", BUCKET)


def test_table_bucket_is_enabled():
    # PASS: lakehouse-tables exists and RustFS serves it as an Iceberg table bucket
    aws("s3api", "head-bucket", "--bucket", "lakehouse-tables")
    out = run(["curl", "-fsS", "-m", "10", "--aws-sigv4", "aws:amz:us-east-1:s3",
               "--user", "admin:password",
               "http://localhost:9000/iceberg/v1/buckets/lakehouse-tables"]).stdout
    info = json.loads(out)
    assert info["enabled"] is True
    assert info["catalog-type"] == "iceberg-rest"


def test_s3_put_get_list_delete():
    # PASS: an object can be written, listed, read back unchanged and deleted
    key = f"_tests/{uuid.uuid4().hex}.txt"
    body = "hello lakehouse\n"
    aws("s3", "cp", "-", f"s3://{BUCKET}/{key}", stdin=body)
    assert key in aws("s3", "ls", f"s3://{BUCKET}/_tests/", "--recursive").stdout
    assert aws("s3", "cp", f"s3://{BUCKET}/{key}", "-").stdout == body
    aws("s3", "rm", f"s3://{BUCKET}/{key}")
    assert key not in aws("s3", "ls", f"s3://{BUCKET}/_tests/", "--recursive", check=False).stdout


def test_start_storage_is_idempotent():
    # PASS: running the storage start script again succeeds and keeps the bucket
    run([str(SCRIPTS / "start_storage.sh")], timeout=300)
    aws("s3api", "head-bucket", "--bucket", BUCKET)


@pytest.mark.parametrize("url,ok", [
    ("http://localhost:8888/api/status?token=password", {200}),   # Jupyter
    ("http://localhost:8080/", {200}),                             # Spark master UI
    ("http://localhost:9001/rustfs/console/", {200}),              # RustFS console
])
def test_web_ui_responds(url, ok):
    assert wait_for(lambda: http_status(url) in ok, timeout=60, what=url)


def test_spark_has_one_alive_worker():
    # PASS: exactly 1 worker registered and ALIVE, offering at least 2 cores
    m = wait_for(lambda: (lambda d: d if d["aliveworkers"] == 1 else None)(spark_master()),
                 timeout=90, what="1 alive Spark worker")
    assert m["status"] == "ALIVE"
    assert m["workers"][0]["state"] == "ALIVE"
    assert m["cores"] >= 2
