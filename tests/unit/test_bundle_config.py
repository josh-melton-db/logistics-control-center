from __future__ import annotations

from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]


def _read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_dev_target_is_default() -> None:
    bundle = _read_yaml(REPO_ROOT / "databricks.yml")

    assert bundle["variables"]["catalog"]["default"] == "<YOUR_CATALOG>"
    assert bundle["variables"]["schema"]["default"] == "logistics_control_center"
    assert bundle["targets"]["dev"]["default"] is True
    assert bundle["targets"]["dev"]["mode"] == "development"


def test_bundle_declares_streaming_pipeline_and_jobs() -> None:
    bundle = _read_yaml(REPO_ROOT / "databricks.yml")
    resources = bundle["resources"]

    pipeline = resources["pipelines"]["logistics_streaming_pipeline"]
    assert pipeline["catalog"] == "${var.catalog}"
    assert pipeline["schema"] == "${var.schema}"
    assert pipeline["serverless"] is True

    assert "logistics_setup" in resources["jobs"]
    assert "logistics_streaming_refresh" in resources["jobs"]


def test_app_resource_uses_value_from_bindings() -> None:
    app_bundle = _read_yaml(REPO_ROOT / "resources" / "app.yml")
    app = app_bundle["resources"]["apps"]["logistics_control_center_app"]

    assert app["source_code_path"] == "."
    resource_names = {entry["name"] for entry in app["resources"]}
    assert resource_names == {"app-sql-warehouse", "app-genie-space", "app-ka-endpoint"}


def test_app_yaml_uses_start_script_and_value_from() -> None:
    app_config = _read_yaml(REPO_ROOT / "app.yaml")

    assert app_config["command"] == ["sh", "start-app.sh"]

    env_entries = {entry["name"]: entry for entry in app_config["env"]}
    assert env_entries["DATABRICKS_SQL_WAREHOUSE_ID"]["valueFrom"] == "app-sql-warehouse"
    assert env_entries["DATABRICKS_GENIE_SPACE_ID"]["valueFrom"] == "app-genie-space"
    assert env_entries["DATABRICKS_KA_ENDPOINT"]["valueFrom"] == "app-ka-endpoint"
    assert env_entries["DATABRICKS_CATALOG"]["value"] == "<YOUR_CATALOG>"


def test_validate_workflow_targets_dev_bundle() -> None:
    workflow = (REPO_ROOT / ".github" / "workflows" / "validate-bundle.yml").read_text(
        encoding="utf-8"
    )

    assert "databricks bundle validate -t dev" in workflow
    assert "manufacturing" not in workflow
