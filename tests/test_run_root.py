from datetime import datetime
from pathlib import Path
from unittest.mock import patch


def test_run_root_names_and_legacy_paths(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "src"))
    from V8.pipeline import new_run_root
    from V8.v8_core import daily_output_dir, stage_output_dir

    day = tmp_path / "20261222"
    target = {"deviceName": "Lab A", "interfaceName": "Gi0/1"}
    with patch("V8.pipeline.datetime") as clock:
        clock.now.return_value = datetime(2026, 12, 22, 9, 30)
        assert new_run_root(day).name == "run_ALL_093000"
        assert new_run_root(day, dry_run=True).name == "run_DRYRUN_ALL_093000"
        assert new_run_root(day, target, dry_run=True).name == "run_DRYRUN_Lab_A_Gi0_1_093000"
        assert new_run_root(day, target).name == "run_Lab_A_Gi0_1_093000"
        assert new_run_root(day, target).name == "run_Lab_A_Gi0_1_093000_02"
    for root in [*day.iterdir(), day / "run_093000", day / "pipeline_093000"]:
        assert daily_output_dir(root) == root
        assert stage_output_dir(root, "00_inventory") == root / "00_inventory"
