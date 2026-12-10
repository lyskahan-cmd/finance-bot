import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool
from database.connection import make_session_factory
from database.models import Base

@pytest.fixture
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    db = factory()
    try:
        yield db
        db.rollback()
    finally:
        db.close()
        engine.dispose()
