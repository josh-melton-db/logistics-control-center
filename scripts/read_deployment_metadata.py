#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState


DEFAULT_KEYS = ("genie_space_id", "ka_endpoint", "genie_space_name", "ka_name")


def _quote_sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _run_sql(client: WorkspaceClient, warehouse_id: str, statement: str) -> list[dict[str, Any]]:
    execution = client.statement_execution.execute_statement(
        warehouse_id=warehouse_id,
        statement=statement,
        wait_timeout="40s",
    )
    state = execution.status.state if execution.status else None
    if state != StatementState.SUCCEEDED:
        error = execution.status.error if execution.status else "unknown"
        raise RuntimeError(f"SQL failed with state={state}: {error}")

    if not execution.result or not execution.result.data_array:
        return []

    columns = []
    if execution.manifest and execution.manifest.schema and execution.manifest.schema.columns:
        columns = execution.manifest.schema.columns
    names = [column.name for column in columns]
    if not names and execution.result.data_array:
        names = [f"col_{idx}" for idx in range(len(execution.result.data_array[0]))]

    return [
        {names[idx]: row[idx] if idx < len(row) else None for idx in range(len(names))}
        for row in execution.result.data_array
    ]


def _write_github_output(path: str, metadata: dict[str, str]) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("a", encoding="utf-8") as fh:
        for key, value in metadata.items():
            fh.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read deployment metadata emitted by setup jobs.")
    parser.add_argument("--warehouse-id", required=True, help="Serverless SQL warehouse ID")
    parser.add_argument("--catalog", default="", help="Unity Catalog catalog name")
    parser.add_argument("--schema", default="logistics_control_center", help="Unity Catalog schema name")
    parser.add_argument(
        "--key",
        action="append",
        dest="keys",
        default=[],
        help="Specific metadata key to fetch (can be repeated)",
    )
    parser.add_argument(
        "--required-key",
        action="append",
        dest="required_keys",
        default=[],
        help="Metadata key that must be present and non-empty (can be repeated)",
    )
    parser.add_argument(
        "--github-output",
        default="",
        help="Optional GitHub Actions output file path",
    )
    args = parser.parse_args()

    keys = tuple(args.keys or DEFAULT_KEYS)
    quoted_keys = ", ".join(_quote_sql_literal(key) for key in keys)
    client = WorkspaceClient()
    rows = _run_sql(
        client,
        args.warehouse_id,
        f"""
        SELECT config_key, config_value
        FROM {args.catalog}.{args.schema}.deployment_metadata
        WHERE config_key IN ({quoted_keys})
        """,
    )

    metadata = {
        str(row.get("config_key")): str(row.get("config_value") or "")
        for row in rows
        if row.get("config_key")
    }

    for key in keys:
        print(f"{key}={metadata.get(key, '')}")

    if args.github_output:
        _write_github_output(args.github_output, {key: metadata.get(key, "") for key in keys})

    missing = [key for key in args.required_keys if not metadata.get(key)]
    if missing:
        raise SystemExit(f"Missing required deployment metadata keys: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
