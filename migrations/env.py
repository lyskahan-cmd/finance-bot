from logging.config import fileConfig
from alembic import context
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import engine_from_config, inspect, pool, text
from config import DATABASE_URL
from database.models import Base

config = context.config
config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def _stamp_existing_schema_if_safe(connection) -> None:
    """Adopt a complete pre-Alembic schema without recreating or changing data.

    Older startup code used SQLAlchemy create_all(), which created the tables but
    did not record an Alembic revision. Only a complete, structurally compatible
    Stage 1 schema is stamped. An incomplete/unknown schema fails with guidance.
    """
    inspector = inspect(connection)
    expected_tables = set(Base.metadata.tables)
    existing_tables = set(inspector.get_table_names())
    present_tables = expected_tables & existing_tables

    if not present_tables:
        return  # Fresh database: Alembic's initial migration creates everything.
    if present_tables != expected_tables:
        missing = ", ".join(sorted(expected_tables - present_tables))
        found = ", ".join(sorted(present_tables))
        raise RuntimeError(
            "Found a partial finance database without a recorded Alembic revision. "
            f"Existing finance tables: [{found}]. Missing: [{missing}]. "
            "No tables or data were changed; inspect or back up this database before repair."
        )

    # Refuse to bless a database whose tables only happen to share the same names.
    for table_name, table in Base.metadata.tables.items():
        actual_columns = {column["name"] for column in inspector.get_columns(table_name)}
        required_columns = {column.name for column in table.columns}
        missing_columns = required_columns - actual_columns
        if missing_columns:
            raise RuntimeError(
                f"Table {table_name!r} is missing expected columns: "
                f"{', '.join(sorted(missing_columns))}. Database was not changed."
            )

    # If Alembic already recorded a revision, normal migration logic owns it.
    if "alembic_version" in existing_tables:
        revisions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
        if revisions:
            return

    # The full set of expected tables/columns exists, but no revision was stored.
    # Stamping records the baseline only; it does not execute DDL or touch rows.
    script = ScriptDirectory.from_config(config)
    MigrationContext.configure(connection).stamp(script, "0001_initial")


def run_migrations_offline() -> None:
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"}, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        _stamp_existing_schema_if_safe(connection)
        # Inspection/stamping can autobegin a SQLAlchemy transaction. Commit that
        # metadata-only work so Alembic can own and commit its migration transaction.
        connection.commit()
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
