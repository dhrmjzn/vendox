"""Test isolation.

Every module gets the seeded store back. Without this, a plan approved in one
file becomes the "current" allocation for a vendor in the next one, and tests
fail for reasons that have nothing to do with the code under test.
"""

import pytest

from app.services.mock_store import db


@pytest.fixture(scope="module", autouse=True)
def fresh_store():
    db.reset()
    yield
    db.reset()
