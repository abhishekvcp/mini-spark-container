# Test suite

Run from the repository root (creates `.venv-tests/` with pytest on first use):

```bash
tests/run_tests.sh static
```

## Merge gate

A change may be merged into `main` only when:

1. Every test below passes: zero failures, zero errors, nothing skipped without a written reason.
2. After the merge, `main` has exactly the files that were tested on the branch (`git diff <branch> main` is empty) and the static suite passes on `main`. If the merge changed anything, the full suite runs again on `main`.
3. Before a release tag, the full suite passes from a clean slate (images rebuilt, data volumes removed).

## Test cases and pass criteria

### static (`pytest -m static`)

| File | Test | Pass criteria |
|---|---|---|
| `test_static_baseline.py` | Compose files valid | `docker compose config` succeeds for every `docker/*compose*.yml` |
| `test_static_baseline.py` | Shell scripts parse | `bash -n` passes for every script |
| `test_static_baseline.py` | Shellcheck | no error-level findings in any script |
| `test_static_baseline.py` | Notebooks valid | every tracked notebook is valid JSON, nbformat 4 |
| `test_static_no_airflow.py` | No Airflow | no Airflow files or `dags/` tracked; no file mentions Airflow (except the old-container cleanup in `start_all.sh`) |
