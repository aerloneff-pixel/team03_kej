from pathlib import Path
import pandas as pd

DAYS = ['월','화','수','목','금','토','일']
CORE = [f'{i}호선' for i in range(1,10)] + ['9호선2~3단계']
COLS = ['사용일자','노선명','역명','승차총승객수','하차총승객수']
B, A = '승차 인원', '하차 인원'

def load_data(folder):
    files = sorted(Path(folder).glob('CARD_SUBWAY_MONTH_*.csv'))
    if not files: raise ValueError('data 폴더에 CSV 파일이 없습니다.')
    frames=[]
    for file in files:
        try: df=pd.read_csv(file,encoding='utf-8-sig',index_col=False,dtype={'사용일자':str})
        except UnicodeDecodeError: df=pd.read_csv(file,encoding='cp949',index_col=False,dtype={'사용일자':str})
        frames.append(df[COLS].copy())
    df=pd.concat(frames,ignore_index=True).rename(columns={'사용일자':'날짜','노선명':'원본 노선','역명':'역명','승차총승객수':B,'하차총승객수':A})
    df['날짜']=pd.to_datetime(df['날짜'],format='%Y%m%d',errors='raise')
    for c in [B,A]: df[c]=pd.to_numeric(df[c],errors='raise')
    if df.isna().any().any() or (df[[B,A]]<0).any().any(): raise ValueError('결측값 또는 음수 인원이 있습니다.')
    if df.duplicated(['날짜','원본 노선','역명']).any(): raise ValueError('날짜·노선·역 중복이 있습니다.')
    df['노선']=df['원본 노선'].replace({'9호선2~3단계':'9호선'})
    df['역']=df['역명']+' ('+df['원본 노선']+')'
    df['요일']=df['날짜'].dt.dayofweek.map(dict(enumerate(DAYS)))
    df['구분']=df['날짜'].dt.dayofweek.map(lambda x:'평일' if x<5 else '주말')
    df['월']=df['날짜'].dt.strftime('%Y-%m')
    return df.sort_values(['날짜','역']).reset_index(drop=True)

def station_rank(df, metric, mode='일평균'):
    grouped=df.groupby('역')[metric].agg(['sum','mean','count']).reset_index().rename(columns={'sum':'기간 합계','mean':'일평균','count':'관측일수'})
    return grouped.sort_values(mode,ascending=False).reset_index(drop=True)

def daily_totals(df, metric):
    return df.groupby('날짜',as_index=False)[metric].sum().sort_values('날짜')

def weekday_summary(df, metric):
    daily=daily_totals(df,metric)
    daily['요일']=daily['날짜'].dt.dayofweek.map(dict(enumerate(DAYS)))
    return daily.groupby('요일')[metric].mean().reindex(DAYS).dropna().rename('일평균').reset_index()

def weekend_table(df, metric):
    table=df.groupby(['역','구분'])[metric].mean().unstack().reindex(columns=['평일','주말']).dropna().reset_index()
    table['주말 변화율 (%)']=(table['주말']/table['평일'].where(table['평일']>0)-1)*100
    return table.dropna(subset=['주말 변화율 (%)'])

def forecast_history(series):
    s=series.sort_index().astype(float)
    preds={}
    for t in s.index:
        prev=[s.get(t-pd.Timedelta(days=7*i)) for i in range(1,5)]
        if all(pd.notna(v) for v in prev): preds[t]=sum(prev)/4
    return pd.Series(preds,dtype=float,name='예측')

def next_forecast(series,target):
    vals=[series.get(target-pd.Timedelta(days=7*i)) for i in range(1,5)]
    return None if any(pd.isna(v) for v in vals) else sum(vals)/4
