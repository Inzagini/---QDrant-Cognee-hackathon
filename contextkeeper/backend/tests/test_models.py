import pytest

from app import models


def test_models_import_and_create():
    m = models.Memory(id="m1", topic="payments", claim="Use PostgreSQL")
    assert m.status == models.ACTIVE


def test_invalid_status_rejected():
    with pytest.raises(ValueError):
        models.Memory(id="m2", topic="x", claim="y", status="BOGUS")
