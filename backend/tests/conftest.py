"""Test configuration and fixtures using SQLite memory database."""
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

# Set testing environment variable
os.environ["TESTING"] = "true"

from app.database import Base, get_db
from app.main import app
from app.seeds.seed_data import seed
from app.security import create_access_token

TEST_DATABASE_URL = "sqlite:///./test_riskia.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Create test tables and seed data once per test session."""
    Base.metadata.create_all(bind=test_engine)
    # Seed
    from app.seeds import seed_data
    seed_data.engine = test_engine
    seed_data.SessionLocal = TestingSessionLocal
    seed_data.seed()
    yield
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists("./test_riskia.db"):
        os.remove("./test_riskia.db")


@pytest.fixture
def db_session():
    """Provide clean database session for test functions."""
    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """Provide FastAPI test client overriding get_db dependency."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def admin_token(db_session):
    """Generate valid JWT token for admin user."""
    from app.models.user import User
    admin = db_session.query(User).filter(User.username == "admin").first()
    return create_access_token({"sub": admin.id, "username": admin.username, "roles": ["Administrador"]})


@pytest.fixture
def analista_token(db_session):
    """Generate valid JWT token for analista user."""
    from app.models.user import User
    analista = db_session.query(User).filter(User.username == "analista").first()
    return create_access_token({"sub": analista.id, "username": analista.username, "roles": ["Analista de ciberseguridad"]})
