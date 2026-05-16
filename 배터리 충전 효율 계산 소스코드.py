import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# 페이지 설정
st.set_page_config(page_title="터널 DWPT 효율 및 충전 예측", layout="wide")

# 제목 및 설명
st.title("🚗 터널 DWPT 효율 및 배터리 충전 예측 대시보드")
st.markdown("""
이 대시보드는 터널 내 **동적 무선 전력 전송(DWPT, Dynamic Wireless Power Transfer)** 시스템의 효율과 차량 배터리 충전량을 실시간으로 예측합니다.
공학적 수식을 기반으로 온도, 속도, 현재 배터리 상태에 따른 변화를 시각화합니다.
""")

# 사이드바: 사용자 입력
st.sidebar.header("🛠️ 시뮬레이션 파라미터 설정")

temp = st.sidebar.slider("터널 내부 온도 (°C)", -10, 50, 25)
speed = st.sidebar.slider("차량 주행 속도 (km/h)", 10, 120, 80)
soc_init = st.sidebar.slider("현재 배터리 잔량 (SoC, %)", 0, 100, 50)
tunnel_length = st.sidebar.slider("터널 길이 (km)", 0.5, 25.0, 2.0, step=0.5)

st.sidebar.markdown("---")
st.sidebar.subheader("기본 설정값")
st.sidebar.write("**송신 전력**: 50 kW")
st.sidebar.write("**배터리 용량 (100%)**: 77 kWh")
st.sidebar.write("**차량 연비**: 5.1 km/kWh (아이오닉 5 기준)")

# 상수 정의
p_in = 50.0         # kW (송신 전력)
bat_cap = 77.0      # kWh (배터리 용량)
bat_total_energy = bat_cap  # 배터리 총 에너지 (100% 충전 시)
efficiency_km_per_kwh = 5.1  # 아이오닉 5 연비 (km/kWh)

# 계산 로직
def calculate_dwpt(temp, speed, tunnel_len, soc_init):
    """DWPT 효율, 충전 에너지, SoC 변화, 추가 주행 거리 계산"""
    # 1. 효율 계산
    eta_base = 0.90  # 기본 효율 90%
    k_temp = 0.001   # 온도 계수 (1도당 0.1% 감소)
    k_speed = 0.0005 # 속도 계수 (1km/h당 0.05% 감소)
    
    eta_total = eta_base * (1 - k_temp * (temp - 25)) * (1 - k_speed * (speed - 60))
    eta_total = max(0.0, min(1.0, eta_total)) # 0~100% 사이 제한
    
    # 2. 시간 및 에너지 계산
    time_h = tunnel_len / speed
    energy_charged = p_in * eta_total * time_h
    
    # 3. SoC 변화 계산
    delta_soc = (energy_charged / bat_cap) * 100
    soc_final = min(100.0, soc_init + delta_soc)
    
    # 4. 추가 주행 거리 계산
    additional_range = energy_charged * efficiency_km_per_kwh
    
    return eta_total * 100, energy_charged, soc_final, time_h * 60, delta_soc, additional_range

# 최적 속도 찾기 (가장 많은 에너지를 충전할 수 있는 속도)
def find_optimal_speed(temp, tunnel_len):
    """주어진 온도와 터널 길이에서 최대 충전 에너지를 제공하는 속도 찾기"""
    speeds = np.linspace(10, 120, 200)
    energies = []
    
    for s in speeds:
        eta_base = 0.90
        k_temp = 0.001
        k_speed = 0.0005
        
        eta_total = eta_base * (1 - k_temp * (temp - 25)) * (1 - k_speed * (s - 60))
        eta_total = max(0.0, min(1.0, eta_total))
        
        time_h = tunnel_len / s
        energy_charged = p_in * eta_total * time_h
        energies.append(energy_charged)
    
    optimal_idx = np.argmax(energies)
    optimal_speed = speeds[optimal_idx]
    max_energy = energies[optimal_idx]
    
    return optimal_speed, max_energy

# 결과 계산 (터널 길이 변경 시 자동으로 업데이트됨)
efficiency, energy, soc_final, time_min, delta_soc, additional_range = calculate_dwpt(temp, speed, tunnel_length, soc_init)

# 최적 속도 계산 (터널 길이 변경 시 자동으로 업데이트됨)
optimal_speed, optimal_energy = find_optimal_speed(temp, tunnel_length)
optimal_additional_range = optimal_energy * efficiency_km_per_kwh

# 메인 화면 레이아웃
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("예상 전송 효율", f"{efficiency:.2f} %")
with col2:
    st.metric("충전 에너지", f"{energy:.3f} kWh")
with col3:
    st.metric("도착 시 SoC", f"{soc_final:.2f} %")
with col4:
    st.metric("터널 통과 시간", f"{time_min:.2f} 분")
with col5:
    st.metric("배터리 총 용량 (100%)", f"{bat_total_energy:.1f} kWh")

st.markdown("---")

# 추가 주행 거리 분석 (터널 길이 변경 시 실시간 업데이트)
st.subheader("🛣️ 충전된 에너지로 추가 주행 가능 거리 분석")

col_range1, col_range2, col_range3 = st.columns(3)

with col_range1:
    st.write(f"**현재 주행 속도**: {speed} km/h")
    st.write(f"**추가 주행 거리**: {additional_range:.2f} km")
    st.write(f"**연비 기준**: {efficiency_km_per_kwh} km/kWh")

with col_range2:
    st.write(f"**최적 주행 속도**: {optimal_speed:.1f} km/h")
    st.write(f"**최대 추가 거리**: {optimal_additional_range:.2f} km")
    if energy > 0:
        efficiency_gain = ((optimal_energy - energy) / energy * 100)
        st.write(f"**효율 향상**: {efficiency_gain:.1f}%")
    else:
        st.write(f"**효율 향상**: 0.0%")

with col_range3:
    st.write(f"**터널 길이**: {tunnel_length} km")
    st.write(f"**온도 조건**: {temp}°C")
    st.write(f"**기준 차량**: 현대 아이오닉 5")

st.markdown("---")

# 배터리 에너지 상세 분석
st.subheader("🔋 배터리 에너지 상세 분석")

col_energy1, col_energy2, col_energy3 = st.columns(3)

with col_energy1:
    initial_energy = (soc_init / 100) * bat_total_energy
    st.write(f"**초기 배터리 에너지**: {initial_energy:.2f} kWh")
    st.write(f"**초기 SoC**: {soc_init:.1f}%")

with col_energy2:
    st.write(f"**충전된 에너지**: {energy:.3f} kWh")
    st.write(f"**충전량 (SoC 증가)**: {delta_soc:.2f}%")

with col_energy3:
    final_energy = (soc_final / 100) * bat_total_energy
    st.write(f"**최종 배터리 에너지**: {final_energy:.2f} kWh")
    st.write(f"**최종 SoC**: {soc_final:.1f}%")

st.markdown("---")

# 시각화 1: 속도에 따른 효율 및 충전량 변화 그래프
st.subheader("📈 주행 속도에 따른 성능 변화 분석")

speeds = np.linspace(10, 120, 50)
results = [calculate_dwpt(temp, s, tunnel_length, soc_init) for s in speeds]
effs = [r[0] for r in results]
energies_list = [r[1] for r in results]
ranges = [r[5] for r in results]

fig = go.Figure()
fig.add_trace(go.Scatter(x=speeds, y=effs, name="전송 효율 (%)", yaxis="y1", line=dict(color='royalblue', width=3)))
fig.add_trace(go.Scatter(x=speeds, y=energies_list, name="충전 에너지 (kWh)", yaxis="y2", line=dict(color='firebrick', width=3, dash='dot')))
fig.add_trace(go.Scatter(x=speeds, y=ranges, name="추가 주행 거리 (km)", yaxis="y3", line=dict(color='green', width=3, dash='dash')))

# 현재 속도 표시
fig.add_vline(x=speed, line_dash="solid", line_color="orange", line_width=2, annotation_text=f"현재: {speed}km/h")
# 최적 속도 표시
fig.add_vline(x=optimal_speed, line_dash="solid", line_color="purple", line_width=2, annotation_text=f"최적: {optimal_speed:.1f}km/h")

fig.update_layout(
    title=f"온도 {temp}°C, 터널 길이 {tunnel_length}km 조건에서의 속도별 성능 추이",
    xaxis_title="차량 속도 (km/h)",
    yaxis=dict(title=dict(text="전송 효율 (%)", font=dict(color="royalblue")), tickfont=dict(color="royalblue")),
    yaxis2=dict(title=dict(text="충전 에너지 (kWh)", font=dict(color="firebrick")), tickfont=dict(color="firebrick"), anchor="x", overlaying="y", side="right"),
    yaxis3=dict(title=dict(text="추가 주행 거리 (km)", font=dict(color="green")), tickfont=dict(color="green"), anchor="free", overlaying="y", side="right", position=1.0),
    legend=dict(x=0.01, y=0.99),
    hovermode="x unified",
    height=500
)

st.plotly_chart(fig, use_container_width=True)

# 시각화 2: 배터리 SoC 변화 (Gauge Chart)
st.subheader("🎯 배터리 충전 상태 (SoC) 예측")

fig_gauge = go.Figure(go.Indicator(
    mode = "gauge+number+delta",
    value = soc_final,
    domain = {'x': [0, 1], 'y': [0, 1]},
    title = {'text': "터널 통과 후 예상 SoC (%)", 'font': {'size': 24}},
    delta = {'reference': soc_init, 'increasing': {'color': "green"}},
    gauge = {
        'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
        'bar': {'color': "darkblue"},
        'bgcolor': "white",
        'borderwidth': 2,
        'bordercolor': "gray",
        'steps': [
            {'range': [0, 20], 'color': 'red'},
            {'range': [20, 80], 'color': 'royalblue'},
            {'range': [80, 100], 'color': 'green'}],
        'threshold': {
            'line': {'color': "black", 'width': 4},
            'thickness': 0.75,
            'value': soc_final}}))

st.plotly_chart(fig_gauge, use_container_width=True)

# 시각화 3: 터널 길이에 따른 충전량 변화
st.subheader("📊 터널 길이에 따른 충전 에너지 및 추가 주행 거리 변화")

tunnel_lengths = np.linspace(0.5, 25.0, 50)
tunnel_results = [calculate_dwpt(temp, speed, tl, soc_init) for tl in tunnel_lengths]
tunnel_energies = [r[1] for r in tunnel_results]
tunnel_ranges = [r[5] for r in tunnel_results]

fig_tunnel = go.Figure()
fig_tunnel.add_trace(go.Scatter(x=tunnel_lengths, y=tunnel_energies, name="충전 에너지 (kWh)", yaxis="y1", line=dict(color='green', width=3)))
fig_tunnel.add_trace(go.Scatter(x=tunnel_lengths, y=tunnel_ranges, name="추가 주행 거리 (km)", yaxis="y2", line=dict(color='orange', width=3, dash='dot')))

fig_tunnel.update_layout(
    title=f"속도 {speed}km/h, 온도 {temp}°C 조건에서의 터널 길이별 충전 예측",
    xaxis_title="터널 길이 (km)",
    yaxis=dict(title=dict(text="충전 에너지 (kWh)", font=dict(color="green")), tickfont=dict(color="green")),
    yaxis2=dict(title=dict(text="추가 주행 거리 (km)", font=dict(color="orange")), tickfont=dict(color="orange"), anchor="x", overlaying="y", side="right"),
    legend=dict(x=0.01, y=0.99),
    hovermode="x unified",
    height=500
)

st.plotly_chart(fig_tunnel, use_container_width=True)

st.markdown("---")

# 최적 속도 추천 박스
st.subheader("⚡ 최적 충전 속도 추천")

col_opt1, col_opt2 = st.columns(2)

with col_opt1:
    st.info(f"""
    **현재 조건에서 최적 주행 속도: {optimal_speed:.1f} km/h**
    
    - 최대 충전 에너지: {optimal_energy:.3f} kWh
    - 최대 추가 주행 거리: {optimal_additional_range:.2f} km
    - 현재 속도 대비 효율 향상: {((optimal_energy - energy) / energy * 100) if energy > 0 else 0:.1f}%
    """)

with col_opt2:
    st.warning(f"""
    **현재 주행 조건 요약**
    
    - 설정 속도: {speed} km/h
    - 충전 에너지: {energy:.3f} kWh
    - 추가 주행 거리: {additional_range:.2f} km
    - 터널 길이: {tunnel_length} km
    """)

st.markdown("---")

# 공학적 근거 설명
with st.expander("📚 공학적 산출 근거 및 공식 확인"):
    st.markdown(f"""
    본 시뮬레이션은 다음과 같은 공학적 가정을 바탕으로 설계되었습니다:
    
    1. **전력 전송 효율 ($\eta$):**
       - 기본 효율: 90% (25°C, 60km/h 기준)
       - 온도 영향: 구리 코일의 저항 온도 계수를 반영하여 1°C 상승 시 약 0.1% 효율 감소 가정.
       - 속도 영향: 고속 주행 시 자기 결합 안정성 저하를 반영하여 1km/h 증가 시 약 0.05% 효율 감소 가정.
       - 공식: $\eta = 0.90 \\times (1 - 0.001 \\times (T - 25)) \\times (1 - 0.0005 \\times (v - 60))$
    
    2. **충전 에너지 ($E$):**
       - 송신 전력($P_{{in}}$): {p_in} kW
       - 터널 길이($L$): {tunnel_length} km (사용자 조절 가능, 최대 25km)
       - 통과 시간($t$): $L / v$
       - 공식: $E = P_{{in}} \\times \eta \\times t$
    
    3. **배터리 에너지 및 SoC 변화:**
       - 배터리 용량 (100% 충전 시): {bat_total_energy} kWh (현대 아이오닉 5 롱레인지 기준)
       - 초기 배터리 에너지: {(soc_init / 100) * bat_total_energy:.2f} kWh
       - 최종 배터리 에너지: {(soc_final / 100) * bat_total_energy:.2f} kWh
       - 공식: $\Delta SoC = (E / C_{{battery}}) \\times 100$
    
    4. **추가 주행 거리 ($D_{{add}}$):**
       - 차량 연비: {efficiency_km_per_kwh} km/kWh (현대 아이오닉 5 기준)
       - 공식: $D_{{add}} = E \\times {efficiency_km_per_kwh}$
    
    5. **최적 속도 찾기:**
       - 주어진 온도와 터널 길이 조건에서 충전 에너지를 최대화하는 속도를 수치 최적화를 통해 계산합니다.
       - 효율과 통과 시간의 트레이드오프를 고려하여 최적값을 도출합니다.
    """)

st.info("💡 이 대시보드는 AI 협업을 통해 제작된 프로토타입이며, 실제 환경에서는 노면 상태, 코일 정렬 오차 등 추가 변수가 발생할 수 있습니다.")
