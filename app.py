import streamlit as st
import yfinance as yf
import pandas as pd
import pytz
from datetime import datetime

# 1. 페이지 설정
st.set_page_config(page_title="주요 ETF & 코인 실시간 MDD 분석", page_icon="📊", layout="wide")

# 2. 분석 대상 종목 및 MDD 기준 설정
# 기준: [진입, 매수, 적극매수] (단위: %, 음수)
mdd_thresholds = {
    "QQQM": [-10, -15, -30],
    "SOXX": [-25, -40, -80],
    "IBIT": [-25, -50, -70],
    "TQQQ": [-30, -45, -80],  
    "FNGU": [-35, -55, -85],  
    "BULZ": [-35, -55, -85],  
    "SOXL": [-60, -80, -95],  
    "BITU": [-50, -80, -95],  
    "ETHT": [-50, -80, -95]   # 이더리움 2배 레버리지 기준 적용 (BITU와 동일)
}
tickers = list(mdd_thresholds.keys())

# 3. 데이터 분석 함수
@st.cache_data(ttl=3600)
def fetch_analysis(years):
    # 주가 데이터 일괄 다운로드
    data = yf.download(tickers, period=f"{years}y", interval="1d", progress=False)
    results = []

    # 시총 조회를 위한 전체 Tickers 객체 생성
    tickers_obj = yf.Tickers(' '.join(tickers))

    for t in tickers:
        try:
            # yfinance 멀티인덱스 처리
            if isinstance(data.columns, pd.MultiIndex):
                close_series = data['Close'][t].dropna()
                high_val = data['High'][t].max()
                low_val = data['Low'][t].min()
            else:
                continue

            if len(close_series) < 10: continue

            current_val = float(close_series.iloc[-1])
            high_val = float(high_val)
            low_val = float(low_val)
            first_val = float(close_series.iloc[0])

            # MDD, 회복률, 수익률 계산
            mdd = ((current_val - high_val) / high_val) * 100
            rec = ((current_val - low_val) / low_val) * 100
            chg = ((current_val - first_val) / first_val) * 100

            # MDD 기준에 따른 4단계 신호 판별
            levels = mdd_thresholds[t]
            if mdd <= levels[2]:
                signal = "🔥 적극매수"
            elif mdd <= levels[1]:
                signal = "🟢 매수"
            elif mdd <= levels[0]:
                signal = "🟡 진입"
            else:
                signal = "⚪ 관망"

            # 시가총액 수집 (ETF의 경우 totalAssets 활용)
            mkt_cap = 0
            t_info = tickers_obj.tickers[t].info
            mkt_cap = t_info.get('marketCap') or t_info.get('totalAssets') or t_info.get('totalNetAssets') or 0
            if not mkt_cap:
                try:
                    mkt_cap = tickers_obj.tickers[t].fast_info.get('market_cap', 0)
                except:
                    pass
            mkt_cap_bn = round(mkt_cap / 1e9, 1) if mkt_cap else 0

            results.append({
                "신호": signal,
                "티커": t,
                "현재가": current_val,
                "MDD(%)": mdd,
                "진입기준": levels[0],
                "매수기준": levels[1],
                "적극매수": levels[2],
                "회복률(%)": rec,
                "수익률(%)": chg,
                "시총($B)": mkt_cap_bn
            })
        except Exception as e:
            continue

    return pd.DataFrame(results)

# 4. 메인 UI 및 출력
st.title("📊 전략 ETF & 코인 실시간 MDD 분석")
ny_tz = pytz.timezone('America/New_York')
st.caption(f"최종 업데이트 (NY): {datetime.now(ny_tz).strftime('%Y-%m-%d %H:%M:%S')}")

# 신호 우선순위 정렬을 위한 카테고리 설정
signal_order = ["🔥 적극매수", "🟢 매수", "🟡 진입", "⚪ 관망"]

tab1, tab2, tab3 = st.tabs(["1년 분석", "2년 분석", "3년 분석"])

def render_tab(years):
    with st.spinner(f"{years}년 데이터 분석 중..."):
        df = fetch_analysis(years)
        if not df.empty:
            # 우선순위에 따라 정렬 (적극매수 -> 매수 -> 진입 -> 관망), 같은 등급이면 MDD가 깊은 순
            df['신호_순위'] = pd.Categorical(df['신호'], categories=signal_order, ordered=True)
            df = df.sort_values(["신호_순위", "MDD(%)"], ascending=[True, True]).drop(columns=['신호_순위'])

            st.dataframe(
                df,
                use_container_width=True, hide_index=True,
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

with tab1: render_tab(1)
with tab2: render_tab(2)
with tab3: render_tab(3)
