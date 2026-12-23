
from logging.config import fileConfig

from alembic import context

from app.core.config import get_settings
from app.infrastructure.database.base import Base
from app.infrastructure.database.database import engine

# Register all SQLAlchemy models.
from app.infrastructure.database import models  # noqa: F401


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata containing all four database tables.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without a database connection."""

    url = get_settings().database_url.render_as_string(
        hide_password=False
    )

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations using the SQLAlchemy engine."""

    with engine.connect() as connection:

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
