"""Plotly figures for the dashboard.

Colour roles (validated reference palette, light mode):
  28-day = slot 1 blue, 7-day = slot 3 aqua. Aqua is below 3:1 contrast on white,
  so every point carries a visible value label. Estimated values use a hatched
  fill / open marker; cross-series references are drawn grey and never joined to
  a different series with a solid line.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from .calculations import M30_CHARACTERISTIC_MPA
from .predictor import ESTIMATED, INTERPOLATED, MEASURED, Prediction

C_28 = "#257de0"
C_7 = "#00b894"
C_REF = "#8a94a6"
TEXT = "#1e293b"
TEXT_2 = "#5b6576"
GRID = "#e6e9ef"
SURFACE = "#ffffff"
CATEGORICAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]

KIND_LABEL = {MEASURED: "measured", INTERPOLATED: "interpolated", ESTIMATED: "estimated"}


def _layout(fig: go.Figure, title: str, x_title: str | None = None, y_title: str | None = None,
            height: int = 330) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=TEXT), x=0, xanchor="left"),
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=20, t=50, b=10),
        font=dict(family="Inter, Segoe UI, sans-serif", color=TEXT_2, size=12),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, font=dict(color=TEXT)),
        hoverlabel=dict(bgcolor=SURFACE, font=dict(color=TEXT)),
    )
    fig.update_xaxes(title=x_title, gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(title=y_title, gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def _m30_trace(fig: go.Figure, x0: float, x1: float) -> None:
    """M30 reference as a legend entry (avoids an annotation colliding with data labels)."""
    fig.add_trace(go.Scatter(
        x=[x0, x1], y=[M30_CHARACTERISTIC_MPA] * 2, mode="lines", name="M30 reference (30 MPa)",
        line=dict(color=C_REF, width=1, dash="dash"), hoverinfo="skip",
    ))


def _m30_line(fig: go.Figure) -> None:
    fig.add_hline(
        y=M30_CHARACTERISTIC_MPA, line=dict(color=C_REF, width=1, dash="dash"),
        annotation_text="30 MPa (M30 reference)", annotation_position="top left",
        annotation_font=dict(color=TEXT_2, size=11),
    )


# 1 ---------------------------------------------------------------------------
def age_comparison_bar(pred: Prediction) -> go.Figure:
    labels, values, patterns, texts, hovers = [], [], [], [], []
    for age, value, kind in (("7-day", pred.strength_7, pred.kind_7), ("28-day", pred.strength_28, pred.kind_28)):
        if value is None:
            continue
        labels.append(age)
        values.append(value)
        patterns.append("/" if kind == ESTIMATED else "")
        texts.append(f"{value:.2f} MPa" + (" (est.)" if kind == ESTIMATED else ""))
        hovers.append(f"{age}: {value:.2f} MPa<br>{KIND_LABEL.get(kind, kind)}")
    fig = go.Figure(go.Bar(
        x=labels, y=values, text=texts, textposition="outside", textfont=dict(color=TEXT),
        marker=dict(color=C_28, line=dict(color=C_28, width=1), pattern=dict(shape=patterns, fgcolor=SURFACE)),
        hovertext=hovers, hoverinfo="text", width=0.45, showlegend=False,
    ))
    if pred.strength_7 is None:
        fig.add_annotation(text="7-day: experimental data unavailable", xref="paper", yref="paper",
                           x=0, y=1.02, showarrow=False, font=dict(color=TEXT_2, size=11), xanchor="left")
    _m30_line(fig)
    _layout(fig, "Predicted strength: 7-day vs 28-day", None, "Compressive strength (MPa)")
    fig.update_yaxes(range=[0, max(values + [M30_CHARACTERISTIC_MPA]) * 1.2])
    return fig


# 2 ---------------------------------------------------------------------------
def cda_effect_chart(cda_df: pd.DataFrame, pred: Prediction | None) -> go.Figure:
    df = cda_df.sort_values("cda_percent")
    fig = go.Figure()
    for col, name, color in (("strength_28_days", "28-day", C_28), ("strength_7_days", "7-day", C_7)):
        fig.add_trace(go.Scatter(
            x=df["cda_percent"], y=df[col], name=f"{name} (Table 7.2)", mode="lines+markers+text",
            line=dict(color=color, width=2), marker=dict(size=9, color=color, line=dict(color=SURFACE, width=2)),
            text=[f"{v:.2f}" for v in df[col]], textposition="top center", textfont=dict(color=TEXT, size=10),
            hovertemplate="CDA %{x}%<br>" + name + ": %{y:.2f} MPa<extra>measured</extra>",
        ))
    if pred is not None and pred.ok and pred.fibre_percent == 0:
        for value, kind, color, name in ((pred.strength_28, pred.kind_28, C_28, "28-day"),
                                         (pred.strength_7, pred.kind_7, C_7, "7-day")):
            fig.add_trace(go.Scatter(
                x=[pred.cda_percent], y=[value], mode="markers", name=f"Your mix ({name}, {KIND_LABEL[kind]})",
                marker=dict(symbol="diamond", size=16, color=color, line=dict(color=TEXT, width=2)),
                hovertemplate=f"Your mix<br>CDA %{{x:g}}%<br>{name}: %{{y:.2f}} MPa<extra>{KIND_LABEL[kind]}</extra>",
            ))
    _m30_trace(fig, 0, 20)
    _layout(fig, "Effect of CDA replacement (0% fibre)", "CDA replacement (% of cement mass)",
            "Compressive strength (MPa)", height=380)
    fig.update_layout(legend=dict(orientation="v", y=0.02, yanchor="bottom", x=0.01, xanchor="left",
                                  bgcolor="rgba(255,255,255,0.85)"))
    fig.update_yaxes(range=[0, 38])
    return fig


# 3 ---------------------------------------------------------------------------
def fibre_effect_chart(fibre_df: pd.DataFrame, ref_28: float, pred: Prediction | None) -> go.Figure:
    fib = fibre_df[(fibre_df["cda_percent"] == 10) & (fibre_df["fibre_percent"] > 0)].sort_values("fibre_percent")
    control = fibre_df[(fibre_df["cda_percent"] == 0) & (fibre_df["fibre_percent"] == 0)]
    fig = go.Figure()
    # cross-series connector (dotted) - visually separate from the measured series
    fig.add_trace(go.Scatter(
        x=[0, fib["fibre_percent"].iloc[0]], y=[ref_28, fib["strength_28_days"].iloc[0]],
        mode="lines", line=dict(color=C_REF, width=2, dash="dot"), showlegend=False, hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=fib["fibre_percent"], y=fib["strength_28_days"], mode="lines+markers+text",
        name="28-day, 10% CDA + fibre (Table 7.5)", line=dict(color=C_28, width=2),
        marker=dict(size=9, color=C_28, line=dict(color=SURFACE, width=2)),
        text=[f"{v:.2f}" for v in fib["strength_28_days"]], textposition="top center",
        textfont=dict(color=TEXT, size=10),
        hovertemplate="Fibre %{x}%<br>28-day: %{y:.2f} MPa<extra>measured</extra>",
    ))
    fig.add_trace(go.Scatter(
        x=[0], y=[ref_28], mode="markers+text", name="10% CDA, 0% fibre (Table 7.2, other series)",
        marker=dict(size=11, symbol="circle-open", color=C_REF, line=dict(width=2)),
        text=[f"{ref_28:.2f}"], textposition="bottom right", textfont=dict(color=TEXT, size=10),
        hovertemplate="Table 7.2 reference<br>%{y:.2f} MPa<extra>cross-series</extra>",
    ))
    if not control.empty:
        v = float(control["strength_28_days"].iloc[0])
        fig.add_trace(go.Scatter(
            x=[0], y=[v], mode="markers+text", name="Control, 0% CDA (Table 7.5) - not a 10% CDA mix",
            marker=dict(size=10, symbol="square", color=C_REF, line=dict(color=SURFACE, width=2)),
            text=[f"{v:.2f}"], textposition="top right", textfont=dict(color=TEXT, size=10),
            hovertemplate="Table 7.5 control (0% CDA, 0% fibre)<br>%{y:.2f} MPa<extra></extra>",
        ))
    if pred is not None and pred.ok and pred.fibre_percent and pred.fibre_percent > 0:
        fig.add_trace(go.Scatter(
            x=[pred.fibre_percent], y=[pred.strength_28], mode="markers",
            name=f"Your mix (28-day, {KIND_LABEL[pred.kind_28]})",
            marker=dict(symbol="diamond", size=16, color=C_28, line=dict(color=TEXT, width=2)),
            hovertemplate="Your mix<br>Fibre %{x:g}%<br>28-day: %{y:.2f} MPa<extra></extra>",
        ))
    _m30_trace(fig, -0.15, 2.2)
    _layout(fig, "Effect of Palmyra fibre at 10% CDA (28-day)", "Palmyra fibre (% by volume)",
            "Compressive strength (MPa)", height=380)
    fig.update_layout(legend=dict(orientation="v", y=0.02, yanchor="bottom", x=0.01, xanchor="left",
                                  bgcolor="rgba(255,255,255,0.85)"))
    fig.update_yaxes(range=[0, 38])
    fig.update_xaxes(range=[-0.15, 2.2])
    return fig


# 4 ---------------------------------------------------------------------------
def composition_donut(quantities: dict[str, float]) -> go.Figure:
    parts = [
        ("Coarse aggregate", quantities["coarse_aggregate"]),
        ("Fine aggregate", quantities["fine_aggregate"]),
        ("Cement", quantities["cement"]),
        ("Water", quantities["water"]),
        ("Cow dung ash", quantities["cda_kg"]),
        ("Palmyra fibre", quantities["fibre_kg"]),
    ]
    colors = dict(zip([p[0] for p in parts], CATEGORICAL))
    parts = [p for p in parts if p[1] > 0]
    total = sum(v for _, v in parts)
    fig = go.Figure(go.Pie(
        labels=[p[0] for p in parts], values=[p[1] for p in parts], hole=0.6, sort=False,
        marker=dict(colors=[colors[p[0]] for p in parts], line=dict(color=SURFACE, width=2)),
        textinfo="label+percent", textposition="outside", textfont=dict(color=TEXT, size=11),
        hovertemplate="%{label}: %{value:.2f} kg/m³ (%{percent})<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{total:,.1f}</b><br>kg/m³", showarrow=False, font=dict(color=TEXT, size=14))
    _layout(fig, "Material composition per m³")
    fig.update_layout(showlegend=False, margin=dict(l=40, r=40, t=50, b=30))
    return fig
