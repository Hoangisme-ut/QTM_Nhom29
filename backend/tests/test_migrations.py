import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import psycopg
from psycopg import sql
from sqlalchemy import create_engine, inspect, text

from app.core.config import settings


TABLES = {
    "users",
    "roles",
    "devices",
    "network_zones",
    "network_links",
    "file_assets",
    "events",
    "alerts",
    "incidents",
    "security_policies",
    "scenarios",
    "simulation_runs",
    "response_actions",
    "backups",
    "audit_logs",
}


def test_initial_migration_round_trip():
    database = "rs_test_" + uuid4().hex
    url = settings.database_url
    backend = Path(__file__).resolve().parents[1]
    env = {**os.environ, "POSTGRES_DB": database}

    def alembic(*args):
        subprocess.run(
            [sys.executable, "-m", "alembic", *args], cwd=backend, env=env, check=True
        )

    with psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname="postgres",
        autocommit=True,
    ) as admin:
        identifier = sql.Identifier(database)
        admin.execute(sql.SQL("CREATE DATABASE {}").format(identifier))
        engine = create_engine(url.set(database=database))
        try:
            alembic("upgrade", "head")
            assert set(inspect(engine).get_table_names()) == TABLES | {
                "alembic_version"
            }
            alembic("check")
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO audit_logs (actor_type, action) VALUES ('SYSTEM', 'RESET')"
                    )
                )
            nulls = {
                c["name"]: c["nullable"]
                for c in inspect(engine).get_columns("response_actions")
            }
            assert (
                nulls["incident_id"] and nulls["policy_id"] and not nulls["device_id"]
            )
            alembic("downgrade", "base")
            assert set(inspect(engine).get_table_names()) == {"alembic_version"}
            alembic("upgrade", "head")
            assert set(inspect(engine).get_table_names()) == TABLES | {
                "alembic_version"
            }
        finally:
            engine.dispose()
            admin.execute(sql.SQL("DROP DATABASE {}").format(identifier))
