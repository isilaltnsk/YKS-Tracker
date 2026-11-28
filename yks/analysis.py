"""Net analizleri: deneme özetleri, trendler, ders ve yayın istatistikleri."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import SUBJECT_INFO, SUBJECTS


def exam_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Deneme başına bir satır: toplam doğru/yanlış/boş/net ve test grubu netleri."""
    if df.empty:
        return pd.DataFrame(columns=["exam_id", "exam_date", "publisher", "name", "correct",
                                     "wrong", "blank", "questions", "net"])
    base = (
        df.groupby(["exam_id", "exam_type", "exam_date", "publisher", "name"], as_index=False)
        [["correct", "wrong", "blank", "questions", "net"]].sum()
    )
    groups = df.pivot_table(index="exam_id", columns="group", values="net", aggfunc="sum")
    out = base.merge(groups, left_on="exam_id", right_index=True, how="left")
    out = out.sort_values(["exam_date", "exam_id"]).reset_index(drop=True)
    out["label"] = out.apply(_exam_label, axis=1)
    out["rolling"] = out["net"].rolling(3, min_periods=1).mean()
    return out


def _exam_label(row) -> str:
    d = row["exam_date"].strftime("%d.%m.%Y")
    return f"{row['publisher']} {row['name']}".strip() + f" · {d}"


def trend_per_month(dates: pd.Series, values: pd.Series) -> float | None:
    """Doğrusal trend eğimi, 30 günde kaç net değişim. En az 3 deneme ve 2 farklı gün gerekir."""
    if len(values) < 3:
        return None
    x = (pd.to_datetime(dates) - pd.to_datetime(dates).min()).dt.days.to_numpy(dtype=float)
    if np.ptp(x) == 0:
        return None
    slope = np.polyfit(x, values.to_numpy(dtype=float), 1)[0]
    return float(slope * 30)


def trend_line(dates: pd.Series, values: pd.Series):
    if len(values) < 3:
        return None
    d = pd.to_datetime(dates)
    x = (d - d.min()).dt.days.to_numpy(dtype=float)
    if np.ptp(x) == 0:
        return None
    m, b = np.polyfit(x, values.to_numpy(dtype=float), 1)
    xs = np.array([x.min(), x.max()])
    return [d.min(), d.max()], (m * xs + b).tolist()


def kpis(summary: pd.DataFrame) -> dict:
    if summary.empty:
        return {}
    last = summary.iloc[-1]
    prev = summary.iloc[-2] if len(summary) > 1 else None
    best_idx = summary["net"].idxmax()
    return {
        "count": len(summary),
        "last": float(last["net"]),
        "last_delta": float(last["net"] - prev["net"]) if prev is not None else None,
        "mean": float(summary["net"].mean()),
        "best": float(summary.loc[best_idx, "net"]),
        "best_label": summary.loc[best_idx, "label"],
        "trend": trend_per_month(summary["exam_date"], summary["net"]),
        "last3": float(summary["net"].tail(3).mean()),
    }


def subject_stats(df: pd.DataFrame, exam_type: str) -> pd.DataFrame:
    """Ders başına: ortalama/son/en iyi net, başarı %, isabet %, boş %, trend."""
    order = [k for k, *_ in SUBJECTS[exam_type]]
    rows = []
    for key in order:
        s = df[df["subject"] == key].sort_values(["exam_date", "exam_id"])
        if s.empty:
            continue
        q = SUBJECT_INFO[key]["questions"]
        attempted = s["correct"].sum() + s["wrong"].sum()
        rows.append({
            "subject": key,
            "Ders": SUBJECT_INFO[key]["name"],
            "Test": SUBJECT_INFO[key]["group"],
            "Soru": q,
            "Deneme": len(s),
            "Ort. net": s["net"].mean(),
            "Son net": s["net"].iloc[-1],
            "En iyi": s["net"].max(),
            "Başarı %": 100 * s["net"].mean() / q,
            "İsabet %": 100 * s["correct"].sum() / attempted if attempted else np.nan,
            "Boş %": 100 * s["blank"].sum() / (q * len(s)),
            "Ort. doğru": s["correct"].mean(),
            "Ort. yanlış": s["wrong"].mean(),
            "Ort. boş": s["blank"].mean(),
            "Trend (net/ay)": trend_per_month(s["exam_date"], s["net"]),
        })
    return pd.DataFrame(rows)


def publisher_stats(summary: pd.DataFrame) -> pd.DataFrame:
    if summary.empty:
        return pd.DataFrame()
    g = summary.groupby("publisher")["net"]
    out = pd.DataFrame({
        "Deneme": g.size(),
        "Ort. net": g.mean(),
        "En düşük": g.min(),
        "En yüksek": g.max(),
        "Son net": g.last(),
    })
    overall = summary["net"].mean()
    out["Genel ort. farkı"] = out["Ort. net"] - overall
    return out.sort_values("Ort. net", ascending=False).reset_index().rename(
        columns={"publisher": "Yayın"})


def insights(summary: pd.DataFrame, stats: pd.DataFrame, pubs: pd.DataFrame,
             target: float | None = None) -> list[str]:
    """Panelin üstünde gösterilecek kısa, öğrenciye dönük yorumlar."""
    notes: list[str] = []
    if summary.empty:
        return notes
    k = kpis(summary)
    if k["trend"] is not None:
        if k["trend"] > 0.5:
            notes.append(f"📈 Netlerin yükseliyor: ayda ortalama **+{k['trend']:.1f} net** artış var.")
        elif k["trend"] < -0.5:
            notes.append(f"📉 Son dönemde netlerin düşüşte (ayda **{k['trend']:.1f} net**). Hangi derste kaybettiğine aşağıdan bak.")
        else:
            notes.append("➡️ Netlerin şu an yatay seyrediyor.")
    if len(summary) >= 4:
        diff = k["last3"] - summary["net"].iloc[:-3].mean()
        if abs(diff) >= 1:
            word = "üstünde" if diff > 0 else "altında"
            notes.append(f"Son 3 denemenin ortalaması, önceki denemelerin **{abs(diff):.1f} net {word}**.")
    if target:
        gap = target - k["last3"]
        if gap > 0:
            notes.append(f"🎯 Hedefine (**{target:g} net**) son 3 deneme ortalamasına göre **{gap:.1f} net** kaldı.")
        else:
            notes.append(f"🎯 Son 3 deneme ortalaman hedefinin (**{target:g} net**) üstünde, harika!")
    if not stats.empty and len(stats) >= 2:
        strong = stats.loc[stats["Başarı %"].idxmax()]
        weak = stats.loc[stats["Başarı %"].idxmin()]
        notes.append(f"💪 En güçlü dersin **{strong['Ders']}** (%{strong['Başarı %']:.0f} başarı), "
                     f"en çok gelişime açık dersin **{weak['Ders']}** (%{weak['Başarı %']:.0f}).")
        tr = stats.dropna(subset=["Trend (net/ay)"])
        if not tr.empty:
            up = tr.loc[tr["Trend (net/ay)"].idxmax()]
            if up["Trend (net/ay)"] > 0.3:
                notes.append(f"🚀 En hızlı gelişen ders: **{up['Ders']}** (ayda +{up['Trend (net/ay)']:.1f} net).")
            down = tr.loc[tr["Trend (net/ay)"].idxmin()]
            if down["Trend (net/ay)"] < -0.3:
                notes.append(f"⚠️ **{down['Ders']}** dersinde düşüş var (ayda {down['Trend (net/ay)']:.1f} net).")
        acc = stats.dropna(subset=["İsabet %"])
        acc = acc[acc["Ort. yanlış"] >= 1]
        if not acc.empty:
            low = acc.loc[acc["İsabet %"].idxmin()]
            if low["İsabet %"] < 75:
                notes.append(f"🎲 **{low['Ders']}** dersinde işaretlediklerinin yalnızca %{low['İsabet %']:.0f}'i doğru; "
                             "emin olmadığın soruları boş bırakmak netini artırabilir.")
    if pubs is not None and len(pubs) >= 2 and (pubs["Deneme"] >= 2).sum() >= 2:
        p = pubs[pubs["Deneme"] >= 2]
        hard = p.loc[p["Ort. net"].idxmin()]
        easy = p.loc[p["Ort. net"].idxmax()]
        notes.append(f"📚 Yayınlar arasında en düşük ortalaman **{hard['Yayın']}** ({hard['Ort. net']:.1f}), "
                     f"en yüksek **{easy['Yayın']}** ({easy['Ort. net']:.1f}) denemelerinde.")
    return notes


def class_overview(df_all: pd.DataFrame, users: list[dict]) -> pd.DataFrame:
    """Öğretmen paneli: öğrenci başına özet."""
    rows = []
    for u in users:
        d = df_all[df_all["user_id"] == u["id"]]
        row = {"id": u["id"], "Öğrenci": u["full_name"], "Kullanıcı adı": u["username"],
               "Alan": u["alan"], "Deneme sayısı": d["exam_id"].nunique()}
        for et in ("TYT", "AYT"):
            s = exam_summary(d[d["exam_type"] == et])
            row[f"Son {et}"] = float(s["net"].iloc[-1]) if not s.empty else np.nan
            row[f"Ort. {et}"] = float(s["net"].mean()) if not s.empty else np.nan
            row[f"{et} trend/ay"] = trend_per_month(s["exam_date"], s["net"]) if not s.empty else None
        row["Son deneme"] = d["exam_date"].max() if not d.empty else pd.NaT
        rows.append(row)
    return pd.DataFrame(rows)
