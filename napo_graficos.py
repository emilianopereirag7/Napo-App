"""Gráficos interactivos (Plotly) con la identidad visual de Lepo."""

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
# que en Lepo significan suba y baja). El orden no cambia: el activo siempre es azul.
COLORES_COMPARACION = ["#338CED", "#E76624", "#00A888"]


def _c() -> dict:
    """Colores del tema elegido (claro u oscuro)."""
    import napo_tema

    return napo_tema.colores()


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


def _rgba(hex_color: str, alfa: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alfa})"


def grafico_comparacion(rend: pd.DataFrame):
    """Rendimiento acumulado, estilo terminal: activo destacado con sombreado, referencias más finas,
    mira en cruz, punto y etiqueta del valor final de cada línea (sin pisarse). Una sola escala, en %."""
    fig = go.Figure()
    finales = []
    for i, nombre in enumerate(rend.columns):
        color = COLORES_COMPARACION[i % len(COLORES_COMPARACION)]
        serie = rend[nombre]
        principal = i == 0
        fig.add_trace(go.Scatter(
            x=serie.index, y=serie.values, mode="lines", name=nombre,
            line=dict(color=color, width=2.6 if principal else 1.7, shape="spline", smoothing=0.3),
            fill="tozeroy" if principal else None, fillcolor=_rgba(color, 0.10) if principal else None,
            hovertemplate=f"<b>{nombre}</b> %{{y:+.2f}}%<extra></extra>",
        ))
        fig.add_trace(go.Scatter(  # punto final, con aro del color del fondo para separarlo de la línea
            x=[serie.index[-1]], y=[serie.iloc[-1]], mode="markers", showlegend=False, hoverinfo="skip",
            marker=dict(size=9, color=color, line=dict(color=_c()["fondo"], width=2)),
        ))
        finales.append((float(serie.iloc[-1]), color, serie.index[-1]))

    # Etiquetas del valor final: si dos quedan muy cerca, se separan para que no se pisen.
    rango = float(rend.max().max() - rend.min().min()) or 1.0
    ultimo_y = None
    for valor, color, x in sorted(finales, key=lambda f: f[0], reverse=True):
        y = valor if ultimo_y is None or ultimo_y - valor >= rango * 0.07 else ultimo_y - rango * 0.07
        ultimo_y = y
        fig.add_annotation(
            x=x, y=y, text=f"<b>{valor:+.1f}%</b>".replace(".", ","), showarrow=False, xanchor="left", xshift=10,
            font=dict(color=_c()["texto"], size=12), bgcolor=_c()["tarjeta"], bordercolor=color, borderwidth=1.5, borderpad=3,
        )
    fig.add_hline(y=0, line=dict(color="#475569", width=1, dash="dot"))
    eje = dict(showspikes=True, spikemode="across", spikesnap="cursor", spikedash="dot",
               spikecolor="#64748B", spikethickness=1)
    fig.update_layout(
        height=420,
        margin=dict(l=46, r=74, t=40, b=28),  # izquierda: eje en %; derecha: etiquetas finales
        paper_bgcolor=_c()["fondo_grafico"],  # oscuro: fondo real (la mira en cruz no sale con borde blanco); claro: transparente
        plot_bgcolor=_c()["fondo_grafico"],
        font=dict(family="Inter, sans-serif", color=_c()["texto2"], size=12),
        hovermode="x unified",
        separators=",.",
        hoverlabel=dict(bgcolor=_c()["tarjeta"], bordercolor=_c()["borde"], font=dict(color=_c()["texto"], size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.03, x=0, font=dict(color=_c()["texto"], size=12.5),
                    itemclick="toggleothers", itemdoubleclick="toggle"),
        xaxis=dict(showgrid=False, linecolor=BORDER_SUBTLE, tickformat="%d/%m", hoverformat="%d/%m/%Y",
                   range=[rend.index[0], rend.index[-1] + pd.Timedelta(days=2)], **eje),  # margen para el punto final
        yaxis=dict(gridcolor=_c()["grilla"], zeroline=False, side="left", ticksuffix="%",
                   tickformat="+.0f", **eje),
        dragmode=False,
    )
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    return fig


def metricas_comparacion(rend: pd.DataFrame) -> list[dict]:
    """Por serie: rendimiento del período, mejor y peor momento, volatilidad anualizada y caída máxima."""
    salida = []
    for i, nombre in enumerate(rend.columns):
        nivel = 1 + rend[nombre] / 100
        diarios = nivel.pct_change().dropna()
        salida.append({
            "nombre": nombre,
            "color": COLORES_COMPARACION[i % len(COLORES_COMPARACION)],
            "rendimiento": float(rend[nombre].iloc[-1]),
            "mejor": float(rend[nombre].max()),
            "peor": float(rend[nombre].min()),
            "volatilidad": float(diarios.std() * (252 ** 0.5) * 100) if len(diarios) >= 5 else None,
            "caida_max": float(((nivel / nivel.cummax()) - 1).min() * 100),
        })
    return salida


COLORES_DOLAR = {"Oficial": "#64748B", "MEP": "#4058F2", "CCL": "#00A888", "Blue": "#E76624"}


def grafico_dolares(df: pd.DataFrame):
    """Cotización de venta de cada dólar, en pesos. Etiqueta con el último valor al final de cada línea."""
    fig = go.Figure()
    for nombre in df.columns:
        serie = df[nombre].dropna()
        if serie.empty:
            continue
        color = COLORES_DOLAR.get(nombre, "#4058F2")
        fig.add_trace(go.Scatter(x=serie.index, y=serie.values, mode="lines", name=nombre,
                                 line=dict(color=color, width=2.4 if nombre == "MEP" else 1.8),
                                 hovertemplate=f"<b>{nombre}</b> $ %{{y:,.0f}}<extra></extra>"))
    fig.update_layout(
        height=360, margin=dict(l=56, r=16, t=36, b=28),
        paper_bgcolor=_c()["fondo_grafico"], plot_bgcolor=_c()["fondo_grafico"],
        font=dict(family="Inter, sans-serif", color=_c()["texto2"], size=12),
        hovermode="x unified", separators=",.",
        hoverlabel=dict(bgcolor=_c()["tarjeta"], bordercolor=_c()["borde"], font=dict(color=_c()["texto"], size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=_c()["texto"], size=12.5)),
        xaxis=dict(showgrid=False, linecolor=BORDER_SUBTLE, tickformat="%d/%m", hoverformat="%d/%m/%Y"),
        yaxis=dict(gridcolor=_c()["grilla"], zeroline=False, tickprefix="$ ", tickformat=",.0f"),
        dragmode=False,
    )
    return fig


def grafico_riesgo_pais(serie: pd.Series):
    """Riesgo país en puntos básicos: línea con área suave."""
    fig = go.Figure(go.Scatter(
        x=serie.index, y=serie.values, mode="lines", name="Riesgo país",
        line=dict(color="#4058F2", width=2.4), fill="tozeroy", fillcolor=_rgba("#4058F2", 0.08),
        hovertemplate="<b>%{y:,.0f} pb</b><extra></extra>"))
    bajo, alto = float(serie.min()), float(serie.max())
    margen = max((alto - bajo) * 0.15, 20)
    fig.update_layout(
        height=300, margin=dict(l=56, r=16, t=16, b=28), showlegend=False,
        paper_bgcolor=_c()["fondo_grafico"], plot_bgcolor=_c()["fondo_grafico"],
        font=dict(family="Inter, sans-serif", color=_c()["texto2"], size=12), hovermode="x unified", separators=",.",
        hoverlabel=dict(bgcolor=_c()["tarjeta"], bordercolor=_c()["borde"], font=dict(color=_c()["texto"], size=12)),
        xaxis=dict(showgrid=False, linecolor=BORDER_SUBTLE, tickformat="%m/%y", hoverformat="%d/%m/%Y"),
        yaxis=dict(gridcolor=_c()["grilla"], zeroline=False, ticksuffix=" pb", tickformat=",.0f",
                   range=[max(0, bajo - margen), alto + margen]),
        dragmode=False,
    )
    return fig
