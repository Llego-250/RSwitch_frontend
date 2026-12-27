"""Alembic environment: the database comes from app settings, never alembic.ini."""

from logging.config import fileConfig

from alembic import context
from sqlmodel import SQLModel
from sqlmodel.sql.sqltypes import AutoString

import app.models  # noqa: F401
from app.db import engine

config = context.config
if config.cmd_opts is not None and config.config_file_name:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def _render_item(type_: str, obj, autogen_context):
    return "sa.String()" if type_ == "type" and isinstance(obj, AutoString) else False


def _configure(**options) -> None:
    context.configure(
        target_metadata=SQLModel.metadata,
        render_item=_render_item,
        transaction_per_migration=True,
        **options,
    )


def run_offline() -> None:
    _configure(url=engine.url, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    target = config.attributes.get("engine", engine)
    with target.connect() as connection:
        _configure(connection=connection, render_as_batch=target.dialect.name == "sqlite")
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
