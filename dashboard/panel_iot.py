import os
import sqlite3
import time
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "lecturas_iot.db")
UMBRAL_TEMP = float(os.getenv("UMBRAL_TEMP", 30.0))

st.set_page_config(
    page_title="Monitor IoT - ESP32 & DHT11",
    page_icon="🌡️",
    layout="wide",
)

st.title("*--Panel de Monitoreo Ambiental IoT🌡️")
st.caption("Lecturas almacenadas en SQLite provenientes del nodo ESP32 + DHT11")

# Controles laterales para la demostración
with st.sidebar:
    st.header("Configuración del Panel")
    auto_refresh = st.checkbox("Actualización automática (cada 5 s)", value=True)
    limite_registros = st.slider("Cantidad de registros recientes", 20, 500, 100, step=20)
    st.divider()
    st.info(f"Umbral de alerta configurado: **{UMBRAL_TEMP} °C**")


def cargar_datos(limite):
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT id, dispositivo, timestamp, variable, valor, unidad
        FROM lecturas
        ORDER BY id DESC
        LIMIT ?
    """
    df = pd.read_sql_query(query, conn, params=(limite * 2,))
    conn.close()
    if not df.empty:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.sort_values("timestamp")
    return df


df = cargar_datos(limite_registros)

if df.empty:
    st.warning("Aún no hay lecturas registradas en la base de datos.")
else:
    df_temp = df[df["variable"] == "temperatura"].copy()
    df_hum = df[df["variable"] == "humedad"].copy()

    # Tarjetas de estado actual
    col1, col2, col3 = st.columns(3)

    if not df_temp.empty:
        ultima_temp = df_temp.iloc[-1]["valor"]
        delta_temp = round(ultima_temp - UMBRAL_TEMP, 1)
        col1.metric(
            label="Temperatura Actual",
            value=f"{ultima_temp:.1f} °C",
            delta=f"{delta_temp:+.1f} °C respecto al umbral",
            delta_color="inverse",
        )
        if ultima_temp >= UMBRAL_TEMP:
            col3.error(f"🚨 ALERTA ACTIVA: Supera los {UMBRAL_TEMP} °C")
        else:
            col3.success("✅ Estado Normal: Bajo el umbral")

    if not df_hum.empty:
        ultima_hum = df_hum.iloc[-1]["valor"]
        col2.metric(
            label="Humedad Relativa Actual",
            value=f"{ultima_hum:.1f} %",
        )

    st.divider()

    # Gráficos históricos (requisito clave de la rúbrica)
    graf1, graf2 = st.columns(2)

    with graf1:
        st.subheader("*--Histórico de Temperatura📈")
        if not df_temp.empty:
            chart_temp = df_temp.set_index("timestamp")[["valor"]].rename(
                columns={"valor": "Temperatura (°C)"}
            )
            st.line_chart(chart_temp, color="#FF4B4B")
        else:
            st.info("Sin datos de temperatura.")

    with graf2:
        st.subheader("*--Histórico de Humedad 💧")
        if not df_hum.empty:
            chart_hum = df_hum.set_index("timestamp")[["valor"]].rename(
                columns={"valor": "Humedad (%)"}
            )
            st.line_chart(chart_hum, color="#1F77B4")
        else:
            st.info("Sin datos de humedad.")

    # Tabla auditada de base de datos
    with st.expander("*--Ver tabla de registros en Base de Datos (SQLite)📋"):
        st.dataframe(
            df.sort_values("id", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

if auto_refresh:
    time.sleep(5)
    st.rerun()
