"""Airflow was removed from the project: nothing tracked may still depend on it."""
import pytest

from conftest import REPO, tracked_files

pytestmark = pytest.mark.static

# start_all.sh deliberately removes a leftover airflow-standalone container from old setups
ALLOWED = {"docker/management_scripts/start_all.sh"}


def test_no_airflow_files():
    names = [p.relative_to(REPO).as_posix() for p in tracked_files()]
    offenders = [n for n in names if not n.startswith("tests/")
                 and ("airflow" in n.lower() or n.startswith("dags/"))]
    assert offenders == [], f"Airflow files still tracked: {offenders}"


def test_no_airflow_references():
    offenders = []
    for p in tracked_files():
        rel = p.relative_to(REPO).as_posix()
        if rel.startswith("tests/") or rel in ALLOWED:
            continue
        try:
            text = p.read_text(errors="ignore").lower()
        except IsADirectoryError:
            continue
        if "airflow" in text:
            offenders.append(rel)
    assert offenders == [], f"files still mention Airflow: {offenders}"
