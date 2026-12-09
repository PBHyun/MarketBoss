import pandas as pd
import yfinance as yf
from engine import number, macro_regime

def close(history):
    return history['Close'].dropna()

def tech(h):
    c=close(h); d=c.diff(); gain=d.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); loss=(-d.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    rsi=100-100/(1+gain/loss.replace(0,float('nan')))
    rsi=rsi.mask((loss==0)&(gain>0),100).mask((loss==0)&(gain==0),50)
    mid=c.rolling(20).mean(); sd=c.rolling(20).std(ddof=0); macd=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean()
    h=h.copy(); h['MA20']=mid; h['BB Upper']=mid+2*sd; h['BB Lower']=mid-2*sd; h['RSI14']=rsi; h['MACD']=macd; h['MACD Signal']=macd.ewm(span=9,adjust=False).mean()
    last=h.iloc[-1]; base=c.loc[c.index<=c.index[-1]-pd.DateOffset(months=3)]; ret=100*(c.iloc[-1]/base.iloc[-1]-1) if len(base) else None
    avg=h['Volume'].shift(1).rolling(20).mean().iloc[-1]
    metrics={'종가':number(c.iloc[-1]),'3개월 수익률(%)':number(ret),'RSI14':number(last['RSI14']),'MACD':number(last['MACD']),'MACD Signal':number(last['MACD Signal']),'볼린저 상단':number(last['BB Upper']),'볼린저 하단':number(last['BB Lower']),'거래량/직전20일 평균':number(last['Volume']/avg) if avg>0 else None}
    return h,metrics

def row_value(df,labels,col):
    for label in labels:
        if label in df.index and col in df.columns:
            v=number(df.loc[label,col]);
            if v is not None: return v
    return None

def fetch_stock(symbol):
    t=yf.Ticker(symbol); h=t.history(period='1y',auto_adjust=False)
    if h.empty: raise ValueError('주가 자료 없음: '+symbol)
    h=h.dropna(subset=['Close']); h,metrics=tech(h)
    try: info=t.info or {}
    except Exception: info={}
    try: inc=t.quarterly_income_stmt
    except Exception: inc=pd.DataFrame()
    try: bal=t.quarterly_balance_sheet
    except Exception: bal=pd.DataFrame()
    try: cf=t.quarterly_cashflow
    except Exception: cf=pd.DataFrame()
    quarters=[]
    for col in sorted(inc.columns,reverse=True)[:4]:
        rev=row_value(inc,['Total Revenue','Operating Revenue'],col); op=row_value(inc,['Operating Income'],col); eps=row_value(inc,['Diluted EPS','Basic EPS'],col)
        ca=row_value(bal,['Current Assets'],col); cl=row_value(bal,['Current Liabilities'],col)
        quarters.append({'분기말':str(col.date()),'매출':rev,'영업이익':op,'영업이익률(%)':100*op/rev if op is not None and rev else None,'EPS':eps,'FCF':row_value(cf,['Free Cash Flow'],col),'총부채(차입금)':row_value(bal,['Total Debt'],col),'유동비율':ca/cl if ca is not None and cl and cl>0 else None})
    keys={'PER':'trailingPE','Forward PER':'forwardPE','PBR':'priceToBook','ROE(비율)':'returnOnEquity','PEG':'trailingPegRatio','시가총액':'marketCap','최근분기 매출 YoY(비율)':'revenueGrowth','최근분기 이익 YoY(비율)':'earningsQuarterlyGrowth'}
    return {'ticker':symbol,'name':info.get('longName') or symbol,'asof':str(h.index[-1].date()),'currency':info.get('financialCurrency') or '미확인','price_currency':info.get('currency') or '미확인','quarters':quarters,'valuation':{k:number(info.get(v)) for k,v in keys.items()},'technical':metrics,'history':h,'source':f'https://finance.yahoo.com/quote/{symbol}/financials/','price_source':f'https://finance.yahoo.com/quote/{symbol}/history/','valuation_source':f'https://finance.yahoo.com/quote/{symbol}/key-statistics/','notes':'Yahoo Finance 비공식 인터페이스. 재무는 분기말이며 공시일과 다름. 밸류에이션은 조회 시점 스냅샷으로 종가 기준과 다를 수 있음. 기술지표는 미수정 종가 기준, 분할/배당 영향 가능.'}

def fetch_macro():
    series=[('S&P 500','^GSPC','drawdown'),('NASDAQ','^IXIC','drawdown'),('KOSPI','^KS11','drawdown'),('KOSDAQ','^KQ11','drawdown'),('VIX','^VIX','vix'),('미국 10년물','^TNX','yield'),('USD/KRW','KRW=X','fx')]
    out=[]
    for name,sym,kind in series:
        item={'항목':name,'종가':None,'변화':None,'판정':'자료 없음','기준일':None,'비교기준일':None,'단위':'%p' if kind=='yield' else '%','출처':f'https://finance.yahoo.com/quote/{sym}/history/'}
        try:
            h=yf.Ticker(sym).history(period='1y',auto_adjust=False); c=close(h)
            if c.empty: raise ValueError()
            v=float(c.iloc[-1]); item.update({'종가':v,'기준일':str(c.index[-1].date())})
            if kind=='drawdown':
                high=h['High'].dropna(); delta=100*(v/high.max()-1) if len(high) and high.max()>0 else None
                if len(high): item['비교기준일']=str(high.idxmax().date())
                item['변화 기준']='최근 1년 장중 고점 대비'
            elif kind in ('yield','fx'):
                b=c.loc[c.index<=c.index[-1]-pd.DateOffset(months=3)]; delta=(v-float(b.iloc[-1]) if kind=='yield' else 100*(v/float(b.iloc[-1])-1)) if len(b) else None
                if len(b): item['비교기준일']=str(b.index[-1].date())
                item['변화 기준']='3개월 전 대비'
            else: delta=v; item['변화 기준']='현재 수준'
            item['변화']=number(delta) if kind!='vix' else None; item['판정']=macro_regime(number(delta),kind)
        except Exception: pass
        out.append(item)
    return out
