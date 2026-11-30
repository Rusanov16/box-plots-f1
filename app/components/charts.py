"""Componentes visuales Plotly reutilizables para SIE-F1."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _laptime_segundos(df: pd.DataFrame) -> pd.Series:
    col = "tiempo_lap" if "tiempo_lap" in df.columns else "LapTime"
    serie = df[col]
    if pd.api.types.is_timedelta64_dtype(serie):
        return serie.dt.total_seconds()
    return serie.apply(lambda v: v.total_seconds() if hasattr(v, "total_seconds") else pd.to_numeric(v, errors="coerce"))


def grafico_ritmo_vueltas(
    laps_df: pd.DataFrame,
    excluir_anomalias: bool = True,
    titulo: str = "Evolución de Ritmo por Vuelta",
) -> go.Figure:
    """Genera gráfico de líneas de tiempo por vuelta con filtro opcional de anomalías."""
    if laps_df is None or laps_df.empty:
        return go.Figure().update_layout(title="Sin datos de vueltas para graficar")

    df = laps_df.copy()
    df["segundos"] = _laptime_segundos(df)
    df = df[df["segundos"].notna() & (df["segundos"] > 0)]

    if excluir_anomalias and "es_anomalia" in df.columns:
        df = df[~df["es_anomalia"].astype(bool)]

    if df.empty:
        return go.Figure().update_layout(title="No hay vueltas válidas tras aplicar el filtro")

    col_vuelta = "numero_vuelta" if "numero_vuelta" in df.columns else "LapNumber"
    col_piloto = "id_piloto" if "id_piloto" in df.columns else "Driver"

    paleta = ["#E11D24", "#1C1C1C"] if df[col_piloto].nunique() == 2 else None
    fig = px.line(
        df,
        x=col_vuelta,
        y="segundos",
        color=col_piloto,
        markers=True,
        color_discrete_sequence=paleta,
        title=titulo,
        labels={col_vuelta: "Número de vuelta", "segundos": "Tiempo (s)", col_piloto: "Piloto"},
    )
    fig.update_layout(
        hovermode="x unified",
        margin=dict(l=12, r=16, t=48, b=85),
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="left", x=0, title_text="", font=dict(size=11)),
        xaxis=dict(fixedrange=True),
        yaxis=dict(fixedrange=True),
    )
    return fig


def grafico_degradacion_stints(degradacion: list[dict]) -> go.Figure:
    """Genera gráfico de barras de degradación (s/vuelta) por piloto y stint."""
    if not degradacion:
        return go.Figure().update_layout(title="Sin stints suficientes para calcular degradación")

    df = pd.DataFrame(degradacion)
    df["etiqueta"] = df["id_piloto"].astype(str) + " - S" + df["stint"].astype(str)
    fig = px.bar(
        df,
        x="etiqueta",
        y="degradacion_s_por_vuelta",
        color="compuesto",
        color_discrete_map=COLORES_PIRELLI,
        title="Degradación Estimada por Stint (s/vuelta)",
        labels={
            "etiqueta": "Piloto / Stint",
            "degradacion_s_por_vuelta": "Degradación (s/vuelta)",
            "compuesto": "Compuesto",
        },
    )
    fig.update_layout(
        margin=dict(l=12, r=16, t=48, b=85),
        legend=dict(orientation="h", yanchor="top", y=-0.25, xanchor="left", x=0, title_text="", font=dict(size=11)),
        xaxis=dict(fixedrange=True),
        yaxis=dict(fixedrange=True),
    )
    return fig


def grafico_mapa_calor_circuito(
    tel_df: pd.DataFrame,
    metrica: str = "speed",
    titulo: str = "Mapa de Calor del Circuito",
) -> go.Figure:
    """Renderiza el trazado `(x, y)` del circuito coloreado por velocidad, acelerador o marcha."""
    if tel_df is None or tel_df.empty or "x" not in tel_df.columns or "y" not in tel_df.columns:
        return go.Figure().update_layout(title="Sin coordenadas de circuito disponibles")

    etiquetas = {
        "speed": ("Velocidad (km/h)", "Turbo"),
        "throttle": ("Acelerador (%)", "Viridis"),
        "n_gear": ("Marcha", "Plasma"),
    }
    label, escala = etiquetas.get(metrica, (metrica, "Turbo"))

    fig = go.Figure(
        data=go.Scatter(
            x=tel_df["x"],
            y=tel_df["y"],
            mode="markers",
            marker=dict(
                size=5,
                color=tel_df[metrica],
                colorscale=escala,
                colorbar=dict(title=label),
                showscale=True,
            ),
            text=[
                f"Vel: {r.speed} km/h | Acel: {r.throttle}% | Marcha: {r.n_gear}"
                for r in tel_df.itertuples(index=False)
            ],
            hoverinfo="text",
        )
    )
    fig.update_layout(
        title=titulo,
        xaxis=dict(visible=False, scaleanchor="y", scaleratio=1),
        yaxis=dict(visible=False),
        margin=dict(l=10, r=10, t=40, b=10),
        height=460,
    )
    return fig


COLORES_PIRELLI = {
    "SOFT": "#E10600",
    "MEDIUM": "#FFD12E",
    "HARD": "#8E949E",
    "INTERMEDIATE": "#43B02A",
    "WET": "#0067AD",
}


def grafico_stints_pirelli(laps_df: pd.DataFrame) -> go.Figure:
    """Gráfico de barras horizontales de stints por piloto con colores oficiales Pirelli."""
    if laps_df is None or laps_df.empty:
        return go.Figure().update_layout(title="Sin datos de stints disponibles")

    col_p = "id_piloto" if "id_piloto" in laps_df.columns else "Driver"
    col_s = "Stint" if "Stint" in laps_df.columns else "stint"
    col_c = "compuesto" if "compuesto" in laps_df.columns else "Compound"
    col_v = "numero_vuelta" if "numero_vuelta" in laps_df.columns else "LapNumber"

    if col_p not in laps_df.columns or col_c not in laps_df.columns:
        return go.Figure().update_layout(title="Faltan columnas de piloto o compuesto")

    df = laps_df.copy()
    if col_s not in df.columns:
        df[col_s] = 1
    df = df.dropna(subset=[col_p, col_c, col_v])
    if df.empty:
        return go.Figure().update_layout(title="Sin stints válidos para graficar")

    stints = (
        df.groupby([col_p, col_s, col_c], as_index=False)
        .agg(vuelta_ini=(col_v, "min"), vuelta_fin=(col_v, "max"), vueltas=(col_v, "count"))
        .sort_values([col_p, col_s])
    )

    fig = go.Figure()
    compuestos_en_leyenda = set()
    for _, row in stints.iterrows():
        comp = str(row[col_c]).upper()
        mostrar_leyenda = comp not in compuestos_en_leyenda
        compuestos_en_leyenda.add(comp)
        fig.add_trace(
            go.Bar(
                y=[str(row[col_p])],
                x=[int(row["vueltas"])],
                base=[int(row["vuelta_ini"]) - 1],
                orientation="h",
                name=comp,
                legendgroup=comp,
                showlegend=mostrar_leyenda,
                marker=dict(color=COLORES_PIRELLI.get(comp, "#888888"), line=dict(color="#111", width=1)),
                hovertemplate=(
                    f"<b>{row[col_p]}</b> — Stint {int(row[col_s])}<br>"
                    f"Compuesto: {comp}<br>Vueltas: {int(row['vuelta_ini'])}–{int(row['vuelta_fin'])} "
                    f"({int(row['vueltas'])} v)<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title="Estrategia de Neumáticos por Piloto",
        barmode="stack",
        xaxis_title="Número de Vuelta",
        yaxis_title="Piloto",
        height=max(420, int(stints[col_p].nunique()) * 26),
        margin=dict(t=48, r=16, l=12, b=75),
        legend=dict(orientation="h", yanchor="top", y=-0.14, xanchor="left", x=0, title_text="", font=dict(size=11)),
        xaxis=dict(fixedrange=True),
        yaxis=dict(fixedrange=True),
    )
    return fig


def grafico_telemetria_vuelta(
    tel1: pd.DataFrame,
    tel2: pd.DataFrame,
    p1: str,
    p2: str,
) -> go.Figure:
    """Compara Velocidad, Acelerador y Freno vs. progreso de vuelta (%) entre dos pilotos."""
    from plotly.subplots import make_subplots

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.5, 0.25, 0.25],
        subplot_titles=("Velocidad (km/h)", "Acelerador (%)", "Freno (%)"),
    )
    for tel, nombre, color in ((tel1, p1, "#E11D24"), (tel2, p2, "#1C1C1C")):
        if tel is None or tel.empty:
            continue
        df = tel.reset_index(drop=True)
        n = len(df)
        prog = [round(100.0 * i / max(1, n - 1), 2) for i in range(n)]
        if "speed" in df.columns:
            fig.add_trace(
                go.Scatter(x=prog, y=df["speed"], mode="lines", name=nombre, line=dict(color=color, width=2)),
                row=1, col=1,
            )
        if "throttle" in df.columns:
            fig.add_trace(
                go.Scatter(x=prog, y=df["throttle"], mode="lines", name=nombre, line=dict(color=color, width=1.8), showlegend=False),
                row=2, col=1,
            )
        if "brake" in df.columns:
            fig.add_trace(
                go.Scatter(x=prog, y=df["brake"], mode="lines", name=nombre, line=dict(color=color, width=1.8), showlegend=False),
                row=3, col=1,
            )

    fig.update_xaxes(title_text="Progreso de vuelta (%)", row=3, col=1, fixedrange=True)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(
        title=f"Telemetría de Vuelta Rápida: {p1} vs {p2}",
        height=540,
        hovermode="x unified",
        margin=dict(l=14, r=14, t=65, b=70),
        legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="left", x=0, title_text="", font=dict(size=11)),
    )
    return fig


def grafico_boxplot_ritmo(
    laps_df: pd.DataFrame,
    excluir_anomalias: bool = True,
) -> go.Figure:
    """Diagrama de caja y bigotes (Box Plot) de distribución de ritmo por piloto."""
    if laps_df is None or laps_df.empty:
        return go.Figure().update_layout(title="Sin datos para distribución de ritmo")

    df = laps_df.copy()
    df["segundos"] = _laptime_segundos(df)
    df = df[df["segundos"].notna() & (df["segundos"] > 0)]
    if excluir_anomalias and "es_anomalia" in df.columns:
        df = df[~df["es_anomalia"].fillna(False)]
    if df.empty:
        return go.Figure().update_layout(title="Sin vueltas válidas para Box Plot")

    col_p = "id_piloto" if "id_piloto" in df.columns else "Driver"
    orden = df.groupby(col_p)["segundos"].median().sort_values().index.tolist()
    fig = px.box(
        df,
        x=col_p,
        y="segundos",
        color=col_p,
        category_orders={col_p: orden},
        points="outliers",
        title="Distribución de Ritmo por Piloto (Box Plots)",
        labels={col_p: "Piloto", "segundos": "Tiempo de vuelta (s)"},
    )
    fig.update_layout(
        showlegend=False,
        margin=dict(l=12, r=16, t=48, b=40),
        xaxis=dict(fixedrange=True),
        yaxis=dict(fixedrange=True),
    )
    return fig


def grafico_gap_pilotos(laps_df: pd.DataFrame, p1: str, p2: str) -> go.Figure:
    """Grafica la diferencia acumulada en segundos vuelta a vuelta entre Piloto 1 y Piloto 2."""
    if laps_df is None or laps_df.empty:
        return go.Figure().update_layout(title="Sin datos para calcular brecha")

    col_p = "id_piloto" if "id_piloto" in laps_df.columns else "Driver"
    col_v = "numero_vuelta" if "numero_vuelta" in laps_df.columns else "LapNumber"
    df = laps_df[laps_df[col_p].isin([p1, p2])].copy()
    df["_s"] = _laptime_segundos(df)
    df = df[df["_s"].notna() & (df["_s"] > 0)]
    if df.empty:
        return go.Figure().update_layout(title="Sin vueltas comunes para calcular brecha")

    piv = df.pivot_table(index=col_v, columns=col_p, values="_s", aggfunc="min").dropna()
    if piv.empty or p1 not in piv.columns or p2 not in piv.columns:
        return go.Figure().update_layout(title="Sin vueltas comunes entre ambos pilotos")

    gap = (piv[p2] - piv[p1]).cumsum().reset_index(name="gap_s")
    fig = go.Figure()
    fig.add_hline(y=0, line_dash="dash", line_color="rgba(28,28,28,0.4)", line_width=1)
    fig.add_trace(
        go.Scatter(
            x=gap[col_v],
            y=gap["gap_s"].round(3),
            mode="lines+markers",
            name=f"Ventaja {p1} (>0) vs {p2} (<0)",
            line=dict(color="#E11D24", width=2.4),
            marker=dict(size=5),
            fill="tozeroy",
            fillcolor="rgba(225, 29, 36, 0.10)",
        )
    )
    fig.update_layout(
        title=f"Brecha Acumulada (Gap): {p1} vs {p2}  (+ arriba = ventaja {p1})",
        xaxis_title="Número de vuelta",
        yaxis_title="Diferencia acumulada (s)",
        hovermode="x unified",
        showlegend=False,
        margin=dict(l=12, r=16, t=50, b=42),
        xaxis=dict(fixedrange=True),
        yaxis=dict(fixedrange=True),
    )
    return fig


def grafico_cuadrante_consistencia(
    laps_df: pd.DataFrame,
    excluir_anomalias: bool = True,
) -> go.Figure:
    """Cuadrante de Ritmo Mediano vs. Consistencia (IQR) por piloto."""
    if laps_df is None or laps_df.empty:
        return go.Figure().update_layout(title="Sin datos para cuadrante de consistencia")

    df = laps_df.copy()
    df["segundos"] = _laptime_segundos(df)
    df = df[df["segundos"].notna() & (df["segundos"] > 0)]
    if excluir_anomalias and "es_anomalia" in df.columns:
        df = df[~df["es_anomalia"].fillna(False)]
    if df.empty:
        return go.Figure().update_layout(title="Sin vueltas válidas para consistencia")

    col_p = "id_piloto" if "id_piloto" in df.columns else "Driver"
    filas = []
    for pil, grp in df.groupby(col_p):
        if len(grp) < 3:
            continue
        s = grp["segundos"]
        q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
        filas.append({"Piloto": str(pil), "Mediana (s)": round(float(s.median()), 3), "IQR (s)": round(q3 - q1, 3)})
    if not filas:
        return go.Figure().update_layout(title="Se requieren al menos 3 vueltas por piloto")

    res = pd.DataFrame(filas)
    med_x = float(res["Mediana (s)"].median())
    med_y = float(res["IQR (s)"].median())

    fig = px.scatter(
        res,
        x="Mediana (s)",
        y="IQR (s)",
        text="Piloto",
        title="Cuadrante de Ritmo vs. Consistencia (abajo-izquierda = más rápido y constante)",
    )
    fig.update_traces(
        textposition="top center",
        marker=dict(size=11, color="#E11D24", line=dict(color="#1C1C1C", width=1.2)),
    )
    fig.add_vline(x=med_x, line_dash="dot", line_color="rgba(28,28,28,0.35)")
    fig.add_hline(y=med_y, line_dash="dot", line_color="rgba(28,28,28,0.35)")
    fig.update_layout(
        showlegend=False,
        margin=dict(l=12, r=16, t=50, b=42),
        xaxis=dict(fixedrange=True),
        yaxis=dict(fixedrange=True),
    )
    return fig
