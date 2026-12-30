"""Regenerate the synthetic case and management reports. Run from repo root."""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

rng = np.random.default_rng(2027)
dates = pd.date_range("2025-01-01","2025-12-31")
frames = []
for i,date in enumerate(dates):
    n = rng.poisson(345*(1+i/1200)*(1.18 if date.weekday()>4 else 1))
    merchant = rng.integers(i//30*6,300+i//30*6,n)
    ok = rng.random(n)<(.76 if i in (99,245) else .965)
    gross = np.rint(rng.lognormal(4.55,.68,n)*100).astype(int)*ok
    fee = np.rint(.029*gross).astype(int)
    cost = np.rint(.018*gross).astype(int)
    u = rng.random(n)
    refund = gross*(u<.025)
    dispute = gross*((u>=.025)&(u<.029))
    loss = np.rint(dispute*.25).astype(int)
    frames.append(pd.DataFrame(dict(day=str(date.date()),merchant=merchant,ok=ok.astype(int),
        gross=gross,fee=fee,cost=cost,refund=refund,dispute=dispute,loss=loss)))
raw = pd.concat(frames,ignore_index=True)
raw.index.name="attempt_id"
raw.to_csv("data/payments.csv.gz",compression={"method":"gzip","mtime":0})
db = sqlite3.connect(":memory:")
raw.to_sql("payments",db)
db.executescript(Path("metrics.sql").read_text())
d = pd.read_sql("select * from daily order by day",db)
m = pd.read_sql("select * from monthly",db)
m.to_csv("reports/monthly.csv",index=False)
# Closing balances after today's inflows and contracted payouts.
net = d.tpv-d.refunds-d.disputes-d.cost
d["receipts"] = net.shift(2,fill_value=0)
d["payout"] = d.merchant_due.shift(3,fill_value=0)
d["pending"] = (d.merchant_due-d.payout).cumsum()
d["merchant_cash"] = (d.merchant_due.shift(2,fill_value=0)-d.payout).cumsum()
d["own_cash"] = 65000+(d.receipts-d.merchant_due.shift(2,fill_value=0)-11000*12/365).cumsum()
d["next_due"] = d.merchant_due.shift(2,fill_value=0)
d["coverage"] = (d.own_cash+d.merchant_cash)/d.next_due.replace(0,np.nan)
# Remove the prefunded merchant balance and protect a 40k operating floor.
d["stress_gap"] = (d.next_due+40000-d.own_cash).clip(lower=0)
d["success"] = d.captured/d.attempts
d["gp"] = d.revenue-d.cost-d.losses
features = d[["tpv","success","gp"]].copy()
features["dispute_share"] = d.disputes/d.tpv
model = IsolationForest(random_state=27,contamination=.04,n_estimators=200)
model.fit(features.iloc[:181])
d["alert"] = (model.predict(features)==-1)&(d.index>=181)
d["comment"] = ""
for i in d.index[d.alert]:
    hist = features.iloc[i-28:i]
    delta = features.iloc[i]-hist.mean()
    key = (delta/hist.std()).abs().idxmax()
    fmt = "+.2%" if key in ("success","dispute_share") else "+,.0f"
    unit = " (rate difference)" if "%" in fmt else " USD"
    d.loc[i,"comment"] = f"{key} vs prior 28-day mean: {delta[key]:{fmt}}{unit}"
d.to_csv("reports/daily.csv",index=False)
d[d.alert].to_csv("reports/review.csv",index=False)
volume = m.volume.iloc[-1]
variable = .018+d.losses.sum()/d.tpv.sum()
hurdle = (.029-variable)/(.026-variable)-1
assert len(raw)>100000 and raw.ok.sum()>100000
assert np.allclose(d.merchant_cash,d.next_due)
assert np.allclose(d.pending,d.merchant_cash+d.merchant_due+d.merchant_due.shift(fill_value=0))
assert np.allclose(net-d.merchant_due,d.gp)
assert np.isclose(m.profit.sum(),d.gp.sum())
assert np.isclose((1+hurdle)*(.026-variable),.029-variable)
assert m.retention.dropna().between(0,1).all() and d.own_cash.min()>0
print(len(raw),raw.ok.sum(),d.tpv.sum(),d.gp.sum(),variable,hurdle,d.alert.sum(),d.own_cash.iloc[-1],volume,d.stress_gap.max())
print(d[d.alert][["day","comment"]].head())
import xlsxwriter as xw
book=xw.Workbook("reports/Model.xlsx")
title=book.add_format(dict(bg_color="#123047",font_color="white",bold=True,valign="vcenter"))
head=book.add_format(dict(bg_color="#087D79",font_color="white",bold=True,valign="vcenter"))
def style(pattern,edit=False):
    return book.add_format(dict(num_format=pattern,font_color="#155ECB" if edit else "#15354B",
        bg_color="#E2F2FF" if edit else "#F1F7F7"))
usd,pct= '#,##0;[Red](#,##0);0','0.00%'
money,rate=style(usd),style(pct)
def page(name,label,cols):
    s=book.add_worksheet(name)
    s.hide_gridlines(2)
    s.freeze_panes(3,1)
    s.set_column(0,len(cols)-1,16)
    s.set_column(0,0,21)
    s.merge_range(0,0,0,len(cols)-1,label,title)
    s.set_row(0,30)
    s.set_row(2,23)
    s.write_row(2,0,cols,head)
    s.set_landscape()
    s.fit_to_pages(1,1)
    return s
a=page("Inputs","01    /    Scenario assumptions     •     USD     •     Blue cells are editable",
       ["Driver","Downside","Base","Upside","Definition","Units"])
a.set_column(4,4,46)
from forecast import project
params=[[],[],[]]
for i,(name,values,note,pattern) in enumerate([
 ("Volume",[volume]*3,"December captured volume",usd),
 ("Growth",[-.03,.02,.05],"Monthly volume change",pct),
 ("Take rate",[.026,.029,.029],"Revenue per dollar captured",pct),
 ("Cost rate",[variable+.001,variable,variable],"Processing plus expected losses",pct),
 ("Operating costs",[12500,11000,11000],"Monthly fixed costs",usd),
 ("Opening cash",[d.own_cash.iloc[-1]]*3,"Unrestricted at year end",usd),
 ("Minimum cash",[40000]*3,"Internal operating floor",usd),
 ("Prior 2 days GP",[d.gp.tail(2).sum()]*3,"Unsettled gross profit at year end",usd)],3):
    for j,x in enumerate(values): params[j].append(x)
    a.write(i,0,name)
    a.write_row(i,1,values,style(pattern,True))
    a.write(i,4,note)
    a.write(i,5,"USD" if pattern==usd else "%")
for weekly in (False,True):
    s=page("Weekly" if weekly else "Monthly",
       "02    /    13-week treasury forecast" if weekly else "03    /    12-month operating forecast",
       ["Scenario","Period","TPV","Revenue","Direct costs","Gross profit","Cash GP","OpEx","Net flow","Closing cash","Gap to floor"])
    n=13 if weekly else 12
    for j,c in enumerate("BCD"):
        ref=f"Inputs!${c}$"
        for t,cache in enumerate(project(params[j],weekly),1):
            r=3+j*n+t
            s.write(r-1,0,["Downside","Base","Upside"][j])
            s.write(r-1,1,t)
            scale="*12*7/365" if weekly else ""
            power=f"B{r}*7*12/365" if weekly else f"B{r}"
            lag="2/7" if weekly else "2*12/365"
            carry=f"F{r-1}*{lag}" if t>1 else ref+"11"
            prior=f"J{r-1}" if t>1 else ref+"9"
            fields=[f"{ref}4*(1+{ref}5)^({power}){scale}",f"C{r}*{ref}6",f"C{r}*{ref}7",
                f"D{r}-E{r}",f"F{r}*(1-{lag})+{carry}",ref+"8"+scale,f"G{r}-H{r}",f"{prior}+I{r}",f"MAX(0,{ref}10-J{r})"]
            for k,expr in enumerate(fields,2):
                s.write_formula(r-1,k,"="+expr,money,cache[k-2])
    s.conditional_format(f"K4:K{3+3*n}",dict(type="cell",criteria=">",value=0,format=book.add_format({"bg_color":"#FFCCBA"})))
p=page("Pricing","04    /    Price test     •     Base economics at alternative fee rates",
       ["New fee","Revenue lift*","GP lift*","GP at +20%","Change in GP"])
p.set_column(1,4,21)
for r in range(4,12):
    fee=.029-(r-4)*.001
    alt=volume*1.2*(fee-variable)
    cache=[.029/fee-1,(.029-variable)/(fee-variable)-1,alt,alt-volume*(.029-variable)]
    p.write(r-1,0,.029-(r-4)*.001,style(pct,True))
    for k,expr in enumerate([f"Inputs!C6/A{r}-1",f'IF(A{r}<=Inputs!C7,"No breakeven",(Inputs!C6-Inputs!C7)/(A{r}-Inputs!C7)-1)',f"Inputs!C4*1.2*(A{r}-Inputs!C7)",f"D{r}-Inputs!C4*(Inputs!C6-Inputs!C7)"],1):
        p.write_formula(r-1,k,"="+expr,rate if k<3 else money,cache[k-1])
p.merge_range("A13:E13","* Incremental volume required to preserve December run-rate revenue or gross profit.",title)
s=page("Treasury","05    /    Daily treasury monitor     •     Frozen historical values     •     USD",
       ["Date","Own cash","Merchant cash","Pending","Payout today","Due next day","Coverage","Stress gap"])
for i,row in d[["day","own_cash","merchant_cash","pending","payout","next_due","coverage","stress_gap"]].iterrows():
    for k,value in enumerate(row):
        if pd.notna(value):
            s.write(i+3,k,value,None if not k else rate if k==6 else money)
s.autofilter("A3:H368")
s.fit_to_pages(1,0)
s.repeat_rows(0,2)
book.close()
exec(Path("visuals.py").read_text())
