import os
from sqlalchemy import create_engine
from alembic import context
engine=create_engine(os.environ['DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1))
with engine.connect() as conn:
    context.configure(connection=conn)
    with context.begin_transaction():context.run_migrations()
