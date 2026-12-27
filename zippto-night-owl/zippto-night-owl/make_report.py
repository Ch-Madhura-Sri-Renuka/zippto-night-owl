"""Build report/report.pdf from results/ (run run_analysis.py first)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("R", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("B", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("R", normal="R", bold="B", italic="R", boldItalic="B")
body = ParagraphStyle("b", fontName="R", fontSize=10, leading=14, spaceAfter=6)
h1 = ParagraphStyle("h1", parent=body, fontName="B", fontSize=15, leading=19, spaceAfter=8)
h2 = ParagraphStyle("h2", parent=body, fontName="B", fontSize=11, spaceBefore=4)
P = lambda s, st=body: Paragraph(s, st)

def table(rows, widths):
    t = Table([[P(str(c), ParagraphStyle("c", parent=body, fontSize=9, leading=12, spaceAfter=0,
               fontName="B" if i == 0 else "R")) for c in r] for i, r in enumerate(rows)], colWidths=widths)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8e8f0"))]))
    return t

memo = [
 P("CFO memo: night delivery (00:00–04:00)", h1),
 P("<b>Verdict:</b> you are right that nights lose money today, but the cause is fixed store cost and the fee waiver, not the orders themselves. Growth's habit claim is not supported for free delivery. <b>Do not scale night delivery as it runs now. Charge the fee, keep the cities that can cover their stores, and fix or close the rest.</b>"),
 P("The money (8 weeks since 28 September)", h2),
 P("Each night order earns ₹48.71 after rider and packaging, against ₹97.17 per day order. The 16 night stores cost ₹20.6 lakh, so nights lost <b>₹6.3 lakh</b>, or ₹21.52 per order (about ₹41 lakh a year at this run rate). A store-night averages 33 orders; it needs about 37 to break even when customers pay the ₹25 fee, and about 62 when delivery is free."),
 P("The habit test", h2),
 P("Free delivery lifted night orders per assigned user by 14.85% over 8 weeks. The lift fell from 37% in week 1 to zero in week 8. Among early night users, 79% were still ordering at night in weeks 5–8 in <i>both</i> groups. The 86% repeat rate therefore does not show that the waiver builds a habit. The waiver also cost ₹7.47 of margin per assigned user (95% interval ₹1.16 to ₹13.77), and showed no clear gain in day orders."),
 P("Where the loss is", h2),
 table([["City", "Night orders per store-night, fee charged", "8-week night result if all pay the fee"],
        ["Bengaluru", "42.6", "+₹0.75 lakh"], ["Mumbai", "36.7", "−₹0.06 lakh (break-even)"],
        ["Gurugram", "21.1", "−₹2.27 lakh"], ["Hyderabad", "21.5", "−₹2.11 lakh"]], [90, 190, 190]),
 Spacer(1, 8),
 P("Decisions", h2),
 P("1. <b>End the free night delivery now.</b> Estimated 8-week loss falls from ₹6.3 lakh to about ₹3.7 lakh."),
 P("2. <b>Keep Bengaluru and Mumbai.</b> Together they are about ₹0.7 lakh positive per 8 weeks with the fee."),
 P("3. <b>Gurugram and Hyderabad: run 2 night stores instead of 4 for four weeks.</b> This breaks even only if roughly 85–90% of orders move to the remaining stores. If they do not, close nights there."),
 P("4. <b>Review weekly:</b> orders per night store against the 37 break-even, night refunds (2.72% vs 1.81% by day) and day orders in the affected cities."),
 P("<b>Limits:</b> city figures scale the control group to all users, so they are estimates. Everyone could order at night, so the data cannot show whether night delivery as a whole adds demand or retention. Store cost is assumed avoidable if a night store closes."),
]

a = []
titles = ["Delivered orders after cleaning", "Net GMV by city since launch", "Night share of orders since launch",
          "AOV since launch", "On-time % since launch", "Contribution margin per order", "Most negative night CM city",
          "Night repeat rate", "Refund rate", "Duplicate rows removed", "Raw rows in UTC", "Free delivery experiment"]
answers = [
 "316,981", "1. Bengaluru ₹32,123,771.74<br/>2. Mumbai ₹29,164,027.49<br/>3. Gurugram ₹17,017,372.66<br/>4. Hyderabad ₹16,815,852.52",
 "16.89%", "Night ₹475.08; day ₹575.30", "Night 80.31%; day 66.58%", "Night −₹21.52; day ₹97.17",
 "Hyderabad, −₹52.14 per night order", "85.72% (7,687 of 8,968 customers)", "Night 2.72%; day 1.81%", "3,702", "102,224",
 "Free delivery 0.7467 (15,754 / 21,098); control 0.6501 (13,589 / 20,902); lift 14.85%"]
a += [P("The 12 business questions", h1),
      table([["#", "Question", "Answer"]] + [[i + 1, t, v] for i, (t, v) in enumerate(zip(titles, answers))], [28, 170, 272]),
      Spacer(1, 8), P("Queries: sql/02_questions.sql, one labelled block per question; results/answers.md pairs each with its output.")]

w = pd.read_csv("results/weekly_lift.csv")
plt.figure(figsize=(7, 3))
plt.plot(w.week, w.free_delivery, marker="o", label="Free delivery")
plt.plot(w.week, w.control, marker="o", label="Control (fee charged)")
plt.ylim(0); plt.xlabel("Week since launch"); plt.ylabel("Night orders per assigned user"); plt.legend(); plt.tight_layout()
plt.savefig("report/weekly_lift.png", dpi=180)

ev = [P("Evidence and method", h1), Image("report/weekly_lift.png", width=470, height=201),
 P("Cleaning", h2),
 P("Order of steps: (1) convert UTC rows (legacy_pos, ending in Z) to IST and map 13 city spellings to 4 cities; (2) keep one row per order_id and status, removing 3,702 rows (3,685 if test rows are dropped first); (3) remove test orders; (4) keep delivered orders and join refund rows to their parent order."),
 P("Margin definition", h2),
 P("Net revenue = 22% × (GMV − discount) + delivery fee. Subtract rider cost by IST hour and ₹7 packaging. Night also carries ₹2,300 × 16 night-enabled stores × 56 nights. As in the cost sheet, refunds are not deducted. Deducting the 22% margin on refunded GMV would give about −₹24.36 per night order and ₹94.88 per day order."),
 P("Experiment reading", h2),
 P("Every assigned user is in the denominator, including those with no orders. The difference in night orders per user is 0.097 (95% interval 0.067 to 0.126). The difference in day orders is 0.033 (−0.026 to 0.091), which includes zero. The weekly decline is descriptive; 8 weeks cannot show what happens after the waiver is removed."),
]
doc = SimpleDocTemplate("report/report.pdf", pagesize=A4, leftMargin=54, rightMargin=54, topMargin=46, bottomMargin=40,
                        title="Zippto Night Owl: report and CFO memo")
doc.build(memo + [PageBreak()] + a + [PageBreak()] + ev)
