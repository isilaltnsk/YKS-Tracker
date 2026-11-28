"""Mantık testleri: python -m pytest tests  (ya da python tests/test_logic.py)"""
import os
import sys
import tempfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yks import analysis as an  # noqa: E402
from yks.auth import hash_password, normalize_username, verify_password  # noqa: E402
from yks.config import SUBJECTS, exam_question_total, net  # noqa: E402
from yks.db import Database  # noqa: E402


def make_db():
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    return Database(None, sqlite_path=path)


def test_question_counts():
    assert exam_question_total("TYT") == 120
    assert exam_question_total("AYT", ["ayt_matematik", "ayt_fizik", "ayt_kimya", "ayt_biyoloji"]) == 80
    assert exam_question_total("AYT", ["ayt_edebiyat", "ayt_tarih1", "ayt_cografya1"]) == 40
    assert exam_question_total("AYT", ["ayt_tarih2", "ayt_cografya2", "ayt_felsefe", "ayt_din"]) == 40
    assert exam_question_total("AYT", ["ayt_dil"]) == 80


def test_net():
    assert net(30, 8) == 28
    assert net(10, 3) == 9.25


def test_password():
    h = hash_password("gizli123")
    assert verify_password("gizli123", h)
    assert not verify_password("yanlis", h)
    assert normalize_username("  Ayşe.Yılmaz ") == "ayse.yilmaz"


def test_full_flow():
    db = make_db()
    uid = db.create_user("ali", "Ali Veli", hash_password("123456"), "SAY")
    tyt_keys = [k for k, *_ in SUBJECTS["TYT"]]
    for i, (dt, pub) in enumerate([(date(2026, 9, 1), "3D"), (date(2026, 9, 15), "Bilgi Sarmal"),
                                   (date(2026, 10, 1), "3D"), (date(2026, 10, 20), "Bilgi Sarmal")]):
        scores = {k: (min(3 + i, 5), 1) for k in tyt_keys}
        scores["tyt_turkce"] = (25 + 3 * i, 6)
        scores["tyt_matematik"] = (20 + 2 * i, 4)
        db.save_exam(uid, "TYT", dt, pub, f"Deneme {i + 1}", scores)
    ayt = db.save_exam(uid, "AYT", date(2026, 10, 5), "3D", "AYT-1",
                       {"ayt_matematik": (20, 8), "ayt_fizik": (6, 2)})

    df = db.scores_frame(uid)
    assert df["exam_id"].nunique() == 5
    tyt = df[df["exam_type"] == "TYT"]
    s = an.exam_summary(tyt)
    assert len(s) == 4
    assert list(s["exam_date"]) == sorted(s["exam_date"])
    # ilk deneme: Türkçe 25-6/4=23.5, Mat 20-1=19, diğer 7 ders 3-0.25=2.75
    assert abs(s["net"].iloc[0] - (23.5 + 19 + 7 * 2.75)) < 1e-9
    assert (s["blank"] + s["correct"] + s["wrong"] == 120).all()
    k = an.kpis(s)
    assert k["count"] == 4 and k["trend"] > 0 and k["last_delta"] > 0

    st = an.subject_stats(tyt, "TYT")
    assert len(st) == 9 and st["Başarı %"].between(0, 100).all()
    pubs = an.publisher_stats(s)
    assert set(pubs["Yayın"]) == {"3D", "Bilgi Sarmal"} and pubs["Deneme"].sum() == 4
    notes = an.insights(s, st, pubs, target=80)
    assert any("Hedef" in n or "hedef" in n for n in notes)

    # AYT: yalnızca girilen dersler kaydedilir
    e = db.get_exam(uid, ayt)
    assert set(e["scores"]) == {"ayt_matematik", "ayt_fizik"}
    a = an.exam_summary(df[df["exam_type"] == "AYT"])
    assert abs(a["net"].iloc[0] - (18 + 5.5)) < 1e-9

    # düzenleme ve silme
    db.save_exam(uid, "AYT", date(2026, 10, 6), "3D", "AYT-1", {"ayt_matematik": (30, 4)}, exam_id=ayt)
    e = db.get_exam(uid, ayt)
    assert e["scores"] == {"ayt_matematik": (30, 4)} and e["exam_date"] == "2026-10-06"
    other = db.create_user("ayse", "Ayşe", hash_password("123456"), "EA")
    db.delete_exam(other, ayt)  # başka öğrenci silemez
    assert db.get_exam(uid, ayt) is not None
    db.delete_exam(uid, ayt)
    assert db.get_exam(uid, ayt) is None

    ov = an.class_overview(db.scores_frame(), db.list_users())
    assert len(ov) == 2
    assert ov.set_index("Kullanıcı adı").loc["ayse", "Deneme sayısı"] == 0

    db.delete_user(uid)
    assert db.scores_frame().empty


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
