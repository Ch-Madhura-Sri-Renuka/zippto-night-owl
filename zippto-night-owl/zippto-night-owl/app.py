import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    d = pd.read_csv("dashboard_data/daily.csv", parse_dates=["order_date"])
    s = pd.read_csv("dashboard_data/store_cost.csv", parse_dates=["night_date"])
    u = pd.read_csv("dashboard_data/users.csv")
    return d, s, u


d, s, u = load()
st.title("Zippto Night Owl: do midnight deliveries pay?")
st.caption("Night = 00:00-04:00 IST. Cleaned, delivered orders. Contribution margin (CM) includes night store cost.")

cities = sorted(d.city.unique())
sel = st.sidebar.multiselect("City", cities, default=cities) or cities
lo, hi = d.order_date.min().date(), d.order_date.max().date()
dates = st.sidebar.date_input("Dates", (pd.Timestamp("2026-09-28").date(), hi), min_value=lo, max_value=hi)
if len(dates) != 2:
    st.stop()
a, b = map(pd.Timestamp, dates)
d = d[d.city.isin(sel) & d.order_date.between(a, b)]
s = s[s.city.isin(sel) & s.night_date.between(a, b)]
u = u[u.city.isin(sel)]
if d.empty:
    st.warning("No orders for this selection.")
    st.stop()


def summary(keys):
    g = d.groupby(keys)[["orders", "gmv", "refunded", "on_time", "net_revenue", "rider_cost", "packaging_cost"]].sum()
    return g.assign(cm=g.net_revenue - g.rider_cost - g.packaging_cost)


t = summary("daypart")
store = s.store_cost.sum()
night = t.loc["night"] if "night" in t.index else None
day = t.loc["day"] if "day" in t.index else None
k = st.columns(5)
k[0].metric("Delivered orders", f"{int(t.orders.sum()):,}")
k[1].metric("Net GMV", f"₹{(t.gmv.sum() - t.refunded.sum()) / 1e7:.2f} Cr")
k[2].metric("Night share", f"{(night.orders if night is not None else 0) / t.orders.sum():.1%}")
if night is not None:
    k[3].metric("Night CM / order", f"₹{(night.cm - store) / night.orders:.2f}")
if day is not None:
    k[4].metric("Day CM / order", f"₹{day.cm / day.orders:.2f}")

table = pd.DataFrame({
    "Orders": t.orders, "AOV (₹)": t.gmv / t.orders, "On-time %": 100 * t.on_time / t.orders,
    "Refund %": 100 * t.refunded / t.gmv,
    "CM / order (₹)": (t.cm - [store if i == "night" else 0 for i in t.index]) / t.orders,
})
st.dataframe(table.round(2), width="stretch")

c1, c2 = st.columns(2)
n = d[d.daypart == "night"].assign(cm=lambda x: x.net_revenue - x.rider_cost - x.packaging_cost)
if not n.empty:
    pl = (n.groupby("city").cm.sum() - s.groupby("city").store_cost.sum()).dropna().rename("Night P&L (₹)")
    c1.subheader("Night profit / loss by city")
    c1.plotly_chart(px.bar(pl.reset_index(), x="city", y="Night P&L (₹)"), width="stretch")

    users = u.groupby("experiment_group").size()
    w = n.assign(week=((n.order_date - pd.Timestamp("2026-09-28")).dt.days // 7) + 1)
    w = w.groupby(["week", "experiment_group"]).orders.sum().reset_index()
    w["Night orders per assigned user"] = w.orders / w.experiment_group.map(users)
    c2.subheader("Experiment: the free-delivery lift by week")
    c2.plotly_chart(px.line(w, x="week", y="Night orders per assigned user", color="experiment_group", markers=True),
                    width="stretch")
    c2.caption("Partial weeks at the edges of the date filter read low for both groups.")

st.subheader("Experiment since launch, per assigned user (city filter applies; date filter does not)")
e = u.groupby("experiment_group")[["night_orders", "day_orders", "variable_cm"]].mean()
e.columns = ["Night orders", "Day orders", "CM before store cost (₹)"]
st.dataframe(e.round(3), width="stretch")
