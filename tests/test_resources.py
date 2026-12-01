"""Each notebook's Spark session gets exactly 1 core / 1 GB, and two can run side by side."""
import pytest

from conftest import JUPYTER, docker_exec, run, spark_master, wait_for

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("stack")]

SESSION = """
import time
from pyspark.sql import SparkSession
s = SparkSession.builder.appName("{name}").master("spark://heavy-spark-master-service:7077").getOrCreate()
s.range(100).count()
time.sleep(25)
s.stop()
"""


def test_jupyter_container_memory_cap_is_2gib():
    mem = run(["docker", "inspect", "-f", "{{.HostConfig.Memory}}", JUPYTER]).stdout.strip()
    assert mem == str(2 * 1024 ** 3)


def test_two_sessions_each_get_one_core_and_1g():
    # PRE: no other Spark application holds the worker (e.g. an open notebook kernel)
    wait_for(lambda: spark_master()["activeapps"] == [], timeout=60,
             what="an idle cluster (close open notebook kernels first)")
    names = ["tests-limits-a", "tests-limits-b"]
    for n in names:
        docker_exec(JUPYTER, "sh", "-c", f"cat > /tmp/{n}.py <<'EOF'\n{SESSION.format(name=n)}\nEOF")
        run(["docker", "exec", "-d", JUPYTER, "python", f"/tmp/{n}.py"])

    def both_running():
        apps = {a["name"]: a for a in spark_master()["activeapps"]}
        return apps if all(n in apps and apps[n]["state"] == "RUNNING" for n in names) else None

    # PASS: both run at the same time, each with exactly 1 core and 1024 MB per executor
    apps = wait_for(both_running, timeout=120, what="both test sessions RUNNING")
    for n in names:
        mem = apps[n].get("memoryperexecutor", apps[n].get("memoryperslave"))
        assert apps[n]["cores"] == 1, f"{n} has {apps[n]['cores']} cores"
        assert mem == 1024, f"{n} has {mem} MB"

    # PASS: both release their resources when they stop
    wait_for(lambda: spark_master()["activeapps"] == [], timeout=120, what="sessions released")
