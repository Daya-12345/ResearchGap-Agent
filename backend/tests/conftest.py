import pytest
import uuid
from app.main import app
from app.routes.deps import get_current_user
from app.models.user import User

TEST_USER_ID = uuid.uuid4()

def override_get_current_user():
    return User(id=TEST_USER_ID, username="test_user")

@pytest.fixture(autouse=True, scope="session")
def override_auth():
    app.dependency_overrides[get_current_user] = override_get_current_user
    yield
    # We can leave it or clear it at the end of the session
    app.dependency_overrides.clear()
