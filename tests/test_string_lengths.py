from alembic import command
from alembic.config import Config
from sqlalchemy import String, create_engine, inspect

from app.core.config import settings
from app.db.base import Base


def test_all_bounded_model_strings_are_at_least_125_characters():
    for table in Base.metadata.tables.values():
        for column in table.columns:
            if isinstance(column.type, String) and column.type.length is not None:
                assert column.type.length >= 125, f"{table.name}.{column.name}"


def test_migration_widens_and_restores_string_lengths(tmp_path, monkeypatch):
    database_url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setattr(settings, "database_url", database_url)
    config = Config("alembic.ini")
    engine = create_engine(database_url)
    # Older migrations are not all SQLite-compatible; exercise this one from
    # the current model schema in both directions instead.
    Base.metadata.create_all(engine)
    command.stamp(config, "head")
    command.downgrade(config, "0018_recurring_list")
    before = {
        (table, col["name"]): col["type"].length
        for table in inspect(engine).get_table_names()
        for col in inspect(engine).get_columns(table)
        if isinstance(col["type"], String) and col["type"].length is not None
    }
    command.upgrade(config, "head")
    after = {
        (table, col["name"]): col["type"].length
        for table in inspect(engine).get_table_names()
        for col in inspect(engine).get_columns(table)
        if isinstance(col["type"], String) and col["type"].length is not None
    }
    assert after == {key: max(length, 125) for key, length in before.items()}
    command.downgrade(config, "0018_recurring_list")
    restored = {
        (table, col["name"]): col["type"].length
        for table in inspect(engine).get_table_names()
        for col in inspect(engine).get_columns(table)
        if isinstance(col["type"], String) and col["type"].length is not None
    }
    assert restored == before
    engine.dispose()
