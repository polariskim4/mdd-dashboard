import streamlit as st
import yfinance as yf
import pandas as pd
import pytz
from datetime import datetime

# 1. 페이지 설정
st.set_page_config(page_title="전략 ETF & 코인 실시간 MDD 분석", page_icon="📊", layout="wide")

# 2. 분석 대상 종목 및 내부 MDD 기준 설정 (계산을 위해 유지하되 출력에서는 제외)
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

# 3. 데이터 분석 함수
@st.cache_data(ttl=3600)
def fetch_analysis(years):
    # 주가 데이터 일괄 다운로드
    data = yf.download(tickers, period=f"{years}y", interval="1d", progress=False)
    
    if data.empty:
        return pd.DataFrame()

    results = []
    for t in tickers:
        try:
            if t not in data['Close'].columns:
                continue
                
            close_series = data['Close'][t].dropna()
            if len(close_series) < 5:
                continue

            high_val = data['High'][t].max()
            low_val = data['Low'][t].min()
            current_val = float(close_series.iloc[-1])
            
            # MDD, 회복률, 수익률 계산
            mdd = ((current_val - high_val) / high_val) * 100
            rec = ((current_val - low_val) / low_val) * 100
            chg = ((current_val - close_series.iloc[0]) / close_series.iloc[0]) * 100

            # MDD 기준에 따른 신호 판별
            levels = mdd_thresholds[t]
            if mdd <= levels[2]: signal = "🔥 적극매수"
            elif mdd <= levels[1]: signal = "🟢 매수"
            elif mdd <= levels[0]: signal = "🟡 진입"
            else: signal = "⚪ 관망"

            results.append({
                "신호": signal,
                "티커": t,
                "현재가": current_val,
                "고가(기간)": high_val,
                "저가(기간)": low_val,
                "MDD(%)": mdd,
                "회복률(%)": rec,
                "수익률(%)": chg
            })
        except:
            continue

    return pd.DataFrame(results)

# 4. 메인 UI 및 출력
st.title("📊 전략 ETF & 코인 실시간 MDD 분석")
ny_tz = pytz.timezone('America/New_York')
st.caption(f"최종 업데이트 (NY): {datetime.now(ny_tz).strftime('%Y-%m-%d %H:%M:%S')}")

tab1, tab2, tab3 = st.tabs(["1년 분석", "2년 분석", "3년 분석"])

def render_tab(years):
    df = fetch_analysis(years)
    if not df.empty:
        signal_order = ["🔥 적극매수", "🟢 매수", "🟡 진입", "⚪ 관망"]
        df['신호_순위'] = pd.Categorical(df['신호'], categories=signal_order, ordered=True)
        # 신호 순위와 MDD 깊이순으로 정렬
        df = df.sort_values(["신호_순위", "MDD(%)"], ascending=[True, True]).drop(columns=['신호_순위'])

        st.dataframe(
            df, use_container_width=True, hide_index=True,
            column_config={
                "현재가": st.column_config.NumberColumn(format="$%.2f"),
                "고가(기간)": st.column_config.NumberColumn(format="$%.2f"),
                "저가(기간)": st.column_config.NumberColumn(format="$%.2f"),
                "MDD(%)": st.column_config.NumberColumn(format="%.1f%%"),
                "회복률(%)": st.column_config.NumberColumn(format="%.1f%%"),
                "수익률(%)": st.column_config.NumberColumn(format="%.1f%%")
            }
        )
    else:
        st.info(f"{years}년 내 분석 가능한 데이터가 아직 충분하지 않습니다.")

with tab1: render_tab(1)
with tab2: render_tab(2)
with tab3: render_tab(3)

# 5. 하단 설명 섹션 추가
st.markdown("---")
st.subheader("📌 주요 지수별 역사적 MDD 통계")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    **NDX (나스닥 100)**
    - -10% 하락: 평균 1.3년 주기
    - -15% 하락: 평균 2.6년 주기
    - -30% 하락: 평균 6.5년 주기
    """)

with col2:
    st.markdown("""
    **SOX (필라델피아 반도체)**
    - -25% 하락: 평균 0.7년 주기
    - -40% 하락: 평균 2.3년 주기
    - -80% 하락: 평균 9.0년 주기
    """)

with col3:
    st.markdown("""
    **XBT (비트코인)**
    - -25% 하락: 평균 1.3년 주기
    - -70% 하락: 평균 4.2년 주기
    """)
