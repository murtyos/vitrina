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


def test_language_saved(tmp_path):
    from vitrina.db import DB

    db = DB(tmp_path / "l.db")
    db.touch_user(1, "a", "A")
    assert db.lang(1) is None
    db.set_lang(1, "ru")
    assert db.lang(1) == "ru"
    assert db.lang(99) is None


def test_every_text_has_all_languages():
    from vitrina.texts import LANGS, T, guess, t

    for key, versions in T.items():
        assert set(versions) == set(LANGS), key
    assert guess("ru") == "ru" and guess("en-US") == "en" and guess("de") == "uz" and guess(None) == "uz"
    assert "10 000" in t("en", "welcome", pack="10 000 UZS", video="10 000 UZS")


def test_star_payment_recorded_once_and_refunded_once(tmp_path):
    from vitrina.db import DB

    db = DB(tmp_path / "x.db")
    db.touch_user(1, "a", "A")
    first = db.add_star_payment(1, "pack", 50, "charge-1")
    assert first is not None
    assert db.add_star_payment(1, "pack", 50, "charge-1") is None
    s = db.stats()
    assert s["stars"] == 50 and s["revenue"] == 0
    assert db.refund(first)["charge_id"] == "charge-1"
    assert db.refund(first) is None
    assert db.stats()["stars"] == 0


def test_channel_and_saved_post(tmp_path):
    db = DB(tmp_path / "t.db")
    db.touch_user(1, "a", "A")
    assert db.channel(1) is None
    db.set_channel(1, -100123)
    assert db.channel(1) == -100123
    job = db.start_job(1, "pack")
    db.save_post(job, ["f1", "f2"], "uz\n\nru")
    row = db.job(job)
    assert row["post_media"] == '["f1", "f2"]' and row["post_text"] == "uz\n\nru"


def test_reset_keeps_credits(tmp_path):
    db = DB(tmp_path / "t.db")
    db.touch_user(1, "a", "A")
    db.set_lang(1, "ru")
    db.set_channel(1, -100123)
    db.set_pending(1, "pack")
    db.add_credits(1, packs=2)
    db.reset(1)
    assert (db.lang(1), db.channel(1), db.pending(1)) == (None, None, None)
    assert db.credits(1) == (2, 0)
