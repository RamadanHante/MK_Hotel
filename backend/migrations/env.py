from alembic import context

from app.database.session import Base, engine
from app.models import entities  # noqa: F401  (registers the tables)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
