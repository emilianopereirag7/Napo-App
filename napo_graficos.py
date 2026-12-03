"""Gráficos interactivos (Plotly) con la identidad visual de NAPO."""

import pandas as pd
import plotly.graph_objects as go

from napo_config import (
    BG_CARD_ALT, BG_DARK, BORDER_SUBTLE, KLEIN_BLUE, KLEIN_BLUE_DARK, KLEIN_BLUE_LIGHT, TEXT_PRIMARY,
    TEXT_SECONDARY, YOSHI_GREEN, YOSHI_ORANGE, YOSHI_RED,
)


def grafico_precio(df: pd.DataFrame, tipo: str):
    """Gráfico interactivo (línea o velas) con los colores de la marca."""
    fig = go.Figure()
    if tipo == "Velas":
        fig.add_trace(
            go.Candlestick(
                x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
                increasing_line_color=YOSHI_GREEN, decreasing_line_color=YOSHI_RED,
                name="Precio",
            )
        )
        minimo, maximo = float(df["Low"].min()), float(df["High"].max())
    else:
        fig.add_trace(
            go.Scatter(
                x=df.index, y=df["Close"], mode="lines", name="Cierre",
                line=dict(color=KLEIN_BLUE_LIGHT, width=2.2),
                fill="tozeroy", fillcolor="rgba(37, 99, 235, 0.12)",
                hovertemplate="%{y:,.2f}<extra></extra>",
            )
        )
        minimo, maximo = float(df["Close"].min()), float(df["Close"].max())
    margen = (maximo - minimo) * 0.08 or maximo * 0.02
    fig.update_layout(
        height=380,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT_SECONDARY, size=12),
        hovermode="x unified",
        showlegend=False,
        separators=",.",
        hoverlabel=dict(bgcolor=BG_CARD_ALT, bordercolor=BORDER_SUBTLE, font=dict(color=TEXT_PRIMARY)),
        xaxis=dict(showgrid=False, rangeslider=dict(visible=False), linecolor=BORDER_SUBTLE),
        yaxis=dict(
            gridcolor=BORDER_SUBTLE, zeroline=False, side="right", tickformat=",.2f",
            range=[minimo - margen, maximo + margen],
        ),
    )
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    return fig


# Escalones de color del mapa de calor: pocos y bien distintos (verde sube, rojo baja).
ESCALONES_HEATMAP = [
    # (variación mínima inclusive, color, etiqueta de la leyenda)
    (2.5, "#16A34A", "Sube más de 2,5%"),
    (0.25, "#166534", "Sube"),
    (-0.25, "#334155", "Casi sin cambios"),
    (-2.5, "#991B1B", "Baja"),
    (float("-inf"), "#DC2626", "Baja más de 2,5%"),
]


def color_variacion(var: float) -> str:
    """Color discreto para una variación diaria (en %)."""
    try:
        v = float(var)
    except (TypeError, ValueError):
        return ESCALONES_HEATMAP[2][1]
    if v != v:  # NaN
        return ESCALONES_HEATMAP[2][1]
    for minimo, color, _ in ESCALONES_HEATMAP:
        if v >= minimo:
            return color
    return ESCALONES_HEATMAP[-1][1]


def leyenda_heatmap_html() -> str:
    """Leyenda de colores del mapa de calor (HTML simple, de mayor suba a mayor baja)."""
    items = "".join(
        f'<span style="display:inline-flex;align-items:center;margin:2px 12px 2px 0;font-size:12px;color:{TEXT_SECONDARY};">'
        f'<span style="width:12px;height:12px;border-radius:3px;background:{color};display:inline-block;margin-right:6px;"></span>'
        f"{etiqueta}</span>"
        for _, color, etiqueta in ESCALONES_HEATMAP
    )
    return f'<div style="margin:4px 0 8px 0;">{items}</div>'


def grafico_heatmap(df: pd.DataFrame, tamano: str = "monto"):
    """Mapa de calor agrupado por sector, estilo broker.

    tamano: "monto" (celdas proporcionales al monto operado) o "igual" (todas del mismo tamaño).
    Espera columnas Ticker, Activo, Sector (opcional), Variación (%) y Monto (M $) (opcional).
    """
    ids, labels, parents, values, colores, textos, hovers = [], [], [], [], [], [], []
    sectores: dict[str, list[int]] = {}
    for i, fila in df.reset_index(drop=True).iterrows():
        valor = fila["Sector"] if "Sector" in df.columns else None
        sector = str(valor).strip() if pd.notna(valor) and str(valor).strip() else "Otros"
        sectores.setdefault(sector, []).append(i)

    for sector, indices in sectores.items():
        id_sector = f"sector::{sector}"
        suma = 0.0
        hijos = []
        for i in indices:
            fila = df.iloc[i]
            if tamano == "monto" and "Monto (M $)" in df.columns:
                try:
                    peso = max(float(fila["Monto (M $)"]), 1.0)
                except (TypeError, ValueError):
                    peso = 1.0
            else:
                peso = 1.0
            suma += peso
            var = float(fila["Variación (%)"])
            hijos.append((str(fila["Ticker"]), peso, var, str(fila.get("Activo", fila["Ticker"]))))
        ids.append(id_sector)
        labels.append(sector)
        parents.append("")
        values.append(suma)
        colores.append(BG_CARD_ALT)
        textos.append(f"<b>{sector}</b>")
        hovers.append(sector)
        for ticker, peso, var, nombre in hijos:
            ids.append(ticker)
            labels.append(ticker)
            parents.append(id_sector)
            values.append(peso)
            colores.append(color_variacion(var))
            textos.append(f"<b>{ticker}</b><br>{var:+.2f}%".replace(".", ","))
            hovers.append(f"<b>{ticker}</b> · {nombre}<br>{var:+.2f}%".replace(".", ","))

    n = len(df)
    fig = go.Figure(
        go.Treemap(
            ids=ids,
            labels=labels,
            parents=parents,
            values=values,
            branchvalues="total",
            text=textos,
            textinfo="text",
            hovertext=hovers,
            hoverinfo="text",
            textfont=dict(size=16 if n <= 15 else 13 if n <= 40 else 11, color="#FFFFFF"),
            pathbar=dict(visible=False),
            tiling=dict(pad=2),
            marker=dict(
                colors=colores,
                pad=dict(t=24, l=3, r=3, b=3),
                line=dict(width=2, color=BG_DARK),
            ),
            root_color=BG_DARK,
        )
    )
    fig.update_layout(
        height=560 if n > 12 else 380,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        uniformtext=dict(minsize=9, mode="hide"),
        separators=",.",
    )
    return fig


def grafico_composicion(df: pd.DataFrame):
    """Dona con el peso de cada activo de la cartera."""
    paleta = [KLEIN_BLUE_LIGHT, KLEIN_BLUE, "#60A5FA", KLEIN_BLUE_DARK, "#93C5FD", YOSHI_GREEN, YOSHI_ORANGE,
              "#94A3B8", "#64748B"]
    fig = go.Figure(
        go.Pie(
            labels=df["ticker"],
            values=df["valor"],
            hole=0.58,
            sort=False,
            marker=dict(colors=paleta[: len(df)], line=dict(color=BG_DARK, width=2)),
            textinfo="label+percent",
            textfont=dict(color=TEXT_PRIMARY, size=12),
            hovertemplate="<b>%{label}</b><br>%{percent}<extra></extra>",
        )
    )
    fig.update_layout(
        height=320,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        separators=",.",
    )
    return fig


# ---------------------------------------------------------------- comparar rendimientos (Explorador)
# Colores categóricos fijos (paleta validada sobre el fondo oscuro de las tarjetas, sin verde ni rojo,
# que en NAPO significan suba y baja). El orden no cambia: el activo siempre es azul.
COLORES_COMPARACION = ["#338CED", "#E76624", "#00A888"]


def rendimiento_acumulado(series: dict) -> pd.DataFrame:
    """Rendimiento en % desde el primer día en común de todas las series (todas arrancan en 0%).

    series: {nombre: Serie de precios de cierre con índice de fechas}. Las series vacías se descartan.
    """
    validas = {n: s.dropna() for n, s in series.items() if s is not None and len(s.dropna()) >= 2}
    if not validas:
        return pd.DataFrame()
    df = pd.DataFrame(validas).sort_index().ffill().dropna()
    if len(df) < 2:
        return pd.DataFrame()
    return (df / df.iloc[0] - 1) * 100


def grafico_comparacion(rend: pd.DataFrame):
    """Líneas de rendimiento acumulado (una sola escala, en %), con etiqueta al final de cada línea."""
    fig = go.Figure()
    for i, nombre in enumerate(rend.columns):
        color = COLORES_COMPARACION[i % len(COLORES_COMPARACION)]
        serie = rend[nombre]
        fig.add_trace(go.Scatter(
            x=serie.index, y=serie.values, mode="lines", name=nombre,
            line=dict(color=color, width=2),
            hovertemplate=f"{nombre}: %{{y:+.1f}}%<extra></extra>",
        ))
        final = float(serie.iloc[-1])
        fig.add_annotation(  # etiqueta directa al final de la línea (texto en color de texto, no de la serie)
            x=serie.index[-1], y=final, text=f"{final:+.1f}%".replace(".", ","), showarrow=False,
            xanchor="left", xshift=6, font=dict(color=TEXT_PRIMARY, size=12),
        )
    fig.add_hline(y=0, line=dict(color=BORDER_SUBTLE, width=1))
    fig.update_layout(
        height=340,
        margin=dict(l=10, r=58, t=36, b=10),  # a la derecha, lugar para la etiqueta final de cada línea
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT_SECONDARY, size=12),
        hovermode="x unified",
        separators=",.",
        hoverlabel=dict(bgcolor=BG_CARD_ALT, bordercolor=BORDER_SUBTLE, font=dict(color=TEXT_PRIMARY)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=TEXT_PRIMARY, size=12)),
        xaxis=dict(showgrid=False, linecolor=BORDER_SUBTLE, tickformat="%d/%m", hoverformat="%d/%m/%Y"),
        yaxis=dict(gridcolor=BORDER_SUBTLE, zeroline=False, side="left", ticksuffix="%", tickformat="+.0f"),
    )
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    return fig
