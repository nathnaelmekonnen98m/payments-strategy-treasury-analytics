"""Run after build.py. Optionally supply a recalculated workbook path."""
import sys
import numpy as np
import pandas as pd
from openpyxl import load_workbook

d = pd.read_csv("reports/daily.csv")
m = pd.read_csv("reports/monthly.csv")
a = pd.read_csv("data/payments.csv.gz")
assert a.attempt_id.is_unique and len(a) == d.attempts.sum()
assert d.day.is_unique and len(d) == 365 and len(m) == 12
assert np.isclose(a.gross.sum()/100, m.volume.sum())
assert np.allclose(d.pending, (d.merchant_due-d.payout).cumsum())
assert np.allclose(d.own_cash + d.merchant_cash,
                   65000+(d.receipts-d.payout-132000/365).cumsum())
assert np.allclose(d.stress_gap, np.maximum(0,40000+d.next_due-d.own_cash))
assert d.loc[d.day=="2025-09-03","alert"].item()
assert d.alert.sum() == len(pd.read_csv("reports/review.csv"))
book = load_workbook("reports/Model.xlsx",data_only=True)
assert np.isclose(book["Pricing"]["C7"].value, .43, atol=.0001)
for sheet,n in [("Weekly",13),("Monthly",12)]:
    for j in range(3):
        rows = np.array(list(book[sheet].values)[3+j*n:3+(j+1)*n])[:,2:].astype(float)
        cash = d.own_cash.iloc[-1] + rows[:,6].cumsum()
        assert np.allclose(rows[:,7],cash)
        assert np.allclose(rows[:,1]-rows[:,2],rows[:,3])
        assert np.allclose(rows[:,8],np.maximum(0,40000-cash))
if len(sys.argv)>1:
    other = load_workbook(sys.argv[1],data_only=True)
    for name in ["Monthly","Weekly","Pricing"]:
        for row in book[name]:
            for cell in row:
                if isinstance(cell.value,(float,int)):
                    assert np.isclose(other[name][cell.coordinate].value,cell.value), (name,cell.coordinate)
print("Passed: transaction totals, ledger, stress gaps, alert, pricing and six forecast paths.")
