import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.font_manager as fm
import os
import requests
import re

# 1. [핵심] 한글 폰트 강제 설치 (아까 성공했던 방식!)
@st.cache_resource
def load_korean_font():
    font_path = "NanumGothic.ttf"
    if not os.path.exists(font_path):
        url = "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Regular.ttf"
        res = requests.get(url)
        with open(font_path, "wb") as f:
            f.write(res.content)
    
    fm.fontManager.addfont(font_path)
    font_name = fm.FontProperties(fname=font_path).get_name()
    plt.rc('font', family=font_name)
    plt.rcParams['axes.unicode_minus'] = False
    return font_name

# 폰트 적용
font_name = load_korean_font()

# 2. 페이지 설정
st.set_page_config(page_title="전북 상권 밀도 분석기", layout="wide")

# 3. 데이터 로드 함수
@st.cache_data
def load_data():
    def smart_read(file_name):
        for enc in ['utf-8-sig', 'cp949', 'utf-8', 'euc-kr']:
            try:
                df = pd.read_csv(file_name, encoding=enc)
                if not df.empty: return df
            except: continue
        return None
    store = smart_read('store_data.csv')
    pop = smart_read('age.csv')
    if store is None or pop is None: return None, None, None
    pop_col = [col for col in pop.columns if '총인구수' in col][0]
    pop[pop_col] = pop[pop_col].astype(str).str.replace(',', '').astype(int)
    pop['지역명_정제'] = pop['행정구역'].apply(lambda x: x.split('(')[0].strip())
    return store, pop, pop_col

store_df, pop_df, pop_col = load_data()

# 4. 앱 화면 구성
if store_df is None:
    st.error("데이터 파일을 찾을 수 없습니다.")
    st.stop()

st.title("🏙️ 전라북도 우리 동네 상권 밀도 분석기")
st.sidebar.header("🔍 분석 조건 설정")

region_list = sorted(store_df['시군구명'].unique().tolist())
industry_list = sorted(store_df['상권업종중분류명'].unique().tolist())

selected_regions = st.sidebar.multiselect("비교할 지역을 선택하세요", region_list, default=[region_list[0]])
selected_industry = st.sidebar.selectbox("분석할 업종을 선택하세요", industry_list)

if st.sidebar.button("🚀 분석 시작!"):
    results = []
    for region in selected_regions:
        cnt = len(store_df[(store_df['시군구명'] == region) & (store_df['상권업종중분류명'] == selected_industry)])
        pop_match = pop_df[pop_df['지역명_정제'].str.contains(region, na=False)]
        
        if not pop_match.empty:
            p_count = pop_match[pop_col].iloc[0]
            density = (cnt / p_count) * 1000 if p_count > 0 else 0
            results.append({'지역': region, '점포수': cnt, '인구수': p_count, '밀도(1천명당)': round(density, 2)})

    if results:
        res_df = pd.DataFrame(results)
        
        col1, col2 = st.columns([1, 2])
        with col1:
            st.subheader("📋 분석 데이터")
            st.dataframe(res_df, use_container_width=True)
            
        with col2:
            st.subheader("📊 상권 밀도 비교 그래프")
            fig, ax = plt.subplots(figsize=(10, 6))
            sns.barplot(data=res_df, x='지역', y='밀도(1천명당)', hue='지역', palette='viridis', ax=ax, legend=False)
            ax.set_title(f'인구 1,000명당 "{selected_industry}" 점포 밀도', fontsize=15)
            
            # 그래프 수치 표시
            for p in ax.patches:
                ax.annotate(f'{p.get_height():.2f}', (p.get_x() + p.get_width() / 2., p.get_height()),
                            ha='center', va='center', xytext=(0, 10), textcoords='offset points')
            st.pyplot(fig)
            
        st.success(f"💡 분석 결과, 점포 밀도가 가장 높은 곳은 **{res_df.loc[res_df['밀도(1천명당)'].idxmax(), '지역']}** 입니다.")
    else:
        st.error("데이터를 찾을 수 없습니다.")
