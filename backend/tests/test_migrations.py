import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text


def test_alembic_repaired_history_upgrades_fresh_database(tmp_path: Path) -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    database_path = tmp_path / "migration.db"
    env = os.environ.copy()
    env.update(
        {
            "DATABASE_URL": f"sqlite:///{database_path}",
            "SECRET_KEY": "ci-test-secret-key-at-least-32-chars-long",
        }
    )

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )

    engine = create_engine(env["DATABASE_URL"])
    inspector = inspect(engine)
    with engine.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()

    from app.core.database import Base
    import app.models  # noqa: F401

    migrated_tables = set(inspector.get_table_names()) - {"alembic_version"}
    expected_tables = set(Base.metadata.tables)
    assert revision == "d4b7c9e21f01"
    assert migrated_tables == expected_tables
    for table_name in expected_tables:
        migrated_columns = {column["name"] for column in inspector.get_columns(table_name)}
        expected_columns = {column.name for column in Base.metadata.tables[table_name].columns}
        assert migrated_columns == expected_columns, table_name
    assert "token_version" in {column["name"] for column in inspector.get_columns("users")}
    engine.dispose()
