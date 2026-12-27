# Zippto Night Owl

Should Zippto keep delivering from midnight to 4 AM? Cleaned-data answers to the 12 business questions, an experiment read-out, a dashboard and a one-page CFO memo.

**Short answer:** nights lose about ₹6.3 lakh in 8 weeks (−₹21.52 per order). The free-delivery lift faded to zero by week 8. Charge the fee, keep Bengaluru and Mumbai, and test fewer night stores in Gurugram and Hyderabad.

- Report and CFO memo: [report/report.pdf](report/report.pdf)
- Answers with queries: [results/answers.md](results/answers.md)

## Layout
| Path | Contents |
|---|---|
| `sql/01_clean.sql` | cleaning and order-level table |
| `sql/02_questions.sql` | the 12 questions |
| `sql/03_deep_dive.sql` | weekly lift, retention, city break-even |
| `run_analysis.py` | runs the SQL (DuckDB), writes `results/` and `dashboard_data/` |
| `make_report.py` | builds the PDF (report text and answer values are written in this file) |
| `app.py` | Streamlit dashboard |

## Reproduce
Unzip the challenge dataset into `data/` (not committed), then:

```bash
pip install -r requirements-analysis.txt
python run_analysis.py
streamlit run app.py          # pip install -r requirements.txt
```

The report also needs `matplotlib`, `reportlab` and the DejaVu fonts (the path in `make_report.py` is for Linux).
