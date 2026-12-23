from pathlib import Path
import pandas as pd, json, os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if Path(FONT).exists():
    pdfmetrics.registerFont(TTFont('DejaVu', FONT))
    pdfmetrics.registerFont(TTFont('DejaVu-Bold', FONT_BOLD))
    BODY_FONT='DejaVu'; BOLD_FONT='DejaVu-Bold'
else:
    BODY_FONT='Helvetica'; BOLD_FONT='Helvetica-Bold'
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'/'processed'; R=ROOT/'reports'; R.mkdir(exist_ok=True)
# Final answers and compact SQL used
rows=[
('Q1','Clean delivered orders (all 16 weeks)','316,981 orders',"SELECT COUNT(*) FROM delivered_clean;"),
('Q2','Net GMV by city since launch (ranked)','1 Bengaluru ₹32,123,771.74; 2 Mumbai ₹29,164,027.49; 3 Gurugram ₹17,017,372.66; 4 Hyderabad ₹16,815,852.52',"SELECT city, SUM(gmv-refund_gmv) AS net_gmv FROM delivered_clean WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY city ORDER BY net_gmv DESC;"),
('Q3','Night share of delivered orders since launch','16.89% (29,343 of 173,726)',"SELECT 100.0*COUNT(*) FILTER (WHERE is_night)/COUNT(*) FROM delivered_clean WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00';"),
('Q4','AOV (GMV) since launch','Night ₹475.08; Day ₹575.30',"SELECT is_night, AVG(gmv) FROM delivered_clean WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY is_night;"),
('Q5','On-time delivery since launch','Night 80.31%; Day 66.58%',"SELECT is_night, 100.0*AVG((delivered_minutes<=promised_minutes)::int) FROM delivered_clean WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY is_night;"),
('Q6','Contribution margin per order since launch','Night −₹21.52; Day +₹97.17',"SELECT is_night, AVG(contribution_margin) FROM delivered_costed WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY is_night;"),
('Q7','City with most negative night CM/order','Hyderabad: −₹52.14 per night order',"SELECT city, AVG(contribution_margin) FROM delivered_costed WHERE is_night AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY city ORDER BY AVG(contribution_margin) ASC LIMIT 1;"),
('Q8','Night repeat rate','85.72% (7,687 of 8,968 night customers)',"WITH c AS (SELECT customer_id, COUNT(*) n FROM delivered_costed WHERE is_night AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY customer_id) SELECT 100.0*COUNT(*) FILTER (WHERE n>=2)/COUNT(*) FROM c;"),
('Q9','Refund rate (refunded GMV / GMV)','Night 2.72%; Day 1.81%',"SELECT is_night, 100.0*SUM(refund_gmv)/SUM(gmv) FROM delivered_costed WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY is_night;"),
('Q10','Duplicate order rows removed','3,702 rows (3,702 repeated order IDs; 1,133 exact duplicate rows)',"SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM orders_raw;"),
('Q11','Raw rows with UTC timestamps','102,224 rows (legacy_pos)',"SELECT COUNT(*) FROM orders_raw WHERE source_system='legacy_pos';"),
('Q12','Night orders per assigned user; free delivery vs control','Free 0.7467; Control 0.6501; Lift +14.85% (bootstrap 95% CI +10.14% to +19.62%)',"WITH n AS (SELECT customer_id,COUNT(*) night_orders FROM delivered_costed WHERE is_night AND created_at_ist>=TIMESTAMP '2026-09-28 00:00:00' GROUP BY customer_id), g AS (SELECT a.experiment_group,COUNT(*) assigned_users,SUM(COALESCE(n.night_orders,0))::numeric/COUNT(*) orders_per_user FROM experiment_assignment a LEFT JOIN n USING(customer_id) GROUP BY a.experiment_group) SELECT max(orders_per_user) FILTER (WHERE experiment_group='free_delivery') AS free_delivery_orders_per_user, max(orders_per_user) FILTER (WHERE experiment_group='control') AS control_orders_per_user, 100.0*(max(orders_per_user) FILTER (WHERE experiment_group='free_delivery')/max(orders_per_user) FILTER (WHERE experiment_group='control')-1) AS lift_pct FROM g;")]
answers=pd.DataFrame(rows,columns=['question_id','business_question','answer','query_used'])
answers.to_csv(D/'answers_with_queries.csv',index=False)

styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleCenter',parent=styles['Title'],alignment=TA_CENTER,fontName= BOLD_FONT,fontSize=22,leading=26,textColor=colors.HexColor('#14213d'),spaceAfter=6))
styles.add(ParagraphStyle(name='SubCenter',parent=styles['Normal'],alignment=TA_CENTER,fontName=BODY_FONT,fontSize=9,textColor=colors.HexColor('#52616b'),spaceAfter=14))
styles.add(ParagraphStyle(name='H1x',parent=styles['Heading1'],fontName=BOLD_FONT,fontSize=15,leading=18,textColor=colors.HexColor('#14213d'),spaceBefore=10,spaceAfter=6))
styles.add(ParagraphStyle(name='H2x',parent=styles['Heading2'],fontName=BOLD_FONT,fontSize=11,leading=14,textColor=colors.HexColor('#264653'),spaceBefore=7,spaceAfter=4))
styles.add(ParagraphStyle(name='Bodyx',parent=styles['BodyText'],fontName=BODY_FONT,fontSize=8.6,leading=12,spaceAfter=5))
styles.add(ParagraphStyle(name='Smallx',parent=styles['BodyText'],fontName=BODY_FONT,fontSize=7.2,leading=9))
styles.add(ParagraphStyle(name='Tinyx',parent=styles['BodyText'],fontName=BODY_FONT,fontSize=6.4,leading=8))

def P(txt,style='Bodyx'): return Paragraph(txt,styles[style])
def table(data,widths=None,font=7,header=True):
    t=Table(data,colWidths=widths,repeatRows=1 if header else 0,hAlign='LEFT')
    cmds=[('GRID',(0,0),(-1,-1),0.35,colors.HexColor('#d5dce3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('FONTSIZE',(0,0),(-1,-1),font),('FONTNAME',(0,0),(-1,-1),BODY_FONT)]
    if header: cmds += [('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf0f6')),('TEXTCOLOR',(0,0),(-1,0),colors.HexColor('#14213d')),('FONTNAME',(0,0),(-1,0),BOLD_FONT)]
    t.setStyle(TableStyle(cmds)); return t

# Main report
pdf=SimpleDocTemplate(str(R/'Zippto_Night_Owl_Analysis_Report.pdf'),pagesize=A4,rightMargin=16*mm,leftMargin=16*mm,topMargin=14*mm,bottomMargin=14*mm)
story=[]
story += [P('ZIP P T O  |  NIGHT OWL','TitleCenter'),P('Data Analyst Challenge | Analysis of 340,249 raw order rows | Dataset window: 3 Aug–22 Nov 2026','SubCenter')]
story += [P('Executive summary','H1x'),P('<b>Decision:</b> Do not scale midnight delivery or continue blanket free delivery in its current form. Night operations are loss-making at <b>−₹21.52 contribution per order</b>, while day orders contribute <b>+₹97.17</b>. Night customers show strong repeat behaviour, but higher refund rates and lower AOV do not offset night rider and store costs.','Bodyx')]
kpi=[['Clean delivered orders','Night order share','Night repeat rate','Night CM / order'],['316,981','16.89%','85.72%','−₹21.52'],['Night on-time','Day on-time','Night refund rate','Day refund rate'],['80.31%','66.58%','2.72%','1.81%']]
story.append(table(kpi,[44*mm,44*mm,44*mm,44*mm],font=8))
story += [P('Three decision-grade findings','H2x'),P('1. <b>Night demand exists:</b> 29,343 delivered night orders (16.89% of post-launch volume); 7,687 of 8,968 night customers repeated.','Bodyx'),P('2. <b>Night unit economics are negative in every city:</b> Hyderabad is worst (−₹52.14/order), followed by Gurugram (−₹50.65), Mumbai (−₹9.41) and Bengaluru (−₹1.77). No city is currently contribution-positive at night.','Bodyx'),P('3. <b>Free delivery buys frequency, not proven incremental conversion:</b> night orders per assigned user rise 14.85%, but overall and night conversion changes are not statistically significant, AOV is unchanged, and total contribution per assigned user falls ₹14.45.','Bodyx')]
story += [P('1. Data quality and cleaning','H1x'),P('Cleaning was performed before business analysis. `order_id` is the transaction key; duplicated IDs are mirrored app/legacy records. Legacy timestamps are UTC and app timestamps are naive IST. City names were standardized after trimming whitespace. Refund rows are separate negative records with an `-R` suffix and were linked to their delivered base orders. Test orders were removed.','Bodyx')]
quality=pd.read_csv(D/'data_quality_audit.csv')
qdata=[[P('Audit item','Smallx'),P('Rows / count','Smallx'),P('Treatment / after-state','Smallx')]]
for _,r in quality.iterrows(): qdata.append([P(str(r['issue']),'Smallx'),P(f"{int(r['rows']):,}",'Smallx'),P(str(r['fix_or_definition']),'Smallx')])
story.append(table(qdata,[56*mm,25*mm,92*mm],font=6.8))
story += [P('Reconciliation: 340,249 raw rows − 3,702 duplicate rows = 336,547 unique order IDs. Removing 900 unique test orders leaves 335,647 records: 316,981 delivered, 10,005 refund rows and 8,661 cancelled rows. The 10,005 unique refund rows all link to delivered base orders.','Smallx')]
story += [PageBreak(),P('2. Answers to the 12 business questions','H1x'),P('All answers use cleaned, unique, non-test delivered orders. “Since launch” means 28 Sep 2026 00:00 IST onward. Full SQL is in <b>sql/answer_queries.sql</b>; the companion CSV contains the answer and query text for every question.','Bodyx')]
# answer table compact
adata=[[P('ID','Smallx'),P('Question','Smallx'),P('Answer','Smallx'),P('Query','Smallx')]]
for qid,q,a,query in rows:
    adata.append([P(qid,'Smallx'),P(q,'Smallx'),P(a,'Smallx'),P(query,'Tinyx')])
story.append(table(adata,[10*mm,45*mm,52*mm,66*mm],font=6.4))
story += [P('3. Unit economics','H1x'),P('Net revenue follows the supplied cost sheet exactly: 22% × (GMV − discount) + delivery fee. Contribution margin subtracts rider cost by hour, ₹7 packaging per delivered order, and night store costs. Refunds are handled separately in net GMV and refund-rate calculations; they are not deducted a second time from the supplied net-revenue formula. Sensitivity: if refund GMV is additionally deducted from the goods-margin base, night/day CM becomes −₹24.36 / +₹94.88; this is an alternate assumption, not the primary result because the cost sheet gives the formula above.','Bodyx')]
hour=pd.read_csv(D/'unit_economics_hour_city.csv')
houragg=hour.groupby('hour_band').agg(orders=('orders','sum'),contribution=('contribution','sum')).reset_index()
houragg['cm_per_order']=houragg.contribution/houragg.orders
hdata=[[P('Hour band','Smallx'),P('Orders','Smallx'),P('CM / order','Smallx')]]
for _,r in houragg.iterrows(): hdata.append([P(str(r.hour_band),'Smallx'),P(f"{int(r.orders):,}",'Smallx'),P(f"₹{r.cm_per_order:,.2f}",'Smallx')])
story.append(table(hdata,[55*mm,55*mm,55*mm],font=7))
citynight=hour[hour.hour_band=='00-03 Night'].sort_values('cm_per_order')
cdata=[[P('City','Smallx'),P('Night orders','Smallx'),P('Night store cost','Smallx'),P('Night CM / order','Smallx')]]
for _,r in citynight.iterrows(): cdata.append([P(r.city_clean,'Smallx'),P(f"{int(r.orders):,}",'Smallx'),P(f"₹{r.night_store_cost:,.0f}",'Smallx'),P(f"₹{r.cm_per_order:,.2f}",'Smallx')])
story.append(table(cdata,[42*mm,42*mm,48*mm,48*mm],font=7))
story.append(P('There are 16 night-enabled stores and 56 calendar nights from launch through the last dataset date: 896 store-nights, costing ₹2,060,800 in total. All 896 store-nights have at least one delivered night order in this dataset; zero-order store-nights = 0. The analysis explicitly builds the full store-night calendar rather than deriving fixed costs only from observed order rows.','Smallx'))
story += [PageBreak(),P('4. Free-delivery experiment','H1x'),P('The customer is the randomization unit. All 42,000 assigned customers remain in the denominator for intent-to-treat conversion, frequency and margin outcomes, including users with zero delivered orders. AOV and per-order margin tests are customer-level averages conditional on being an active customer, avoiding false precision from treating repeated orders as independent.','Bodyx')]
expdata=[[P('Metric','Smallx'),P('Free delivery','Smallx'),P('Control','Smallx'),P('Difference (free − control)','Smallx'),P('95% CI','Smallx'),P('p-value','Smallx')]]
expdf=pd.read_csv(D/'experiment_readout.csv')
for _,r in expdf.iterrows():
    if r.metric in ['Overall conversion (any delivered order)','Night conversion (any night order)','Orders per assigned user','Night orders per assigned user','AOV per active customer (all orders)','Night AOV per active night customer','Total contribution per assigned user','Night contribution per assigned user']:
        expdata.append([P(r.metric,'Tinyx'),P(f"{r.free_delivery:.4f}",'Tinyx'),P(f"{r.control:.4f}",'Tinyx'),P(f"{r.difference_free_minus_control:+.4f}",'Tinyx'),P(f"[{r.ci95_low:+.4f}, {r.ci95_high:+.4f}]",'Tinyx'),P(f"{r.welch_p:.3g}",'Tinyx')])
story.append(table(expdata,[45*mm,24*mm,24*mm,31*mm,35*mm,20*mm],font=6.2))
story += [P('<b>Readout:</b> The free-delivery group placed 15,754 night orders (0.7467 per assigned user) versus 13,589 (0.6501) in control: +14.85% relative lift, bootstrap 95% CI +10.14% to +19.62%. However, overall conversion was 89.50% vs 89.46% (p=0.891), and night conversion was 21.53% vs 21.18% (p=0.377). Neither conversion effect is statistically significant. AOV is also not significantly different.','Bodyx'),P('The free-delivery group paid ₹0 delivery fee on night orders; control paid ₹25. Frequency increased, but contribution per assigned user decreased by ₹14.45 overall (95% CI −₹20.58 to −₹8.31; p=3.90×10⁻⁶) and night contribution per assigned user decreased by ₹19.43 (95% CI −₹20.81 to −₹18.05).','Bodyx')]
story += [P('Randomisation and novelty checks','H2x'),P('Group sizes are 21,098 free-delivery and 20,902 control. City mix is balanced (chi-square p=0.492). Signup-date mean differs by about 2.95 days (standardized mean difference 0.026): statistically detectable at this sample size, but negligible in magnitude. Weekly night-order lift falls from 36.6% in week 1 to approximately 0% in week 8, consistent with a novelty effect; the eight-week pattern is suggestive, not definitive.','Bodyx')]
story += [P('5. CFO memo — recommended decision','H1x'),P('<b>Decision:</b> Do not scale night delivery broadly and discontinue blanket free delivery. Keep a controlled, city-specific night service while management tests pricing, minimum basket thresholds, rider deployment and store footprint.','Bodyx')]
story += [P('<b>Evidence 1 — contribution:</b> Night CM is −₹21.52/order versus +₹97.17/day. All four cities lose money at night; Hyderabad and Gurugram are the largest losses.','Bodyx'),P('<b>Evidence 2 — demand quality:</b> Night accounts for 16.89% of orders and 85.72% of night customers repeat, so the service has a meaningful user base. But night AOV is ₹475.08 versus ₹575.30 by day and refund rate is 2.72% versus 1.81%.','Bodyx'),P('<b>Evidence 3 — promotion economics:</b> Free delivery lifts night order frequency by 14.85%, but does not materially improve conversion or AOV. It reduces contribution per assigned user by ₹14.45 overall.','Bodyx')]
story += [P('<b>Execution:</b> Prioritize Hyderabad and Gurugram for immediate cost/pricing intervention. Bengaluru is closest to night break-even (−₹1.77/order), followed by Mumbai (−₹9.41). Run a time-boxed revised offer only where incremental contribution can be measured against a control.','Bodyx'),P('<b>Risks:</b> Only eight weeks of post-launch data; no long-term customer lifetime value; the A/B test may show novelty decay; city-specific costs and order mix may shift; contribution margin excludes any costs not supplied in the cost sheet (e.g. payment processing, support, overhead).','Bodyx')]
story += [PageBreak(),P('6. Bonus analyses and AI judgment','H1x')]
bonus=pd.read_csv(D/'bonus_daytime_behavior.csv')
story.append(P(f"Night users averaged {bonus.iloc[0].day_orders_per_customer:.2f} day orders per customer, versus {bonus.iloc[1].day_orders_per_customer:.2f} among customers with no night orders. This does not support a daytime halo; it is descriptive and not causal because users are segmented by observed night behaviour.",'Bodyx'))
forecast=pd.read_csv(D/'bonus_4_week_forecast.csv')
fdata=[[P('Forecast week','Smallx'),P('Night orders','Smallx')]]
for _,r in forecast.iterrows(): fdata.append([P(str(int(r.forecast_week_index)),'Smallx'),P(f"{int(r.forecast_night_orders):,}",'Smallx')])
story.append(table(fdata,[60*mm,60*mm],font=7))
story.append(P('A simple OLS trend across eight observed weeks projects approximately 13,433 night orders over the next four weeks (about 3,436, 3,384, 3,332 and 3,281). This is a baseline extrapolation only; it does not model holidays, seasonality or promotion changes.','Smallx'))
story += [P('AI judgment','H2x'),P('<b>Where AI helped:</b> scaffolding the Python cleaning pipeline, mapping the 12 questions to SQL, structuring the experiment readout and drafting the dashboard/report.','Bodyx'),P('<b>How outputs were checked:</b> reconciled raw, deduplicated, test-excluded and status counts; checked every refund suffix against its delivered base order; validated UTC-to-IST conversions; reconciled night store costs across 896 store-nights; independently recomputed customer-level experiment statistics and confidence intervals.','Bodyx'),P('<b>One AI error caught:</b> the first timestamp-parsing attempt treated the mixed app and legacy timestamp strings as one uniform format. It failed on the app’s timezone-naive values. The pipeline was corrected to interpret `legacy_pos` as UTC and `app` as IST, then validate duplicate pairs and the launch-window boundary. The margin formula itself follows the cost sheet verbatim.','Bodyx')]
story += [P('7. Limitations and reproducibility','H1x'),P('The cleaned order extract, quality audit, unit-economics table, experiment outputs, SQL and notebook are included in the project package. The dashboard is packaged as a local Streamlit app; a live public URL requires deployment under the user’s hosting account. The original dataset ZIP is included under data/raw for reproducibility.','Bodyx')]
pdf.build(story)

# One-page CFO memo
memo=SimpleDocTemplate(str(R/'CFO_Memo_One_Page.pdf'),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=17*mm)
m=[]
m += [P('CFO DECISION MEMO','TitleCenter'),P('Zippto Night Owl | 8-week post-launch readout | 28 Sep–22 Nov 2026','SubCenter')]
m += [P('Decision','H1x'),P('<b>Do not scale midnight delivery and stop blanket free delivery in its current form.</b> Retain only a controlled, city-specific service while testing a more sustainable price and operating model. Night demand is repeatable, but every city is contribution-negative overnight.','Bodyx')]
m += [P('Three pieces of evidence','H1x'),P('<b>1. Unit economics:</b> Night contribution is <b>−₹21.52/order</b>, versus <b>+₹97.17/order</b> by day. Hyderabad (−₹52.14) and Gurugram (−₹50.65) are the worst night markets; Bengaluru is closest to break-even (−₹1.77).','Bodyx'),P('<b>2. Demand quality:</b> Night is 16.89% of delivered orders; 85.72% of night customers repeat. Yet night AOV is ₹475.08 vs ₹575.30 day, and refund rate is 2.72% vs 1.81%.','Bodyx'),P('<b>3. Free-delivery experiment:</b> Night orders per assigned user rise 14.85% (0.7467 vs 0.6501), but conversion and AOV do not improve significantly. Contribution per assigned user falls ₹14.45 overall and ₹19.43 for night contribution.','Bodyx')]
m += [P('Actions for the next 30 days','H1x'),P('• End blanket free delivery; test a minimum basket or targeted fee waiver only where incremental contribution is positive.<br/>• Rework Hyderabad and Gurugram first: store footprint, rider shift coverage, basket size and pricing.<br/>• Run a controlled pricing/operating pilot in Bengaluru and Mumbai; require positive incremental contribution before expansion.<br/>• Monitor weekly night frequency, repeat, refund rate, on-time performance and CM/order.','Bodyx')]
m += [P('Risks and caveats','H1x'),P('The readout covers eight weeks only. The promotion effect decays from +36.6% in week 1 to approximately zero in week 8. The experiment does not prove long-term retention or customer lifetime value. Contribution excludes cost categories not present in the supplied cost sheet.','Bodyx')]
m += [P('Bottom line','H1x'),P('The habit signal is encouraging, but the economics do not justify a broad subsidy. Preserve learning and targeted demand; do not subsidize structurally loss-making orders.','Bodyx')]
memo.build(m)
print('Wrote reports:',R/'Zippto_Night_Owl_Analysis_Report.pdf',R/'CFO_Memo_One_Page.pdf')
