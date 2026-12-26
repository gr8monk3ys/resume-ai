"""The migrations must build the schema the models describe.

Production skips ``Base.metadata.create_all()`` and relies on ``alembic upgrade
head``, while every other test uses ``create_all()``, so only this file notices a
model change that has no migration.
"""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def _alembic(database: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{database}", "TESTING": "true"}
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_upgrade_head_matches_the_models(tmp_path):
    database = tmp_path / "migrated.db"

    upgrade = _alembic(database, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr

    check = _alembic(database, "check")
    assert check.returncode == 0, (
        "Models and migrations differ. Add one with "
        f"`alembic revision --autogenerate -m '...'`.\n{check.stdout}{check.stderr}"
    )


def test_accepts_the_postgres_scheme_hosts_hand_out():
    env = {**os.environ, "DATABASE_URL": "postgres://u:p@localhost/x", "TESTING": "true"}
    # --sql prints the statements for that database without connecting to it.
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "a93ef862abc0:head", "--sql"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert "CREATE TABLE subscriptions" in result.stdout, result.stderr


def test_catch_up_migration_can_be_rolled_back(tmp_path):
    database = tmp_path / "rolled_back.db"

    assert _alembic(database, "upgrade", "head").returncode == 0
    downgrade = _alembic(database, "downgrade", "a93ef862abc0")
    assert downgrade.returncode == 0, downgrade.stderr
