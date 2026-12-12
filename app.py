from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from analysis_core import load_data, station_rank, daily_totals, weekday_summary, weekend_table, forecast_history, next_forecast, CORE, DAYS, B, A

st.set_page_config(page_title='SEOUL METRO INSIGHT',page_icon='🚇',layout='wide')
COLOR='#087f8c'
st.markdown('''<style>.block-container{padding-top:2rem;max-width:1400px} [data-testid="stMetric"]{border:1px solid rgba(128,128,128,.24);border-radius:12px;padding:16px} .hero{background:linear-gradient(110deg,#104c50,#087f8c);color:white;padding:28px;border-radius:16px;margin-bottom:20px}.hero h1{color:white;margin:0;font-size:2.1rem}.hero p{margin:8px 0 0;color:#e0f2f1}</style>''',unsafe_allow_html=True)
st.markdown('<div class="hero"><small>SEOUL OPEN DATA · MOBILITY ANALYTICS</small><h1>🚇 SEOUL METRO INSIGHT</h1><p>서울 및 수도권 지하철 역별 일일 승하차 인원 분석 서비스</p></div>',unsafe_allow_html=True)
@st.cache_data
def get_data(): return load_data(Path(__file__).parent/'data')
try: data=get_data()
except Exception as e: st.error(str(e)); st.stop()
start,end=data['날짜'].min(),data['날짜'].max()
st.sidebar.header('분석 조건')
scope=st.sidebar.radio('노선 범위',['전체 제공 노선','1~9호선 (원본 분류 기준)'])
base=data if scope=='전체 제공 노선' else data[data['원본 노선'].isin(CORE)]
lines=sorted(base['노선'].unique())
selected=st.sidebar.multiselect('노선 선택 (미선택 시 전체)',lines)
if selected: base=base[base['노선'].isin(selected)]
period=st.sidebar.date_input('분석 기간',(start.date(),end.date()),min_value=start.date(),max_value=end.date(),format='YYYY-MM-DD')
metric=st.sidebar.radio('분석 지표',[B,A])
if len(period)!=2: st.info('시작일과 종료일을 모두 선택하세요.'); st.stop()
lo,hi=map(pd.Timestamp,period)
f=base[base['날짜'].between(lo,hi)].copy()
if f.empty: st.warning('선택한 조건에 데이터가 없습니다.'); st.stop()
st.sidebar.caption('원본 CSV 3개월 · 실시간 정보 아님\n\n평일은 월~금, 주말은 토~일이며 공휴일은 따로 분류하지 않습니다.')
rank=station_rank(f,metric)
daily=daily_totals(f,metric)
cols=st.columns(4)
cols[0].metric('기간 총 '+metric,f'{f[metric].sum():,}명')
cols[1].metric('전체 일평균 '+metric,f'{daily[metric].mean():,.0f}명')
cols[2].metric('분석 역·노선 조합',f'{f["역"].nunique():,}개')
cols[3].metric('일평균 최다 이용역',rank.iloc[0]['역'])
st.caption(f'{lo:%Y-%m-%d} ~ {hi:%Y-%m-%d} · 관측일 {daily.shape[0]}일 · 역은 원본 노선과 역명 조합으로 구분합니다.')

def chart(fig):
    fig.update_layout(margin=dict(l=10,r=10,t=35,b=15),legend_title_text='',hoverlabel=dict(namelength=-1))
    st.plotly_chart(fig,use_container_width=True)

def csv_button(frame,label,key):
    st.download_button(label,frame.to_csv(index=False).encode('utf-8-sig'),file_name=f'{key}.csv',mime='text/csv',key=key)

t1,t2,t3,t4,t5=st.tabs(['일일·역별 순위','요일·월별 패턴','노선별 분석','역 검색·비교','승차 인원 예측'])
with t1:
    st.subheader('역별 일일 이용객 순위')
    c1,c2,c3=st.columns(3)
    mode=c1.radio('순위 기준',['특정 날짜','기간 일평균','기간 합계'],horizontal=False)
    day=c2.selectbox('조회일',sorted(f['날짜'].dt.date.unique(),reverse=True),disabled=mode!='특정 날짜')
    top=c3.slider('표시할 역 수',5,50,15)
    sub=f[f['날짜']==pd.Timestamp(day)] if mode=='특정 날짜' else f
    col='기간 합계' if mode in ['특정 날짜','기간 합계'] else '일평균'
    r=station_rank(sub,metric,col)
    r.insert(0,'순위',range(1,len(r)+1))
    r['집중도']=r['일평균']/r['일평균'].mean() if r['일평균'].mean()>0 else 0
    chart(px.bar(r.head(top).iloc[::-1],x=col,y='역',orientation='h',color_discrete_sequence=[COLOR],height=max(360,top*26)))
    st.dataframe(r.round(2),hide_index=True,use_container_width=True)
    total=r['기간 합계'].sum()
    st.info(f'상위 10개 역·노선 조합의 기간 합계 비중: {r.nlargest(10,"기간 합계")["기간 합계"].sum()/total:.1%}' if total else '승하차 합계가 0입니다.')
    st.caption('집중도 = 해당 역의 일평균 ÷ 조회 역들의 일평균 평균. 공식 혼잡도와 다릅니다. 관측일이 적은 역의 평균은 주의해서 해석하세요.')
    csv_button(r,'순위 CSV 다운로드','station_ranking')
with t2:
    st.subheader('날짜·요일·월별 이용 패턴')
    chart(px.line(daily,x='날짜',y=metric,markers=True,color_discrete_sequence=[COLOR]))
    left,right=st.columns(2)
    with left:
        st.markdown('**요일별 일평균**')
        chart(px.bar(weekday_summary(f,metric),x='요일',y='일평균',category_orders={'요일':DAYS},color_discrete_sequence=[COLOR]))
    with right:
        monthly=daily.assign(월=daily['날짜'].dt.strftime('%Y-%m')).groupby('월',as_index=False)[metric].mean().rename(columns={metric:'일평균'})
        st.markdown('**월별 일평균**')
        chart(px.bar(monthly,x='월',y='일평균',color_discrete_sequence=[COLOR]))
    st.markdown('**평일 대비 주말 이용객 변화율**')
    wk=weekend_table(f,metric)
    if wk.empty: st.info('평일과 주말 데이터가 모두 있는 기간을 선택하세요.')
    else:
        w=wk.sort_values('주말 변화율 (%)',ascending=False)
        wl,wr=st.columns(2)
        with wl: chart(px.bar(w.head(10).iloc[::-1],x='주말 변화율 (%)',y='역',orientation='h',title='주말 증가율 상위',color_discrete_sequence=[COLOR]))
        with wr: chart(px.bar(w.tail(10),x='주말 변화율 (%)',y='역',orientation='h',title='주말 변화율 하위',color_discrete_sequence=['#d97706']))
        st.dataframe(w.round(2),hide_index=True,use_container_width=True)
        csv_button(w,'평일·주말 분석 CSV','weekday_weekend')
with t3:
    st.subheader('노선별 이용객 비교')
    ld=f.groupby(['노선','날짜'],as_index=False)[metric].sum()
    lr=ld.groupby('노선')[metric].agg(['sum','mean']).rename(columns={'sum':'기간 합계','mean':'일평균'}).join(f.groupby('노선')['역'].nunique().rename('역·노선 수')).join(f.groupby('노선')[metric].mean().rename('역당 일평균')).reset_index().sort_values('일평균',ascending=False)
    cm=st.radio('비교 기준',['일평균','기간 합계','역당 일평균'],horizontal=True)
    chart(px.bar(lr.sort_values(cm),x=cm,y='노선',orientation='h',color_discrete_sequence=[COLOR],height=max(350,len(lr)*25)))
    st.dataframe(lr.round(1),hide_index=True,use_container_width=True)
    st.caption('9호선과 9호선2~3단계는 노선 통계에서 합산합니다. 1~9호선 범위는 원본 노선 분류에 따르며, 다른 철도 분류로 기록된 직결 구간은 포함하지 않습니다.')
with t4:
    st.subheader('지하철역 검색 및 비교')
    options=sorted(f['역'].unique())
    defaults=list(rank['역'].head(2))
    picks=st.multiselect('비교할 역 (최대 4개)',options,default=defaults,max_selections=4)
    if not picks: st.info('역을 선택하세요.')
    else:
        part=f[f['역'].isin(picks)]
        chart(px.line(part,x='날짜',y=metric,color='역',markers=True))
        comp=station_rank(part,metric)
        chart(px.bar(comp,x='역',y='일평균',color='역'))
        st.dataframe(comp.round(1),hide_index=True,use_container_width=True)
        chart(px.line(part.melt(id_vars=['날짜','역'],value_vars=[B,A],var_name='지표',value_name='인원'),x='날짜',y='인원',color='역',line_dash='지표',title='승차·하차 비교'))
with t5:
    st.subheader('과거 동일 요일 기반 일일 승차 인원 예측')
    st.caption('최근 4주 동일 요일의 평균을 이용하는 단순 기준 모델입니다. 실시간 혼잡도 예측이 아니며 공휴일·행사·날씨는 반영하지 않습니다. 예측에는 선택 노선의 전체 데이터 기간을 사용합니다.')
    opts=sorted(base['역'].unique())
    station=st.selectbox('예측할 역',opts,index=opts.index(rank.iloc[0]['역']) if rank.iloc[0]['역'] in opts else 0)
    series=base[base['역']==station].set_index('날짜')[B].sort_index()
    predicted=forecast_history(series)
    target=st.date_input('예측일',end.date()+pd.Timedelta(days=1),min_value=end.date()+pd.Timedelta(days=1),max_value=end.date()+pd.Timedelta(days=7),key='target')
    result=next_forecast(series,pd.Timestamp(target))
    c1,c2,c3=st.columns(3)
    c1.metric('예상 승차 인원',f'{result:,.0f}명' if result is not None else '자료 부족')
    if not predicted.empty:
        actual=series.reindex(predicted.index)
        error=(actual-predicted).abs()
        c2.metric('과거 평균 절대오차 (MAE)',f'{error.mean():,.0f}명')
        valid=actual>0
        c3.metric('평균 절대 백분율 오차',f'{(error[valid]/actual[valid]).mean():.1%}' if valid.any() else '계산 불가')
        plot=pd.concat([series.rename('실제'),predicted],axis=1)
        if result is not None: plot.loc[pd.Timestamp(target),'예측']=result
        chart(px.line(plot.sort_index().rename_axis('날짜').reset_index(),x='날짜',y=['실제','예측'],markers=True))
        st.caption(f'과거 검증 {len(predicted)}일: 각 날짜 이전 4주 동일 요일만 사용해 예측하고 실제값과 비교했습니다. 실제값 0은 백분율 오차에서 제외합니다.')
    else: st.info('과거 동일 요일 자료가 충분하지 않습니다.')
with st.expander('데이터 출처 및 분석 기준'):
    st.markdown('[서울 열린데이터광장 – 서울시 지하철호선별 역별 승하차 인원 정보](https://data.seoul.go.kr/dataList/OA-12914/F/1/datasetView.do)')
    st.write('제공 파일: 2026년 9~11월 CSV. 승하차 건수는 고유 이용자 수가 아닙니다. 역명만 같은 서로 다른 역을 합치지 않기 위해 원본 노선과 역명의 조합을 기본 단위로 사용합니다. 일부 날짜의 역별 관측 수는 다를 수 있습니다. 데이터는 실제로 기록된 관측값만 집계하며 결측 역을 0명으로 간주하지 않습니다.')
    st.write('일일 승차 인원만으로 열차나 역사 내부의 실제 혼잡도를 판단할 수 없습니다.')
    csv_button(f[['날짜','원본 노선','역명',B,A]],'선택 조건 원본 데이터 다운로드','filtered_data')
