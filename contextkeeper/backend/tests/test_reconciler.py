from app.reconciler import reconcile, NEW, CONFIRM, CONTESTED, CONFLICT, SUPERSEDE

PG = {"topic": "payments database", "claim": "Use PostgreSQL", "confidence": 91, "status": "ACTIVE"}


def test_new_when_no_memory():
    assert reconcile({"topic": "x", "claim": "Use Redis", "status": "ACTIVE"}, [])["decision"] == NEW


def test_confirm():
    new = {"topic": "payments database", "claim": "Use PostgreSQL", "status": "ACTIVE"}
    assert reconcile(new, [PG])["decision"] == CONFIRM


def test_contested():
    new = {"topic": "payments database", "claim": "Use MongoDB", "status": "CONTESTED"}
    assert reconcile(new, [PG])["decision"] == CONTESTED


def test_conflict():
    new = {"topic": "payments database", "claim": "Use MongoDB", "status": "ACTIVE"}
    assert reconcile(new, [PG])["decision"] == CONFLICT


def test_supersede():
    new = {"topic": "payments database", "claim": "Use MongoDB", "status": "ACTIVE",
           "reason": "we previously used PostgreSQL but move to MongoDB"}
    assert reconcile(new, [PG])["decision"] == SUPERSEDE
