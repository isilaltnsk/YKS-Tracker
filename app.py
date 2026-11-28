"""YKS Net Takip – Streamlit uygulaması.

Çalıştırma:  streamlit run app.py
"""
from __future__ import annotations

import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from yks import analysis as an
from yks import charts
from yks.auth import (check_plain_secret, hash_password, normalize_publisher,
                      normalize_username, validate_password, validate_username,
                      verify_password)
from yks.config import (ALAN_AYT_SUBJECTS, ALANLAR, SUBJECT_INFO, SUBJECTS,
                        exam_question_total, net)
from yks.db import Database, clean_database_url

st.set_page_config(page_title="YKS Net Takip", page_icon="📈", layout="wide")

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1250px;}
[data-testid="stMetric"] {
  background: #FAF8FF; border: 1px solid #EDE9FE; border-radius: 16px; padding: 14px 18px;
}
[data-testid="stMetricLabel"] p {color: #64748B; font-weight: 600;}
.hero {
  background: linear-gradient(120deg, #EDE9FE 0%, #DBEAFE 50%, #D1FAE5 100%);
  border-radius: 20px; padding: 22px 28px; margin-bottom: 18px;
}
.hero h1 {margin: 0; font-size: 1.9rem; color: #334155;}
.hero p {margin: 4px 0 0; color: #64748B;}
.insight {
  background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 5px solid #A78BFA;
  border-radius: 12px; padding: 10px 16px; margin-bottom: 8px; color: #334155;
}
.group-title {font-weight: 700; color: #7C3AED; margin: 14px 0 2px;}
.subj {padding-top: 30px; font-weight: 600; color: #334155;}
.netbox {padding-top: 30px; color: #64748B;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------- yardımcılar
def secret(name: str, default=None):
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:  # secrets.toml hiç yoksa
        pass
    return os.environ.get(name, default)


@st.cache_resource
def get_db(url: str | None) -> Database:
    # Adres değişince (Secrets güncellenince) yeni bağlantı kurulur
    return Database(url)


RAW_DB_URL = secret("DATABASE_URL")
try:
    db = get_db(clean_database_url(RAW_DB_URL))
except Exception as exc:  # yanlış şifre, yanlış adres vb.
    st.error("Veritabanına bağlanılamadı. Streamlit → Settings → Secrets'taki DATABASE_URL değerini kontrol et "
             "(şifre görünür halde mi kopyalandı, adresin tamamı alındı mı?).")
    st.caption(f"Teknik ayrıntı: {type(exc).__name__}: {str(exc).splitlines()[0][:200] if str(exc) else ''}")
    st.stop()
TEACHER_USERNAME = normalize_username(secret("TEACHER_USERNAME", "ogretmen"))
TEACHER_PASSWORD = secret("TEACHER_PASSWORD", "")
SIGNUP_CODE = secret("KAYIT_KODU", "")


def today() -> date:
    try:
        return datetime.now(ZoneInfo("Europe/Istanbul")).date()
    except Exception:
        return date.today()


def hero(title: str, subtitle: str = ""):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def fmt(v, digits=2):
    return "–" if v is None or pd.isna(v) else f"{v:.{digits}f}"


def flash(msg: str, kind: str = "success"):
    st.session_state["flash"] = (kind, msg)


def show_flash():
    if "flash" in st.session_state:
        kind, msg = st.session_state.pop("flash")
        getattr(st, kind)(msg)


def logout():
    for k in list(st.session_state.keys()):
        del st.session_state[k]


def go(page: str, **state):
    """Buton callback'i: sayfa değiştirir."""
    st.session_state["nav"] = page
    for k, v in state.items():
        st.session_state[k] = v


# ---------------------------------------------------------------------------- giriş / kayıt
def page_login():
    hero("📈 YKS Net Takip", "Denemelerini gir, gelişimini grafiklerle izle.")
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("Giriş yap")
        with st.form("login"):
            username = st.text_input("Kullanıcı adı")
            password = st.text_input("Şifre", type="password")
            ok = st.form_submit_button("Giriş", type="primary", use_container_width=True)
        if ok:
            uname = normalize_username(username)
            if TEACHER_PASSWORD and uname == TEACHER_USERNAME and check_plain_secret(password, TEACHER_PASSWORD):
                st.session_state["user"] = {"teacher": True, "full_name": "Öğretmen"}
                st.rerun()
            user = db.get_user_by_username(uname)
            if user and verify_password(password, user["password_hash"]):
                st.session_state["user"] = {"teacher": False, "id": user["id"]}
                st.rerun()
            st.error("Kullanıcı adı veya şifre hatalı.")
    with right:
        st.subheader("Kayıt ol")
        with st.form("signup"):
            full_name = st.text_input("Ad soyad")
            username = st.text_input("Kullanıcı adı", help="Giriş yaparken kullanacaksın. Ör: ayse.yilmaz")
            alan = st.selectbox("Alanın", list(ALANLAR), format_func=lambda a: f"{ALANLAR[a]} ({a})")
            p1 = st.text_input("Şifre", type="password")
            p2 = st.text_input("Şifre (tekrar)", type="password")
            code = st.text_input("Kayıt kodu", help="Öğretmeninin verdiği kod") if SIGNUP_CODE else ""
            ok = st.form_submit_button("Hesap oluştur", use_container_width=True)
        if ok:
            uname = normalize_username(username)
            errors = [e for e in (validate_username(uname), validate_password(p1)) if e]
            if not full_name.strip():
                errors.append("Ad soyad boş olamaz.")
            if p1 != p2:
                errors.append("Şifreler aynı değil.")
            if SIGNUP_CODE and not check_plain_secret(code.strip(), SIGNUP_CODE):
                errors.append("Kayıt kodu hatalı.")
            if uname == TEACHER_USERNAME or db.get_user_by_username(uname):
                errors.append("Bu kullanıcı adı alınmış.")
            if errors:
                for e in errors:
                    st.error(e)
            else:
                uid = db.create_user(uname, " ".join(full_name.split()), hash_password(p1), alan)
                st.session_state["user"] = {"teacher": False, "id": uid}
                flash(f"Hoş geldin {full_name.split()[0]}! İlk denemeni ekleyerek başlayabilirsin.")
                st.session_state["nav"] = "➕ Deneme Ekle"
                st.rerun()


# ---------------------------------------------------------------------------- panel
def render_dashboard(user: dict, df_all: pd.DataFrame, key: str = "me", own: bool = True):
    exam_type = st.radio("Sınav", ["TYT", "AYT"], horizontal=True, key=f"{key}_type",
                         label_visibility="collapsed")
    df = df_all[df_all["exam_type"] == exam_type]
    if df.empty:
        st.info(f"Henüz {exam_type} denemesi yok." + (" **➕ Deneme Ekle** sayfasından ekleyebilirsin." if own else ""))
        return

    with st.expander("🔎 Filtrele (tarih aralığı, yayın)"):
        c1, c2 = st.columns(2)
        dmin, dmax = df["exam_date"].min().date(), df["exam_date"].max().date()
        rng = c1.date_input("Tarih aralığı", value=(dmin, dmax), min_value=dmin, max_value=dmax,
                            format="DD.MM.YYYY", key=f"{key}_{exam_type}_rng")
        pubs_all = sorted(df["publisher"].unique(), key=str.casefold)
        sel = c2.multiselect("Yayınlar", pubs_all, default=pubs_all, key=f"{key}_{exam_type}_pubs")
    if isinstance(rng, (tuple, list)) and len(rng) == 2:
        df = df[(df["exam_date"].dt.date >= rng[0]) & (df["exam_date"].dt.date <= rng[1])]
    df = df[df["publisher"].isin(sel)]
    if df.empty:
        st.warning("Bu filtrelerle eşleşen deneme yok.")
        return

    summary = an.exam_summary(df)
    stats = an.subject_stats(df, exam_type)
    pubs = an.publisher_stats(summary)
    target = user.get(f"target_{exam_type.lower()}")
    k = an.kpis(summary)
    max_q = exam_question_total(exam_type, list(df["subject"].unique()))

    m = st.columns(5)
    m[0].metric("Deneme", k["count"])
    m[1].metric("Son net", fmt(k["last"]),
                delta=None if k["last_delta"] is None else f"{k['last_delta']:+.2f}")
    m[2].metric("Ortalama", fmt(k["mean"]))
    m[3].metric("En iyi", fmt(k["best"]), help=k["best_label"])
    m[4].metric("Trend (net/ay)", "–" if k["trend"] is None else f"{k['trend']:+.1f}",
                help="Tüm denemelere oturtulan doğrunun eğimi. En az 3 deneme gerekir.")

    notes = an.insights(summary, stats, pubs, target)
    if notes:
        st.markdown("".join(f'<div class="insight">{n}</div>' for n in notes_to_html(notes)),
                    unsafe_allow_html=True)

    tabs = st.tabs(["📈 Gidiş", "📚 Ders ders", "🏷️ Yayınlar", "🧭 Güçlü / zayıf", "🗂️ Isı haritası"])
    groups = [g for g in dict.fromkeys(SUBJECT_INFO[s]["group"] for s, *_ in SUBJECTS[exam_type])
              if g in summary.columns]

    with tabs[0]:
        st.markdown(f"##### Toplam {exam_type} netin")
        st.plotly_chart(charts.total_net_timeline(summary, target, max_q), use_container_width=True)
        if len(groups) > 1:
            st.markdown("##### Test bazında netler")
            st.plotly_chart(charts.group_timeline(summary, groups), use_container_width=True)

    with tabs[1]:
        subj_keys = stats["subject"].tolist()
        subj = st.selectbox("Ders", subj_keys, format_func=lambda s: SUBJECT_INFO[s]["name"],
                            key=f"{key}_{exam_type}_subj")
        row = stats.set_index("subject").loc[subj]
        c = st.columns(4)
        c[0].metric("Ortalama net", fmt(row["Ort. net"]), help=f"{SUBJECT_INFO[subj]['questions']} soru üzerinden")
        c[1].metric("Son net", fmt(row["Son net"]))
        c[2].metric("İsabet", f"%{fmt(row['İsabet %'], 0)}", help="İşaretlediğin soruların yüzde kaçı doğru")
        tr = row["Trend (net/ay)"]
        c[3].metric("Trend (net/ay)", "–" if tr is None or pd.isna(tr) else f"{tr:+.1f}")
        st.plotly_chart(charts.subject_detail(df[df["subject"] == subj], subj), use_container_width=True)
        st.markdown("##### Tüm dersler")
        show = stats.drop(columns=["subject", "Ort. doğru", "Ort. yanlış", "Ort. boş"])
        st.dataframe(show, hide_index=True, use_container_width=True, column_config={
            c: st.column_config.NumberColumn(format="%.2f") for c in ("Ort. net", "Son net", "En iyi")
        } | {
            c: st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100)
            for c in ("Başarı %", "İsabet %", "Boş %")
        } | {"Trend (net/ay)": st.column_config.NumberColumn(format="%+.2f")})

    with tabs[2]:
        if summary["publisher"].nunique() < 2:
            st.info("Yayınları karşılaştırmak için en az iki farklı yayının denemesini gir.")
        st.markdown("##### Yayınlara göre ortalama net")
        st.caption("Çizgiler o yayındaki en düşük ve en yüksek netini gösterir.")
        st.plotly_chart(charts.publisher_bars(pubs, summary["net"].mean()), use_container_width=True)
        st.markdown("##### Zaman içinde yayınlar")
        st.plotly_chart(charts.publisher_timeline(summary), use_container_width=True)
        st.dataframe(pubs, hide_index=True, use_container_width=True, column_config={
            c: st.column_config.NumberColumn(format="%.2f")
            for c in ("Ort. net", "En düşük", "En yüksek", "Son net")
        } | {"Genel ort. farkı": st.column_config.NumberColumn(format="%+.2f")})
        pub = st.selectbox("Yayın detayı: ders bazında", pubs["Yayın"].tolist(), key=f"{key}_{exam_type}_pub")
        p_stats = an.subject_stats(df[df["publisher"] == pub], exam_type)
        cmp = p_stats[["Ders", "Ort. net"]].merge(
            stats[["Ders", "Ort. net"]], on="Ders", suffixes=(f" ({pub})", " (genel)"))
        cmp["Fark"] = cmp.iloc[:, 1] - cmp.iloc[:, 2]
        st.dataframe(cmp, hide_index=True, use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.2f") for c in cmp.columns[1:]})

    with tabs[3]:
        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("##### Derslere göre başarı")
            st.caption("Ortalama netin, o dersin soru sayısına oranı.")
            st.plotly_chart(charts.success_bars(stats), use_container_width=True)
        with c2:
            radar = charts.radar_last_vs_avg(df, stats)
            if radar:
                st.markdown("##### Son deneme vs. ortalaman")
                st.plotly_chart(radar, use_container_width=True)
        st.markdown("##### Doğru / yanlış / boş dağılımı (ortalama)")
        st.plotly_chart(charts.dyb_breakdown(stats), use_container_width=True)

    with tabs[4]:
        st.markdown("##### Her denemede her dersin neti")
        st.caption("Renk, netin soru sayısına oranını gösterir: pembe düşük, yeşil yüksek.")
        st.plotly_chart(charts.heatmap(df, stats), use_container_width=True)


def notes_to_html(notes):
    """Basit **kalın** işaretlemesini HTML'e çevirir."""
    import html
    import re
    return [re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(n)) for n in notes]


# ---------------------------------------------------------------------------- deneme girişi
def page_entry(user: dict):
    edit_id = st.session_state.get("edit_exam_id")
    exam = db.get_exam(user["id"], edit_id) if edit_id else None
    if edit_id and not exam:
        st.session_state.pop("edit_exam_id", None)
        edit_id = None
    hero("✏️ Denemeyi düzenle" if exam else "➕ Deneme ekle",
         "Her ders için doğru ve yanlış sayını gir; boş ve net otomatik hesaplanır.")
    show_flash()

    v = st.session_state.setdefault("form_v", 0)
    K = lambda name: f"f{v}_{edit_id or 'new'}_{name}"  # noqa: E731

    c1, c2 = st.columns([1, 1])
    exam_type = c1.radio("Sınav türü", ["TYT", "AYT"], horizontal=True, key=K("type"),
                         index=["TYT", "AYT"].index(exam["exam_type"]) if exam else 0)
    exam_date = c2.date_input("Deneme tarihi", key=K("date"), format="DD.MM.YYYY", max_value=today(),
                              value=pd.to_datetime(exam["exam_date"]).date() if exam else today())

    c3, c4 = st.columns([1, 1])
    past = db.publishers(user["id"])
    NEW = "➕ Yeni yayın yaz…"
    if past:
        opts = past + [NEW]
        idx = opts.index(exam["publisher"]) if exam and exam["publisher"] in opts else 0
        choice = c3.selectbox("Yayın", opts, index=idx, key=K("pubsel"),
                              help="Aynı yayını hep aynı şekilde seçersen yayın analizi düzgün çalışır.")
        publisher = c3.text_input("Yeni yayının adı", key=K("pubnew")) if choice == NEW else choice
    else:
        publisher = c3.text_input("Yayın", key=K("pubnew"), placeholder="Ör: 3D, Bilgi Sarmal, Özdebir")
    name = c4.text_input("Deneme adı / numarası", key=K("name"), value=(exam["name"] or "") if exam else "",
                         placeholder="Ör: Türkiye Geneli 3")

    # Hangi dersler gösterilecek
    all_keys = [k for k, *_ in SUBJECTS[exam_type]]
    if exam_type == "TYT":
        keys = all_keys
    else:
        base = set(ALAN_AYT_SUBJECTS.get(user["alan"], all_keys))
        if exam and exam["exam_type"] == "AYT":
            base |= set(exam["scores"])
        show_all = st.toggle("Alanım dışındaki AYT derslerini de göster", key=K("showall"),
                             value=False)
        keys = all_keys if show_all else [k for k in all_keys if k in base]
        st.caption("AYT'de doğru ve yanlışı 0 bırakılan dersler bu denemede çözülmemiş sayılır ve kaydedilmez.")

    scores, errors = {}, []
    current_group = None
    for key in keys:
        info = SUBJECT_INFO[key]
        if info["group"] != current_group:
            current_group = info["group"]
            st.markdown(f'<div class="group-title">{current_group}</div>', unsafe_allow_html=True)
        prev = exam["scores"].get(key, (0, 0)) if exam and exam["exam_type"] == exam_type else (0, 0)
        cols = st.columns([2.2, 1.4, 1.4, 2])
        cols[0].markdown(f'<div class="subj">{info["name"]} <span style="color:#94A3B8">({info["questions"]} soru)</span></div>',
                         unsafe_allow_html=True)
        d = cols[1].number_input("Doğru", 0, info["questions"], int(prev[0]), 1, key=K(f"{key}_d"))
        y = cols[2].number_input("Yanlış", 0, info["questions"], int(prev[1]), 1, key=K(f"{key}_y"))
        b = info["questions"] - d - y
        if b < 0:
            cols[3].markdown(f'<div class="netbox" style="color:#E11D48">⚠️ {info["questions"]} soruyu aşıyor</div>',
                             unsafe_allow_html=True)
            errors.append(f"{info['name']}: doğru + yanlış ({d + y}) soru sayısını ({info['questions']}) aşıyor.")
        else:
            cols[3].markdown(f'<div class="netbox">Boş {b} · <b style="color:#7C3AED">Net {net(d, y):.2f}</b></div>',
                             unsafe_allow_html=True)
        if exam_type == "TYT" or d or y:
            scores[key] = (d, y)

    total = sum(net(d, y) for d, y in scores.values())
    st.divider()
    st.markdown(f"### Toplam {exam_type} net: **{total:.2f}**")

    publisher = normalize_publisher(publisher)
    if not publisher:
        errors.append("Yayın adını gir.")
    if not scores:
        errors.append("En az bir dersin doğru/yanlış sayısını gir.")

    b1, b2 = st.columns([1, 4])
    if b1.button("💾 Kaydet", type="primary", use_container_width=True):
        if errors:
            for e in errors:
                st.error(e)
        else:
            # Aynı yayının farklı büyük/küçük harf yazımlarını birleştir
            for p in past:
                if p.casefold() == publisher.casefold():
                    publisher = p
                    break
            db.save_exam(user["id"], exam_type, exam_date, publisher, normalize_publisher(name),
                         scores, exam_id=edit_id)
            flash(f"Deneme kaydedildi: {publisher} {name} — {total:.2f} net ✅")
            st.session_state["form_v"] = v + 1
            st.session_state.pop("edit_exam_id", None)
            st.rerun()
    if exam:
        b2.button("Vazgeç", on_click=go, args=("📋 Denemelerim",), kwargs={"edit_exam_id": None})


# ---------------------------------------------------------------------------- deneme listesi
def page_exams(user: dict, df_all: pd.DataFrame, own: bool = True):
    if df_all.empty:
        st.info("Henüz deneme yok.")
        return
    rows = []
    for et in ("TYT", "AYT"):
        s = an.exam_summary(df_all[df_all["exam_type"] == et])
        if not s.empty:
            rows.append(s.assign(exam_type=et))
    summary = pd.concat(rows).sort_values(["exam_date", "exam_id"], ascending=False)
    table = summary[["exam_id", "exam_date", "exam_type", "publisher", "name", "correct", "wrong", "blank", "net"]]
    table = table.rename(columns={"exam_date": "Tarih", "exam_type": "Sınav", "publisher": "Yayın", "name": "Deneme",
                                  "correct": "D", "wrong": "Y", "blank": "B", "net": "Net"})
    st.dataframe(table.drop(columns="exam_id"), hide_index=True, use_container_width=True, column_config={
        "Tarih": st.column_config.DateColumn(format="DD.MM.YYYY"),
        "Net": st.column_config.NumberColumn(format="%.2f"),
    })
    st.download_button("⬇️ Tüm netleri indir (CSV)",
                       df_all.drop(columns=["user_id"]).to_csv(index=False).encode("utf-8-sig"),
                       file_name="yks_netler.csv", mime="text/csv")

    st.markdown("#### Deneme detayı")
    labels = {r.exam_id: f"{r.exam_date:%d.%m.%Y} · {r.exam_type} · {r.publisher} {r.name} — {r.net:.2f} net"
              for r in summary.itertuples()}
    exam_id = st.selectbox("Deneme seç", list(labels), format_func=labels.get, key=f"detail_{user['id']}")
    d = df_all[df_all["exam_id"] == exam_id]
    detail = d[["subject_name", "group", "questions", "correct", "wrong", "blank", "net"]].rename(columns={
        "subject_name": "Ders", "group": "Test", "questions": "Soru", "correct": "Doğru",
        "wrong": "Yanlış", "blank": "Boş", "net": "Net"})
    st.dataframe(detail, hide_index=True, use_container_width=True,
                 column_config={"Net": st.column_config.NumberColumn(format="%.2f")})
    if own:
        c1, c2, c3 = st.columns([1, 1.4, 3])
        c1.button("✏️ Düzenle", on_click=go, args=("➕ Deneme Ekle",), kwargs={"edit_exam_id": exam_id},
                  use_container_width=True)
        sure = c3.checkbox("Silmek istediğime eminim", key=f"sure_{exam_id}")
        if c2.button("🗑️ Sil", disabled=not sure, use_container_width=True):
            db.delete_exam(user["id"], exam_id)
            flash("Deneme silindi.")
            st.rerun()


# ---------------------------------------------------------------------------- hesap
def page_account(user: dict):
    hero("⚙️ Hesabım", f"@{user['username']}")
    show_flash()
    with st.form("profile"):
        full_name = st.text_input("Ad soyad", user["full_name"])
        alan = st.selectbox("Alan", list(ALANLAR), index=list(ALANLAR).index(user["alan"]),
                            format_func=lambda a: f"{ALANLAR[a]} ({a})")
        c1, c2 = st.columns(2)
        t_tyt = c1.number_input("Hedef TYT net (isteğe bağlı)", 0.0, 120.0,
                                float(user["target_tyt"] or 0), 0.5)
        t_ayt = c2.number_input("Hedef AYT net (isteğe bağlı)", 0.0, 80.0,
                                float(user["target_ayt"] or 0), 0.5)
        if st.form_submit_button("Kaydet", type="primary"):
            db.update_user_profile(user["id"], " ".join(full_name.split()) or user["full_name"], alan,
                                   t_tyt or None, t_ayt or None)
            flash("Bilgilerin güncellendi.")
            st.rerun()
    st.markdown("#### Şifre değiştir")
    with st.form("pw"):
        old = st.text_input("Mevcut şifre", type="password")
        p1 = st.text_input("Yeni şifre", type="password")
        p2 = st.text_input("Yeni şifre (tekrar)", type="password")
        if st.form_submit_button("Şifreyi değiştir"):
            err = validate_password(p1)
            if not verify_password(old, user["password_hash"]):
                st.error("Mevcut şifre hatalı.")
            elif err:
                st.error(err)
            elif p1 != p2:
                st.error("Yeni şifreler aynı değil.")
            else:
                db.update_password(user["id"], hash_password(p1))
                flash("Şifren değiştirildi.")
                st.rerun()


# ---------------------------------------------------------------------------- öğretmen
def teacher_app():
    pages = ["👥 Sınıf özeti", "🔍 Öğrenci incele", "🛠️ Öğrenci yönetimi"]
    with st.sidebar:
        st.markdown("### 👩‍🏫 Öğretmen paneli")
        page = st.radio("Sayfa", pages, key="tnav", label_visibility="collapsed")
        st.button("Çıkış yap", on_click=logout, use_container_width=True)
        if not db.is_postgres:
            if not RAW_DB_URL:
                why = "Secrets'ta DATABASE_URL bulunamadı (satırın adı tam olarak DATABASE_URL olmalı)."
            else:
                why = ("DATABASE_URL bulundu ama içinde postgresql:// ile başlayan bir adres yok. "
                       "Neon'dan adresin tamamını kopyaladığından emin ol.")
            st.warning("Kalıcı veritabanı bağlı değil; veriler uygulama yeniden başlayınca silinir. " + why)
        else:
            st.success("✅ Veritabanı bağlı (Neon)")
    users = db.list_users()
    df_all = db.scores_frame()
    show_flash()

    if page == pages[0]:
        hero("👥 Sınıf özeti", f"{len(users)} öğrenci · {df_all['exam_id'].nunique() if not df_all.empty else 0} deneme")
        if not users:
            st.info("Henüz kayıtlı öğrenci yok. Uygulamanın linkini öğrencilerine gönder, kendileri kayıt olsun.")
            return
        ov = an.class_overview(df_all, users)
        st.dataframe(ov.drop(columns=["id"]), hide_index=True, use_container_width=True, column_config={
            **{c: st.column_config.NumberColumn(format="%.2f")
               for c in ("Son TYT", "Ort. TYT", "Son AYT", "Ort. AYT")},
            **{c: st.column_config.NumberColumn(format="%+.2f") for c in ("TYT trend/ay", "AYT trend/ay")},
            "Son deneme": st.column_config.DateColumn(format="DD.MM.YYYY"),
        })
        c1, c2 = st.columns(2)
        if ov["Ort. TYT"].notna().any():
            c1.markdown("##### Ortalama TYT net")
            c1.plotly_chart(charts.class_bars(ov, "Ort. TYT"), use_container_width=True)
        if ov["Ort. AYT"].notna().any():
            c2.markdown("##### Ortalama AYT net")
            c2.plotly_chart(charts.class_bars(ov, "Ort. AYT"), use_container_width=True)
        if not df_all.empty:
            st.download_button("⬇️ Tüm sınıfın netlerini indir (CSV)",
                               df_all.merge(pd.DataFrame(users)[["id", "full_name"]], left_on="user_id",
                                            right_on="id").drop(columns=["id"]).to_csv(index=False).encode("utf-8-sig"),
                               file_name="sinif_netler.csv", mime="text/csv")

    elif page == pages[1]:
        if not users:
            st.info("Henüz kayıtlı öğrenci yok.")
            return
        names = {u["id"]: f"{u['full_name']} (@{u['username']}, {u['alan']})" for u in users}
        uid = st.selectbox("Öğrenci", list(names), format_func=names.get)
        u = db.get_user(uid)
        hero(f"🔍 {u['full_name']}", f"{ALANLAR[u['alan']]} · @{u['username']}")
        sub = df_all[df_all["user_id"] == uid] if not df_all.empty else df_all
        t1, t2 = st.tabs(["📊 Gelişim", "📋 Denemeler"])
        with t1:
            render_dashboard(u, sub, key=f"t{uid}", own=False)
        with t2:
            page_exams(u, sub, own=False)

    else:
        hero("🛠️ Öğrenci yönetimi", "Şifresini unutan öğrenciye yeni şifre ver ya da hesabı sil.")
        if not users:
            st.info("Henüz kayıtlı öğrenci yok.")
            return
        names = {u["id"]: f"{u['full_name']} (@{u['username']})" for u in users}
        uid = st.selectbox("Öğrenci", list(names), format_func=names.get, key="manage_uid")
        with st.form("reset"):
            p = st.text_input("Yeni şifre", type="password")
            if st.form_submit_button("Şifreyi sıfırla", type="primary"):
                err = validate_password(p)
                if err:
                    st.error(err)
                else:
                    db.update_password(uid, hash_password(p))
                    flash(f"{names[uid]} için şifre güncellendi.")
                    st.rerun()
        st.markdown("#### Hesabı sil")
        sure = st.checkbox("Bu öğrencinin hesabını ve tüm denemelerini kalıcı olarak silmek istiyorum.",
                           key=f"del_{uid}")
        if st.button("🗑️ Hesabı sil", disabled=not sure):
            db.delete_user(uid)
            flash("Öğrenci hesabı silindi.")
            st.rerun()


# ---------------------------------------------------------------------------- öğrenci
def student_app(user_id: int):
    user = db.get_user(user_id)
    if not user:
        logout()
        st.rerun()
    pages = ["📊 Gelişimim", "➕ Deneme Ekle", "📋 Denemelerim", "⚙️ Hesabım"]
    st.session_state.setdefault("nav", pages[0])
    with st.sidebar:
        st.markdown(f"### 👋 {user['full_name']}")
        st.caption(f"{ALANLAR[user['alan']]} · @{user['username']}")
        page = st.radio("Sayfa", pages, key="nav", label_visibility="collapsed")
        st.button("Çıkış yap", on_click=logout, use_container_width=True)
    if page != pages[1] and "edit_exam_id" in st.session_state:
        st.session_state.pop("edit_exam_id")

    if page == pages[0]:
        hero("📊 Gelişimim", "Netlerinin zaman içindeki değişimi, ders ve yayın analizleri.")
        show_flash()
        render_dashboard(user, db.scores_frame(user_id))
    elif page == pages[1]:
        page_entry(user)
    elif page == pages[2]:
        hero("📋 Denemelerim", "Girdiğin tüm denemeler. Bir denemeyi seçip düzenleyebilir ya da silebilirsin.")
        show_flash()
        page_exams(user, db.scores_frame(user_id))
    else:
        page_account(user)


# ---------------------------------------------------------------------------- giriş noktası
current = st.session_state.get("user")
if not current:
    page_login()
elif current.get("teacher"):
    teacher_app()
else:
    student_app(current["id"])
