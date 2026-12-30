"""Report rendering. Variables come from the completed build."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import FuncFormatter
ink,green,orange,blue="#112D43","#007D70","#C95032","#4364BC"
plt.rcParams.update({"text.color":ink,"axes.edgecolor":"white","axes.spines.top":False,
 "axes.spines.right":False,"xtick.color":ink,"ytick.color":ink,"text.parse_math":False})
def tidy(ax):
    ax.grid(axis="y",color="#DFE7EC")
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=8)
def chart(ax,series,title):
    for y,color,label in series:
        ax.plot(dates,y/1000,color=color,label=label,lw=1.4)
    tidy(ax)
    ax.set_title(title,loc="left",weight="bold",pad=12)
    ax.legend(frameon=False,ncol=2,fontsize=9,loc="upper left")
    ax.margins(x=.01,y=.32)
    ax.set_xticks(dates[::60],dates[::60].strftime("%b %d"))
fig=plt.figure(figsize=(15,8))
fig.text(.05,.92,"Daily liquidity and merchant settlements",size=24,weight="bold")
fig.text(.95,.92,"2025    /    SIMULATED USD",ha="right",color=green,weight="bold")
for i,(label,x) in enumerate([("Captured volume",f"${d.tpv.sum()/1e6:.2f}M"),("Closing own cash",f"${d.own_cash.iloc[-1]:,.0f}"),("Peak daily payout",f"${d.payout.max():,.0f}"),("Worst stress gap",f"${d.stress_gap.max():,.0f}")]):
    fig.text(.05+i*.235,.81,label,size=13)
    fig.text(.05+i*.235,.745,x,size=23,color=green,weight="bold")
chart(fig.add_axes([.06,.43,.40,.22]),[(d.own_cash,green,"Own cash"),(d.merchant_cash,blue,"Merchant cash")],"Cash held  /  $k")
chart(fig.add_axes([.55,.43,.4,.22]),[(d.pending,ink,"All pending"),(d.payout,green,"Paid today")],"Merchant obligations  /  $k")
ax=fig.add_axes([.06,.13,.89,.18])
ax.fill_between(dates,d.stress_gap/1000,color=orange)
tidy(ax)
ax.set_title("Shortfall if prefunding is delayed while preserving $40k of own cash  /  $k",loc="left",weight="bold")
ax.set_xticks(dates[::31],dates[::31].strftime("%b"))
ax.margins(x=0)
fig.text(.06,.03,"Each day is a separate shock. Merchant cash is reserved for payouts. No base-case payout was missed.",size=11)
fig.savefig("reports/dashboard.png",dpi=135)
plt.close(fig)
with PdfPages("reports/Decision.pdf") as pdf:
    def slide(i,title,body,footer):
        global fig
        fig=plt.figure(figsize=(14,7.875))
        fig.text(.06,.91,f"FINANCE & STRATEGY     /     PAYMENTS                                         SYNTHETIC CASE     •     {i:02} / 06",size=14,color=green,weight="bold")
        fig.text(.06,.78,title,size=29,weight="bold")
        fig.text(.06,.67,body,size=16,linespacing=1.4)
        fig.text(.06,.06,footer,size=13,color=green,weight="bold")
        ax=fig.add_axes([.12,.19,.79,.39])
        tidy(ax)
        return ax
    def save():
        pdf.savefig(fig)
        plt.close(fig)
    ax=slide(1,"Keep the 2.9% fee while testing discounts","At a 2.6% fee, a 20% increase in payment volume would grow revenue but reduce gross profit.\nUse a limited pilot to measure how merchants respond.","Decision threshold     /     Require at least 43% incremental volume at the modeled cost rate.")
    vals=[100*(1.2*.026/.029-1),100*(1.2/(1+hurdle)-1)]
    ax.barh(["Revenue","Gross profit"],vals,color=[green,orange],height=.55)
    ax.axvline(0,color=ink)
    ax.set_xlim(-22,14)
    for i,v in enumerate(vals):ax.text(v/2,i,f"{v:+.1f}%",ha="center",va="center",color="white",size=16,weight="bold")
    save()
    ax=slide(2,"Each $100 captured earned about $1 in gross profit","146,824 successful payments generated $17.47M in volume during 2025.\nProcessing and dispute losses absorbed about $1.90 of every $2.90 in fees.","Source     /     SQLite monthly view. Fees are retained on refunded transactions in this simulation.")
    ax.bar(range(12),m.fees/1000,color=blue,label="Fees")
    ax.bar(range(12),m.profit/1000,color=green,label="Gross profit")
    ax.set_xticks(range(12),[x[5:] for x in m.m])
    ax.set_ylabel("Thousands of USD")
    ax.set_ylim(0,63)
    ax.legend(ncol=2,frameon=False)
    save()
    ax=slide(3,"Revenue breaks even well before gross profit","A 30-basis-point discount reduces the amount earned per dollar processed.\nThe cost rate stays fixed as a share of volume, so profit recovers more slowly.","Sensitivity     /     Required lift = old contribution rate ÷ new contribution rate − 1.")
    x=np.linspace(0,65)
    for y,color,label in [(1.2*0+.026/.029,blue,"Revenue"),(1/(1+hurdle),green,"Gross profit")]:
        ax.plot(x,((1+x/100)*y-1)*100,lw=3,label=label,color=color)
        z=(1/y-1)*100
        ax.scatter(z,0,color=color)
        ax.text(z,-8,f"{z:.1f}%",color=color,weight="bold")
    ax.axhline(0,color=ink,lw=.8)
    ax.set(xlabel="Incremental volume (%)",ylabel="Change vs current (%)")
    ax.legend(frameon=False)
    save()
    ax=slide(4,"The downside case consumes operating cash","The downside combines a 2.6% fee, falling volume, higher costs and higher monthly spending.\nThe base and upside cases keep current pricing and grow volume by 2% and 5% monthly.","Forecast     /     2026 closing unrestricted cash. Merchant obligations are accounted for separately.")
    for par,col,label in zip(params,[orange,green,blue],["Downside","Base","Upside"]):
        y=np.array(list(project(par,False)))[:,7]/1000
        ax.plot(range(1,13),y,color=col,lw=3,label=f"{label}   ${y[-1]:.0f}k")
    ax.axhline(40,color=ink,ls="--",label="Cash floor")
    ax.set(ylabel="Thousands of USD",xlabel="Month",xticks=range(1,13))
    ax.legend(frameon=False,ncol=2)
    save()
    ax=slide(5,"A one-day settlement delay can leave a $25.6k gap","On 231 dates, own cash alone could not cover the next payout and preserve a $40k floor.\nThe largest simulated gap occurred on February 11. Normal receipts covered every payout.","Treasury action     /     Test access to at least $26k in contingency funding before a pilot.")
    ax.fill_between(dates,d.stress_gap/1000,color=orange)
    ax.set_ylabel("Independent daily gap ($k)")
    save()
    ax=slide(6,"Run a controlled merchant pilot","Randomize comparable merchants by size and baseline volume. Keep the control at 2.9%.\nTrack incremental gross profit per assigned merchant over eight weeks.","Scale only if the profit uplift is credible and treasury can cover delayed receipts.")
    ax.axis("off")
    for i,(k,v) in enumerate([("01   Finance","Compare gross profit with the control, including refunds and losses."),("02   Treasury","Recheck the 13-week cash forecast and stress gap each week."),("03   Operations","Investigate failed payments, disputes and payout delays daily.")]):
        ax.text(0,.82-i*.32,k,size=17,color=green,weight="bold")
        ax.text(.28,.82-i*.32,v,size=15)
    save()
