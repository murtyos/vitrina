from vitrina.db import DB


def test_payment_confirms_once(tmp_path):
    db = DB(tmp_path / "t.db")
    db.touch_user(1, "a", "A")
    pid = db.add_payment(1, "bundle", 20000)
    assert db.decide_payment(pid, approve=True)["product"] == "bundle"
    assert db.decide_payment(pid, approve=True) is None
    assert db.stats()["revenue"] == 20000


def test_credits_and_pending(tmp_path):
    db = DB(tmp_path / "t.db")
    db.touch_user(1, "a", "A")
    db.set_pending(1, "pack")
    assert db.pending(1) == "pack"
    db.add_credits(1, packs=1, videos=1)
    assert db.credits(1) == (1, 1)
    job = db.start_job(1, "pack")
    db.finish_job(job, error="boom")
    assert db.count_jobs(1, "pack") == 0


def test_source_kept_from_first_start(tmp_path):
    from vitrina.db import DB

    db = DB(tmp_path / "s.db")
    db.touch_user(1, "a", "A", "site")
    db.touch_user(1, "a", "A", None)
    db.touch_user(2, "b", "B", None)
    assert db.stats()["from_site"] == 1
