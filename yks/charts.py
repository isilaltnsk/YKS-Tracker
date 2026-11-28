"""Plotly grafikleri (pastel tema)."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .analysis import trend_line
from .config import COLORS, PALETTE, SUBJECT_INFO

FONT = dict(family="Inter, 'Segoe UI', sans-serif", color=COLORS["ink"], size=13)


def _style(fig: go.Figure, height=380, legend=True) -> go.Figure:
    fig.update_layout(
        height=height,
        font=FONT,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=40, b=10),
        hoverlabel=dict(bgcolor="white", font_size=13),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#EEF2F7", zeroline=False)
    return fig


def total_net_timeline(summary: pd.DataFrame, target: float | None, max_q: int) -> go.Figure:
    fig = go.Figure()
    custom = summary[["publisher", "name", "correct", "wrong", "blank"]].to_numpy()
    fig.add_trace(go.Scatter(
        x=summary["exam_date"], y=summary["net"], mode="lines+markers", name="Toplam net",
        line=dict(color=COLORS["lav"], width=3, shape="spline", smoothing=0.6),
        marker=dict(size=10, color="white", line=dict(color=COLORS["lav"], width=3)),
        fill="tozeroy", fillcolor="rgba(167,139,250,0.12)",
        customdata=custom,
        hovertemplate=("<b>%{customdata[0]} %{customdata[1]}</b><br>%{x|%d.%m.%Y}<br>"
                       "Net: <b>%{y:.2f}</b><br>D %{customdata[2]} · Y %{customdata[3]} · B %{customdata[4]}"
                       "<extra></extra>"),
    ))
    if len(summary) >= 3:
        fig.add_trace(go.Scatter(
            x=summary["exam_date"], y=summary["rolling"], mode="lines", name="3 deneme ortalaması",
            line=dict(color=COLORS["mint"], width=2.5, dash="dot"),
            hovertemplate="3'lü ort.: %{y:.2f}<extra></extra>",
        ))
    tl = trend_line(summary["exam_date"], summary["net"])
    if tl:
        fig.add_trace(go.Scatter(
            x=tl[0], y=tl[1], mode="lines", name="Trend",
            line=dict(color=COLORS["rose"], width=2, dash="dash"), hoverinfo="skip",
        ))
    if target:
        fig.add_hline(y=target, line=dict(color=COLORS["peach"], width=2, dash="longdash"),
                      annotation_text=f"Hedef {target:g}", annotation_position="top left",
                      annotation_font_color=COLORS["mute"])
    top = max([max_q * 0.25, summary["net"].max() * 1.15, (target or 0) * 1.08])
    fig.update_yaxes(title="Net", range=[min(0, summary["net"].min() - 2), min(max_q, top)])
    fig.update_xaxes(tickformat="%d.%m.%y")
    return _style(fig, height=420)


def group_timeline(summary: pd.DataFrame, groups: list[str]) -> go.Figure:
    long = summary.melt(id_vars=["exam_date", "label"], value_vars=groups,
                        var_name="Test", value_name="Net").dropna()
    fig = px.line(long, x="exam_date", y="Net", color="Test", markers=True,
                  color_discrete_sequence=PALETTE, hover_data={"label": True, "exam_date": False})
    fig.update_traces(line=dict(width=2.6), marker=dict(size=8), line_shape="spline")
    fig.update_xaxes(title=None, tickformat="%d.%m.%y")
    return _style(fig)


def subject_detail(df_subject: pd.DataFrame, subject_key: str) -> go.Figure:
    s = df_subject.sort_values(["exam_date", "exam_id"])
    q = SUBJECT_INFO[subject_key]["questions"]
    x = s["exam_date"].dt.strftime("%d.%m.%y") + "<br>" + s["publisher"]
    dup = x.duplicated(keep=False)
    x = x.where(~dup, x + " " + s["name"].where(s["name"] != "", "#" + s["exam_id"].astype(str)))
    fig = go.Figure()
    for col, label, color in (("correct", "Doğru", COLORS["mint"]),
                              ("wrong", "Yanlış", COLORS["rose"]),
                              ("blank", "Boş", "#E2E8F0")):
        fig.add_trace(go.Bar(x=x, y=s[col], name=label, marker_color=color,
                             hovertemplate=f"{label}: %{{y}}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=s["net"], name="Net", mode="lines+markers",
                             line=dict(color=COLORS["lav"], width=3),
                             marker=dict(size=9, color="white", line=dict(color=COLORS["lav"], width=3)),
                             hovertemplate="Net: <b>%{y:.2f}</b><extra></extra>"))
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_yaxes(range=[min(0, s["net"].min() - 1), q + 0.5], title=f"Soru ({q})")
    return _style(fig)


def success_bars(stats: pd.DataFrame) -> go.Figure:
    s = stats.sort_values("Başarı %")
    colors = [COLORS["rose"] if v < 40 else COLORS["peach"] if v < 60 else
              COLORS["sky"] if v < 75 else COLORS["mint"] for v in s["Başarı %"]]
    fig = go.Figure(go.Bar(
        x=s["Başarı %"], y=s["Ders"], orientation="h", marker_color=colors,
        text=[f"%{v:.0f}  ·  {n:.1f}/{q}" for v, n, q in zip(s["Başarı %"], s["Ort. net"], s["Soru"])],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
    ))
    fig.update_xaxes(range=[min(0, s["Başarı %"].min() - 5), 118], title="Ortalama net / soru sayısı (%)")
    return _style(fig, height=max(260, 46 * len(s)), legend=False)


def dyb_breakdown(stats: pd.DataFrame) -> go.Figure:
    s = stats.copy()
    fig = go.Figure()
    for col, label, color in (("Ort. doğru", "Doğru", COLORS["mint"]),
                              ("Ort. yanlış", "Yanlış", COLORS["rose"]),
                              ("Ort. boş", "Boş", "#E2E8F0")):
        pct = 100 * s[col] / s["Soru"]
        fig.add_trace(go.Bar(y=s["Ders"], x=pct, name=label, orientation="h", marker_color=color,
                             customdata=s[col],
                             hovertemplate=f"{label}: %{{customdata:.1f}} soru (%{{x:.0f}}%)<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(range=[0, 100], ticksuffix="%")
    fig.update_yaxes(autorange="reversed")
    return _style(fig, height=max(260, 46 * len(s)))


def radar_last_vs_avg(df: pd.DataFrame, stats: pd.DataFrame) -> go.Figure | None:
    if len(stats) < 3:
        return None
    last_id = df.sort_values(["exam_date", "exam_id"])["exam_id"].iloc[-1]
    last = df[df["exam_id"] == last_id].set_index("subject")
    cats = stats["Ders"].tolist()
    avg = stats["Başarı %"].tolist()
    lastv = [100 * last.loc[k, "net"] / SUBJECT_INFO[k]["questions"] if k in last.index else None
             for k in stats["subject"]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=avg + avg[:1], theta=cats + cats[:1], name="Ortalaman",
                                  fill="toself", line=dict(color=COLORS["sky"], width=2),
                                  fillcolor="rgba(147,197,253,0.25)"))
    fig.add_trace(go.Scatterpolar(r=lastv + lastv[:1], theta=cats + cats[:1], name="Son deneme",
                                  fill="toself", line=dict(color=COLORS["lav"], width=2.5),
                                  fillcolor="rgba(167,139,250,0.25)"))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)",
                                 radialaxis=dict(range=[0, 100], ticksuffix="%", gridcolor="#E2E8F0"),
                                 angularaxis=dict(gridcolor="#E2E8F0")))
    return _style(fig, height=420)


def heatmap(df: pd.DataFrame, stats: pd.DataFrame) -> go.Figure:
    d = df.copy()
    d["pct"] = 100 * d["net"] / d["questions"]
    d["col"] = d["exam_date"].dt.strftime("%d.%m.%y") + " · " + d["publisher"] + " #" + d["exam_id"].astype(str)
    order_cols = d.sort_values(["exam_date", "exam_id"])["col"].unique()
    pv = d.pivot_table(index="subject_name", columns="col", values="pct", aggfunc="mean")
    pv = pv.reindex(index=stats["Ders"].tolist(), columns=order_cols)
    nets = d.pivot_table(index="subject_name", columns="col", values="net", aggfunc="mean")
    nets = nets.reindex(index=pv.index, columns=pv.columns)
    xlabels = [c.rsplit(" #", 1)[0] for c in pv.columns]
    fig = go.Figure(go.Heatmap(
        z=pv.to_numpy(), x=list(range(len(xlabels))), y=pv.index,
        text=nets.round(1).to_numpy(), texttemplate="%{text}",
        colorscale=[[0, "#FBCFE8"], [0.45, "#FDE68A"], [0.7, "#BFDBFE"], [1, "#86DCC0"]],
        zmin=0, zmax=100, colorbar=dict(title="%", ticksuffix="%"),
        customdata=[xlabels] * len(pv.index),
        hovertemplate="%{y}<br>%{customdata}<br>Net: %{text} (%{z:.0f}%)<extra></extra>",
        xgap=3, ygap=3,
    ))
    fig.update_xaxes(tickvals=list(range(len(xlabels))), ticktext=xlabels, tickangle=-35)
    fig.update_yaxes(autorange="reversed")
    return _style(fig, height=max(280, 44 * len(pv.index) + 120), legend=False)


def publisher_bars(pubs: pd.DataFrame, overall: float) -> go.Figure:
    p = pubs.sort_values("Ort. net")
    fig = go.Figure(go.Bar(
        x=p["Ort. net"], y=p["Yayın"], orientation="h",
        marker_color=[PALETTE[i % len(PALETTE)] for i in range(len(p))],
        error_x=dict(type="data", symmetric=False, array=p["En yüksek"] - p["Ort. net"],
                     arrayminus=p["Ort. net"] - p["En düşük"], color="#CBD5E1", thickness=1.5),
        text=[f"{v:.1f}  ({n} deneme)" for v, n in zip(p["Ort. net"], p["Deneme"])],
        textposition="inside", insidetextanchor="start",
        hovertemplate="%{y}<br>Ortalama: %{x:.2f}<extra></extra>",
    ))
    fig.add_vline(x=overall, line=dict(color=COLORS["mute"], dash="dot"),
                  annotation_text=f"Genel ort. {overall:.1f}", annotation_font_color=COLORS["mute"])
    return _style(fig, height=max(260, 52 * len(p)), legend=False)


def publisher_timeline(summary: pd.DataFrame) -> go.Figure:
    fig = px.scatter(summary, x="exam_date", y="net", color="publisher", size=[14] * len(summary),
                     size_max=14, color_discrete_sequence=PALETTE,
                     hover_data={"name": True, "exam_date": "|%d.%m.%Y", "net": ":.2f"},
                     labels={"publisher": "Yayın", "net": "Net", "exam_date": "Tarih", "name": "Deneme"})
    fig.add_trace(go.Scatter(x=summary["exam_date"], y=summary["net"], mode="lines",
                             line=dict(color="#E2E8F0", width=1.5), showlegend=False, hoverinfo="skip"))
    fig.data = fig.data[-1:] + fig.data[:-1]
    fig.update_xaxes(title=None, tickformat="%d.%m.%y")
    return _style(fig)


def class_bars(overview: pd.DataFrame, col: str) -> go.Figure:
    o = overview.dropna(subset=[col]).sort_values(col)
    fig = go.Figure(go.Bar(x=o[col], y=o["Öğrenci"], orientation="h",
                           marker_color=COLORS["lav"] if "TYT" in col else COLORS["sky"],
                           text=o[col].round(1), textposition="outside", cliponaxis=False))
    return _style(fig, height=max(240, 40 * len(o)), legend=False)
