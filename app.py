import os,json,re
from datetime import datetime, timezone
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from openai import OpenAI
from engine import ROLES,STRATEGIES,analyze,allocate,vote_score,abstain
from data import fetch_stock,fetch_macro

st.set_page_config(page_title='MarketBoss | AI Investment Committee',page_icon='📊',layout='wide')
st.title('MarketBoss')
st.caption('AI INVESTMENT COMMITTEE  /  개인 연구용 v0.1')
st.info('실제 투자자 의견이 아닌 가상 분석 역할입니다. 주문 기능 없음. AI 신호와 확신도는 수익률 예측이나 확률이 아닙니다.')

def secret(name):
    try: return st.secrets.get(name,os.getenv(name,''))
    except Exception: return os.getenv(name,'')

@st.cache_data(ttl=1800,show_spinner=False)
def stock(sym): return fetch_stock(sym)
@st.cache_data(ttl=900,show_spinner=False)
def macro(): return fetch_macro()

with st.sidebar:
    st.header('분석 설정')
    symbols=st.text_input('종목 코드 (쉼표로 구분)','005930.KS, AAPL',help='코스피 .KS / 코스닥 .KQ / 미국 티커')
    strategy=st.selectbox('전략',list(STRATEGIES))
    cap=st.slider('종목당 최대 비중 (%)',5,25,25)/100
    model=st.text_input('OpenAI 모델',secret('OPENAI_MODEL') or 'gpt-4.1-mini')
    key=secret('OPENAI_API_KEY')
    if not key: st.warning('OpenAI API 키 미설정: 데이터·차트만 조회 가능합니다.')
    ai=st.checkbox('AI 투자위원회 실행 (API 과금)',value=False,disabled=not bool(key))
    run=st.button('분석 실행',type='primary',use_container_width=True)
    st.caption('한 종목당 최대 5회 AI 호출. 한 번에 최대 5종목.')

if run:
    syms=list(dict.fromkeys(s.strip().upper() for s in symbols.split(',') if s.strip()))
    if not syms or len(syms)>5 or any(not re.fullmatch(r'[A-Z0-9.\-^=]{1,20}',s) for s in syms): st.error('유효한 티커 1~5개를 입력하세요.'); st.stop()
    results={}; errors={}
    with st.spinner('시황 및 종목 데이터를 조회합니다.'):
        m=macro()
        for sym in syms:
            try: results[sym]={'data':stock(sym),'votes':{}}
            except Exception as e: errors[sym]=type(e).__name__
    if ai and key:
        client=OpenAI(api_key=key,timeout=60,max_retries=1)
        p=st.progress(0); total=max(1,len(results)*len(ROLES)); n=0
        for sym,r in results.items():
            for name in ROLES:
                p.progress(n/total,text=f'{sym} · {name} 분석')
                r['votes'][name]=analyze(client,model,name,r['data'],m); n+=1
        p.empty()
    else:
        for r in results.values(): r['votes']={name:abstain('AI 미실행') for name in ROLES}
    st.session_state['report']={'macro':m,'results':results,'errors':errors,'strategy':strategy,'cap':cap,'ai':bool(ai and key),'model':model if ai else None,'created':datetime.now(timezone.utc).isoformat()}

if 'report' not in st.session_state:
    st.markdown('### Research Desk')
    st.write('왼쪽에서 국내외 종목을 입력하고 분석 실행을 누르세요. API 키 없이도 시황·재무·기술적 지표를 조회할 수 있습니다.')
    st.stop()
r=st.session_state['report']; results=r['results']; m=r['macro']
st.caption('조회 기록 UTC: '+r['created']+' · 시장별 최근 수신 거래일은 서로 다를 수 있습니다. 장중 값 가능.')
for sym,e in r['errors'].items(): st.warning(f'{sym}: 조회 실패 ({e})')
with st.expander('MACRO CENTER',expanded=True):
    st.dataframe(pd.DataFrame(m),hide_index=True,use_container_width=True)
    st.caption('Yahoo Finance 보조 데이터. 정책금리·FOMC 확률·VKOSPI·지수 PER·경제 일정은 이 버전에서 미제공.')
for sym,item in results.items():
    d=item['data']; votes=item['votes']; h=d['history'].tail(66)
    with st.container(border=True):
        st.subheader(f'{d["name"]} | {sym}')
        st.caption(f'가격 기준일 {d["asof"]} · 가격 통화 {d["price_currency"]} · 재무 통화 {d["currency"]}')
        cols=st.columns(4)
        for c,k in zip(cols,['종가','3개월 수익률(%)','RSI14','거래량/직전20일 평균']):
            v=d['technical'][k]; c.metric(k,f'{v:,.2f}' if v is not None else '자료 없음')
        a,b,c=st.tabs(['기술적 분석','펀더멘털','AI 투자위원회'])
        with a:
            fig=go.Figure(go.Candlestick(x=h.index,open=h.Open,high=h.High,low=h.Low,close=h.Close,name='OHLC'))
            for col in ['MA20','BB Upper','BB Lower']: fig.add_scatter(x=h.index,y=h[col],name=col,mode='lines')
            fig.update_layout(xaxis_rangeslider_visible=False,height=400); st.plotly_chart(fig,use_container_width=True)
            st.plotly_chart(px.bar(h,x=h.index,y='Volume',title='거래량'),use_container_width=True)
            fig=px.line(h,x=h.index,y='RSI14',title='RSI 14'); fig.add_hline(y=30,line_dash='dash'); fig.add_hline(y=70,line_dash='dash'); st.plotly_chart(fig,use_container_width=True)
            st.plotly_chart(px.line(h,x=h.index,y=['MACD','MACD Signal'],title='MACD'),use_container_width=True)
            st.markdown(f'[가격 원자료]({d["price_source"]})')
        with b:
            q=pd.DataFrame(d['quarters']); st.dataframe(q,hide_index=True,use_container_width=True)
            if not q.empty:
                q=q.sort_values('분기말'); x,y=st.columns(2)
                x.plotly_chart(px.bar(q,x='분기말',y='매출',title='분기 매출'),use_container_width=True)
                y.plotly_chart(px.line(q,x='분기말',y='영업이익률(%)',markers=True,title='영업이익률'),use_container_width=True)
            st.dataframe(pd.DataFrame([d['valuation']]).T.rename(columns={0:'값'}),use_container_width=True)
            st.markdown(f'[분기 재무 원자료]({d["source"]}) · [밸류에이션 원자료]({d["valuation_source"]})')
            st.caption(d['notes'])
        with c:
            rows=[{'투자자':name,**v} for name,v in votes.items()]; table=pd.DataFrame(rows)
            table['signed']=table.apply(lambda x: {'매수':1,'매도':-1}.get(x.signal,0)*x.confidence,axis=1)
            table['표시']=table.signal+' '+table.confidence.astype(str)
            fig=px.bar(table,x='signed',y='투자자',color='signal',orientation='h',text='표시',hover_data=['reason','macro'],color_discrete_map={'매수':'#159A8C','매도':'#DA7841','중립':'#88929E','기권':'#88929E'},title='독립 투자자 신호'); fig.update_xaxes(range=[-110,110]); st.plotly_chart(fig,use_container_width=True)
            st.dataframe(table[['투자자','signal','confidence','reason','macro']].rename(columns={'signal':'판단','confidence':'확신도','reason':'근거','macro':'시황 반영'}),hide_index=True,use_container_width=True)
            st.caption('AI 근거의 수치는 원자료와 직접 대조하세요. 시황 반영 점수는 AI의 설명이며 별도로 검증된 계산은 아닙니다.')
st.header('PORTFOLIO CENTER')
if not r['ai']: st.warning('AI 미실행: 목표 비중 계산을 표시하지 않습니다.')
elif results:
    for strat in [r['strategy']]+[s for s in STRATEGIES if s!=r['strategy']]:
        scores={sym:vote_score(v['votes'],strat) for sym,v in results.items()}; w,cash,cut=allocate(scores,r['cap'])
        with st.expander(strat,expanded=strat==r['strategy']):
            st.dataframe(pd.DataFrame([{'종목':s,'표결 점수':scores[s],'목표 비중(%)':100*w[s],'한도 차감(%p)':100*cut[s]} for s in w]+[{'종목':'현금','목표 비중(%)':100*cash}]),hide_index=True,use_container_width=True)
            fig=go.Figure()
            for s,v in {**w,'현금':cash}.items():
                if v>0: fig.add_bar(x=[v*100],y=['목표 비중'],orientation='h',name=s,text=f'{v*100:.1f}%')
            fig.update_layout(barmode='stack',height=180,xaxis_range=[0,100]); st.plotly_chart(fig,use_container_width=True)
    st.caption('양수 점수끼리 비례 배분 후 한도 초과분은 현금. 기권 제외, 중립 포함. 공매도·MDD·실제 계좌 잔고 미반영.')
export={**r,'results':{s:{'data':{k:v for k,v in item['data'].items() if k!='history'},'votes':item['votes']} for s,item in results.items()}}
st.download_button('분석 기록 JSON 저장',json.dumps(export,ensure_ascii=False,indent=2,allow_nan=False),file_name='marketboss_report.json',mime='application/json')
st.caption('연구용입니다. 실제 주문·자동매매·백테스트를 수행하지 않습니다.')
