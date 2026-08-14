from app.analyzer import analyze


def test_decision():
    r = analyze([{"author": "Alice", "text": "We decided to use PostgreSQL."}])
    assert r["worth_remembering"] is True
    assert r["status"] == "ACTIVE"


def test_argument():
    r = analyze([
        {"author": "Alice", "text": "Maybe MongoDB?"},
        {"author": "Bob", "text": "Maybe PostgreSQL?"},
        {"author": "Sarah", "text": "No idea yet."},
    ])
    assert r["worth_remembering"] is True
    assert r["status"] == "CONTESTED"


def test_noise():
    r = analyze([{"author": "Mike", "text": "Anyone going for lunch?"}])
    assert r["worth_remembering"] is False
    assert r["status"] == "DISCARDED"
