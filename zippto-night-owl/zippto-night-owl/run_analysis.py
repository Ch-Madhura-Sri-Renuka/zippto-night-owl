"""Run the SQL, write the answer table and the small aggregates the dashboard reads."""
import re
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

con = duckdb.connect()
con.execute(Path("sql/01_clean.sql").read_text())

out = ["# Answer table\n"]
for block in Path("sql/02_questions.sql").read_text().split("-- name: ")[1:]:
    name, title, query = block.split("\n", 2)
    df = con.execute(query).df()
    df.to_csv(f"results/{name.strip()}.csv", index=False)
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns)
    rows = "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in df.astype(object).values.tolist())
    out.append(f"## {name.upper()}. {title.lstrip('- ')}\n\n{head}\n{rows}\n\n```sql\n{query.strip()}\n```\n")
    print(name, df.to_dict("records"))
Path("results/answers.md").write_text("\n".join(out))

# Dashboard aggregates
con.execute("""COPY (SELECT order_date, city, daypart, coalesce(experiment_group,'none') AS experiment_group,
  count(*) AS orders, sum(gmv) AS gmv, sum(refunded) AS refunded, sum(on_time) AS on_time,
  sum(net_revenue) AS net_revenue, sum(rider_cost) AS rider_cost, sum(packaging_cost) AS packaging_cost
  FROM orders GROUP BY ALL ORDER BY ALL) TO 'dashboard_data/daily.csv' (HEADER)""")
con.execute("""COPY (SELECT night_date, city, sum(store_cost) AS store_cost, count(*) AS store_nights
  FROM store_nights GROUP BY ALL ORDER BY ALL) TO 'dashboard_data/store_cost.csv' (HEADER)""")
con.execute("""COPY (SELECT e.customer_id, c.city, e.experiment_group,
  count(*) FILTER (WHERE o.daypart='night') AS night_orders,
  count(*) FILTER (WHERE o.daypart='day') AS day_orders,
  coalesce(sum(o.net_revenue - o.rider_cost - o.packaging_cost),0) AS variable_cm
  FROM experiment e
  JOIN read_csv('data/customers.csv') c USING (customer_id)
  LEFT JOIN orders o ON o.customer_id = e.customer_id AND o.since_launch
  GROUP BY ALL ORDER BY ALL) TO 'dashboard_data/users.csv' (HEADER)""")

# Experiment read-out: difference per assigned user with a 95% interval
u = pd.read_csv("dashboard_data/users.csv")
rows = []
for col in ["night_orders", "day_orders", "variable_cm"]:
    a = u.loc[u.experiment_group == "free_delivery", col]
    b = u.loc[u.experiment_group == "control", col]
    d = a.mean() - b.mean()
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    rows.append(dict(metric=col, free=a.mean(), control=b.mean(), diff=d, lo=d - 1.96 * se, hi=d + 1.96 * se))
exp = pd.DataFrame(rows)
exp.to_csv("results/experiment_effects.csv", index=False)
print(exp.round(4).to_string(index=False))

for block in Path("sql/03_deep_dive.sql").read_text().split("-- name: ")[1:]:
    name, query = block.split("\n", 1)
    con.execute(query).df().to_csv(f"results/{name.strip()}.csv", index=False)
