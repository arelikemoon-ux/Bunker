import streamlit as st
import pandas as pd
import numpy as np
from binance.spot import Spot
import datetime

# --- CONFIGURACIÓN DE ALTO NIVEL ---
st.set_page_config(page_title="BÚNKER v7.4 - HÍBRIDO FINAL", layout="wide")
client = Spot()

# --- MOTOR DE CÁLCULO DE PRECISIÓN CON FUERZA DE REBOTE ---
def obtener_analisis_elite(simbolos):
    resultados = []
    for s in simbolos:
        try:
            k = client.klines(s, "1h", limit=30)
            df = pd.DataFrame(k)
            precios = pd.to_numeric(df[4], errors='coerce').dropna()
            
            p_actual = precios.iloc[-1]
            media = precios.mean()
            std = precios.std()
            
            # 1. Nivel de Rebote (Z-Score)
            z = (p_actual - media) / std if std != 0 else 0
            rebote_score = np.clip(50 - (z * 20), 0, 100)
            distancia = ((p_actual - media) / media) * 100
            
            t24 = client.ticker_24hr(s)
            vol_m = float(t24['quoteVolume']) / 1_000_000
            
            # 2. Fuerza de Rebote (Volatilidad + Volumen)
            # Medimos la velocidad del cambio en las últimas 5 horas
            vol_hist = precios.diff().abs().rolling(5).mean().mean()
            fuerza = rebote_score + min((vol_m / (vol_hist + 1e-6)) * 5, 20)
            fuerza = np.clip(fuerza, 0, 100)
            
            # --- FILTRO DE EXTERMINIO (Precio > 1.10) ---
            # Esto elimina stablecoins y basura de céntimos.
            if p_actual > 1.10:
                resultados.append({
                    "MONEDA": s.replace("USDT", ""),
                    "NIVEL REBOTE": round(rebote_score, 1),
                    "DISTANCIA %": round(distancia, 2),
                    "VOLUMEN $M": round(vol_m, 1),
                    "PRECIO": p_actual,
                    "FUERZA REBOTE": round(fuerza, 1)
                })
        except:
            continue
    return resultados

# --- TABLERO DE COMANDO ---
st.title("🎯 RADAR DE CAPITULACIÓN v7.4")
st.caption(f"Pulso del Mercado: {datetime.datetime.now().strftime('%H:%M:%S')} | Filtro: Precio > $1.10")

try:
    # 1. Top 30 Volumen (Mundo Real)
    tickers = client.ticker_24hr()
    df_vol = pd.DataFrame(tickers)
    df_vol['qv'] = df_vol['quoteVolume'].astype(float)
    
    excluir = ['USDCUSDT', 'FDUSDUSDT', 'TUSDUSDT', 'DAIUSDT', 'EURUSDT', 'GBPUSDT', 'USTCUSDT', 'PYUSDUSDT', 'PAXGUSDT']
    top_30 = df_vol[(df_vol['symbol'].str.endswith('USDT')) & (~df_vol['symbol'].isin(excluir))].sort_values('qv', ascending=False).head(30)['symbol'].tolist()
    
    # 2. Procesar y Filtrar
    datos = obtener_analisis_elite(top_30)
    df = pd.DataFrame(datos)
    
    # FILTRO DE ACCIÓN: Solo mostramos lo que realmente está estresado
    oportunidades = df[df['NIVEL REBOTE'] >= 75].sort_values(['FUERZA REBOTE', 'NIVEL REBOTE'], ascending=False)

    # 3. ZONA DE FUEGO (Solo objetivos reales)
    if not oportunidades.empty:
        st.error(f"🚨 {len(oportunidades)} ACTIVOS EN ZONA DE CAZA")
        cols = st.columns(min(len(oportunidades), 4))
        for i, (_, op) in enumerate(oportunidades.iterrows()):
            with cols[i % 4]:
                # Lógica de color por fuerza
                icon = "🔥" if op['FUERZA REBOTE'] >= 90 else "👀"
                st.metric(f"{icon} {op['MONEDA']}", f"F: {op['FUERZA REBOTE']}", f"α: {op['NIVEL REBOTE']}")
                st.write(f"**Precio:** {op['PRECIO']}")
                st.write(f"**Dist:** {op['DISTANCIA %']}% | **Vol:** ${op['VOLUMEN $M']}M")
    else:
        st.success("⌛ Sin capitulación detectable en activos >$1.10. Mantén la pólvora seca.")

    st.divider()

    # 4. RANKING ESTRATÉGICO COMPLETO
    st.subheader("📊 Ranking de Oportunidades (Filtrado)")
    st.dataframe(
        df.sort_values(['FUERZA REBOTE', 'NIVEL REBOTE'], ascending=False),
        use_container_width=True,
        column_config={
            "NIVEL REBOTE": st.column_config.ProgressColumn("Nivel de Rebote", min_value=0, max_value=100),
            "FUERZA REBOTE": st.column_config.ProgressColumn("Fuerza de Rebote", min_value=0, max_value=100),
            "VOLUMEN $M": st.column_config.NumberColumn("Volumen", format="$%fM")
        }
    )

except Exception as e:
    st.warning(f"Error en la red de datos: {e}")

if st.button('🔄 RE-ESCANEAR MERCADO'):
    st.rerun()