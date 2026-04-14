import streamlit as st
import yfinance as yf
import pandas as pd
import pytz
from datetime import datetime

st.set_page_config(page_title="주요 ETF & 코인 실시간 MDD 분석", page_icon="📊", layout="wide")

# MDD 기준 설정 (BITU, ETHT는 2배 레버리지 기준)
mdd_thresholds = {
    "QQQM": [-10, -15, -30],
    "SOXX": [-25, -40, -80],
    "IBIT": [-25, -50, -70],
    "TQQQ": [-30, -45, -80],  
    "FNGU": [-35, -55, -85],  
    "BULZ": [-35, -55, -85],  
    "SOXL": [-60, -80, -95],  
    "BITU": [-50, -80, -95],  
    "ETHT": [-50, -80, -95]   
}
tickers = list(mdd_thresholds.keys())

@st.cache_data(ttl=3600)
def fetch_analysis(years):
    # 데이터 다운로드
    data = yf.download(tickers, period=f"{years}y", interval="1d", progress=False)
    
    if data.empty:
        st.error(f"⚠️ {years}년치 데이터를 가져오지 못했습니다. Yahoo Finance 연결을 확인하세요.")
        return pd.DataFrame()

    results = []
    # 개별 종목 정보 조회를 위한 객체
    tickers_obj = yf.Tickers(' '.join(tickers))

    for t in tickers:
        try:
            # MultiIndex 컬럼 대응 (데이터가 있는지 확인)
            if t not in data['Close'].columns:
                continue
                
            close_series = data['Close'][t].dropna()
            if len(close_series) < 5: # 데이터가 너무 적으면 스킵
                continue

            high_val = data['High'][t].max()
            low_val = data['Low'][t].min()
            current_val = float(close_series.iloc[-1])
            
            mdd = ((current_val - high_val) / high_val) * 100
            rec = ((current_val - low_val) / low_val) * 100
            chg = ((current_val - close_series.iloc[0]) / close_series.iloc[0]) * 100

            levels = mdd_thresholds[t]
            if mdd <= levels[2]: signal = "🔥 적극매수"
            elif mdd <= levels[1]: signal = "🟢 매수"
            elif mdd <= levels[0]: signal = "🟡 진입"
            else: signal = "⚪ 관망"

            # 시가총액 정보 (실패 시 0으로 처리)
            try:
                info = tickers_obj.tickers[t].info
                mkt_cap = info.get('totalAssets') or info.get('marketCap') or 0
            except:
                mkt_cap = 0
            
            mkt_cap_bn = round(mkt_cap / 1e9, 1) if mkt_cap else 0

            results.append({
                "신호": signal, "티커": t, "현재가": current_val,
                "MDD(%)": mdd, "진입기준": levels[0], "매수기준": levels[1], "적극매수": levels[2],
                "회복률(%)": rec, "수익률(%)": chg, "시총($B)": mkt_cap_bn
            })
        except Exception as e:
            st.warning(f"⚠️ {t} 분석 중 오류 발생: {e}")
            continue

    return pd.DataFrame(results)

st.title("📊 전략 ETF & 코인 실시간 MDD 분석")
ny_tz = pytz.timezone('America/New_York')
st.caption(f"최종 업데이트 (NY): {datetime.now(ny_tz).strftime('%Y-%m-%d %H:%M:%S')}")

tab1, tab2, tab3 = st.tabs(["1년 분석", "2년 분석", "3년 분석"])

def render_tab(years):
    df = fetch_analysis(years)
    if not df.empty:
        signal_order = ["🔥 적극매수", "🟢 매수", "🟡 진입", "⚪ 관망"]
        df['신호_순위'] = pd.Categorical(df['신호'], categories=signal_order, ordered=True)
        df = df.sort_values(["신호_순위", "MDD(%)"], ascending=[True, True]).drop(columns=['신호_순위'])

        st.dataframe(
            df, use_container_width=True, hide_index=True,
            column_config={
                "현재가": st.column_config.NumberColumn(format="$%.2f"),
                "MDD(%)": st.column_config.NumberColumn(format="%.1f%%"),
                "진입기준": st.column_config.NumberColumn(format="%.1f%%"),
                "매수기준": st.column_config.NumberColumn(format="%.1f%%"),
                "적극매수": st.column_config.NumberColumn(format="%.1f%%"),
                "회복률(%)": st.column_config.NumberColumn(format="%.1f%%"),
                "수익률(%)": st.column_config.NumberColumn(format="%.1f%%"),
                "시총($B)": st.column_config.NumberColumn(format="$%.1f B")
            }
        )
    else:
        st.info("데이터를 불러오는 중이거나 분석 가능한 데이터가 없습니다.")

with tab1: render_tab(1)
with tab2: render_tab(2)
with tab3: render_tab(3)
