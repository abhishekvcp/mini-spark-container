"""Run the notebooks in order on the live stack and check their results."""
import json
import re

import pytest

from conftest import JUPYTER, docker_exec, spark_master, wait_for

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("stack")]

TIMEOUT = 300  # PASS criterion: each notebook finishes within 5 minutes


def execute(name):
    """Execute a notebook inside Jupyter (outputs to /tmp, the repo copy stays clean)."""
    out = f"/tmp/e2e-{name}"
    docker_exec(JUPYTER, "jupyter", "nbconvert", "--to", "notebook", "--execute",
                f"--ExecutePreprocessor.timeout={TIMEOUT}",
                f"/home/jovyan/work1/notebooks/{name}", "--output", out, timeout=TIMEOUT + 120)
    nb = json.loads(docker_exec(JUPYTER, "cat", out).stdout)
    errors, text = [], []
    for cell in nb["cells"]:
        for o in cell.get("outputs", []):
            if o.get("output_type") == "error":
                errors.append(f"{o.get('ename')}: {o.get('evalue')}")
            t = o.get("text") or o.get("data", {}).get("text/plain", "")
            text.append("".join(t) if isinstance(t, list) else t)
    return errors, "\n".join(text)


def test_01_spark_delta_s3():
    errors, text = execute("01-spark-delta-s3.ipynb")
    assert errors == []
    # PASS: 10 rows written, 15 after the append, time travel shows the 10-row version
    assert re.search(r"Wrote 10 rows as version \d+", text)
    assert re.search(r"Version \d+: 10 rows\s+->\s+latest: 15 rows", text)


def test_02_sql_jupysql():
    errors, text = execute("02-sql-jupysql.ipynb")
    assert errors == []
    assert "victory_data_view registered" in text
    # PASS: the aggregation sees both writes from notebook 01
    assert re.search(r"appended\s+5\s+10\s+14", text)
    assert re.search(r"created\s+10\s+0\s+9", text)


def test_03_python_deltalake():
    errors, text = execute("03-python-deltalake.ipynb")
    assert errors == []
    assert re.search(r"Version \d+: 2 rows\s+->\s+latest \(v\d+\): 4 rows", text)
    # PASS: plain Python reads the table Spark wrote in 01
    assert re.search(r"appended\s+5", text) and re.search(r"created\s+10", text)


def test_04_iceberg_table_bucket():
    errors, text = execute("04-iceberg-table-bucket.ipynb")
    assert errors == []
    # PASS: table created by name, 2 rows then 3, time travel to the first snapshot shows 2
    assert "Created school.courses at s3://lakehouse-tables/" in text
    assert re.search(r"Wrote 2 rows in snapshot \d+", text)
    assert re.search(r"First snapshot: 2 rows\s+->\s+latest: 3 rows", text)
    assert "Tables in namespace school: ['courses']" in text
    assert "Loaded by name: ('school', 'courses') with 3 rows" in text


def test_no_jars_downloaded_at_runtime():
    # PASS: Spark started from the jars in the image; Ivy (spark.jars.packages) fetched nothing
    res = docker_exec(JUPYTER, "sh", "-c", "ls ~/.ivy2/jars 2>/dev/null | wc -l", check=False)
    assert res.stdout.strip() == "0", f"jars downloaded at runtime: {res.stdout}"


def test_sessions_released_after_notebooks():
    # PASS: every notebook stopped its Spark session
    wait_for(lambda: spark_master()["activeapps"] == [], timeout=60, what="no active Spark apps")
