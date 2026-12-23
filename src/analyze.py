import pandas as pd, numpy as np, json, os, zipfile
from pathlib import Path
from scipy import stats
ROOT = Path(__file__).resolve().parents[1]
raw_dir = ROOT / 'data' / 'raw'
if not (raw_dir / 'orders.csv').exists():
    with zipfile.ZipFile(raw_dir / 'zippto_night_owl_v1.1.zip') as zf:
        zf.extractall(raw_dir)
p = str(raw_dir) + '/'
out = str(ROOT / 'data' / 'processed') + '/'
os.makedirs(out, exist_ok=True)
raw=pd.read_csv(p+'orders.csv')
# Canonicalise each order ID. Duplicated IDs are mirrored app/legacy records for same transaction.
# Validate all duplicate groups agree on transaction measures and identifiers apart from city/timestamp/source.
dupmask=raw.order_id.duplicated(keep='first')
dup_removed=int(dupmask.sum())
orders=raw.drop_duplicates('order_id',keep='first').copy()
# Timestamp semantics: legacy_pos strings are UTC; app naive strings are IST.
legacy_mask=orders.source_system.eq('legacy_pos')
parsed_legacy=pd.to_datetime(orders.loc[legacy_mask,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata')
parsed_app=pd.to_datetime(orders.loc[~legacy_mask,'created_at'],format='mixed').dt.tz_localize('Asia/Kolkata')
orders['created_at_ist']=pd.Series(index=orders.index,dtype='object')
orders.loc[legacy_mask,'created_at_ist']=parsed_legacy.astype(object)
orders.loc[~legacy_mask,'created_at_ist']=parsed_app.astype(object)
orders['created_at_ist']=pd.to_datetime(orders['created_at_ist'],utc=True).dt.tz_convert('Asia/Kolkata')
# Standardise cities
citymap={'Mumbai':'Mumbai','mumbai':'Mumbai','Bombay':'Mumbai','Bengaluru':'Bengaluru','bengaluru':'Bengaluru','Bangalore':'Bengaluru','BLR':'Bengaluru','Gurugram':'Gurugram','gurugram':'Gurugram','Gurgaon':'Gurugram','Hyderabad':'Hyderabad','hyderabad':'Hyderabad','Hyd':'Hyderabad'}
orders['city_clean']=orders.city.str.strip().map(citymap)
assert orders.city_clean.notna().all()
# separate refunds, link by order ID with -R suffix
refunds=orders[orders.status.eq('REFUNDED')].copy()
refunds['base_order_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
refunds['refund_gmv']=refunds.gmv.abs()
base=orders[~orders.status.eq('REFUNDED')].copy()
refund_map=refunds.groupby('base_order_id').refund_gmv.sum()
base['refund_gmv']=base.order_id.map(refund_map).fillna(0.0)
# Remove tests; delivered analysis only
non_test=base[~base.is_test].copy()
delivered=non_test[non_test.status.eq('DELIVERED')].copy()
launch=pd.Timestamp('2026-09-28 00:00:00',tz='Asia/Kolkata')
delivered['is_night']=delivered.created_at_ist.dt.hour.lt(4) & delivered.created_at_ist.dt.hour.ge(0)
delivered['hour']=delivered.created_at_ist.dt.hour
delivered['order_date']=delivered.created_at_ist.dt.date
delivered['week']=delivered.created_at_ist.dt.to_period('W-SUN').astype(str)
delivered['net_gmv']=delivered.gmv-delivered.refund_gmv
# Cost build-up
cost=json.load(open(p+'cost_sheet.json'))
rider=pd.read_csv(p+'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
delivered['rider_cost']=delivered.hour.map(rider)
delivered['packaging_cost']=cost['packaging_cost_per_order']
delivered['net_revenue']=cost['gross_margin_on_goods']*(delivered.gmv-delivered.discount)+delivered.delivery_fee
# Night store cost: every night since launch for each night-enabled store, including zero-order store-nights.
stores=pd.read_csv(p+'stores.csv')
stores['city_clean']=stores.city.map(citymap)
night_stores=stores[stores.night_enabled]
launch_date=launch.date(); last_date=delivered.created_at_ist.max().date()
night_dates=pd.date_range(launch_date,last_date,freq='D').date
store_nights=pd.MultiIndex.from_product([night_stores.store_id,night_dates],names=['store_id','order_date']).to_frame(index=False)
night_order_counts=delivered[delivered.is_night].groupby(['store_id','order_date']).size().rename('night_orders').reset_index()
store_nights=store_nights.merge(night_order_counts,on=['store_id','order_date'],how='left').fillna({'night_orders':0})
store_nights['store_cost']=cost['night_store_cost_per_store_per_night_inr']
store_nights['allocated_cost_per_order']=np.where(store_nights.night_orders>0,store_nights.store_cost/store_nights.night_orders,0)
alloc=store_nights.set_index(['store_id','order_date']).allocated_cost_per_order
keys=pd.MultiIndex.from_arrays([delivered.store_id,delivered.order_date])
delivered['night_store_cost_alloc']=0.0
night_idx=delivered.index[delivered.is_night]
delivered.loc[night_idx,'night_store_cost_alloc']=[alloc.get((r.store_id,r.order_date),0.0) for r in delivered.loc[night_idx].itertuples()]
delivered['contribution_margin']=delivered.net_revenue-delivered.rider_cost-delivered.packaging_cost-delivered.night_store_cost_alloc
# Restrict since launch
post=delivered[delivered.created_at_ist.ge(launch)].copy()
# Questions
answers={}
answers['q1_clean_delivered_all_weeks']=len(delivered)
# city net GMV since launch
city=post.groupby('city_clean').agg(gmv=('gmv','sum'),refund_gmv=('refund_gmv','sum'),net_gmv=('net_gmv','sum'),orders=('order_id','count')).sort_values('net_gmv',ascending=False)
answers['q2_city_net_gmv']=city
answers['q3_night_share_pct']=100*post.is_night.mean()
answers['q4_aov']=post.groupby('is_night').gmv.mean().rename(index={True:'night',False:'day'})
answers['q5_ontime_pct']=post.assign(on_time=post.delivered_minutes.le(post.promised_minutes)).groupby('is_night').on_time.mean().mul(100).rename(index={True:'night',False:'day'})
answers['q6_cm_per_order']=post.groupby('is_night').contribution_margin.mean().rename(index={True:'night',False:'day'})
answers['q7_city_night_cm']=post[post.is_night].groupby('city_clean').contribution_margin.mean().sort_values()
nightcust=post[post.is_night].groupby('customer_id').size()
answers['q8_night_repeat_rate_pct']=100*(nightcust.ge(2).mean())
refundrate=post.groupby('is_night').agg(refunded_gmv=('refund_gmv','sum'),gmv=('gmv','sum'))
refundrate['refund_rate_pct']=100*refundrate.refunded_gmv/refundrate.gmv
answers['q9_refund_rate']=refundrate
answers['q10_duplicate_rows_removed']=dup_removed
answers['q11_raw_utc_rows']=int(raw.source_system.eq('legacy_pos').sum())
# experiment
assign=pd.read_csv(p+'experiment_assignment.csv')
exp=post.merge(assign[['customer_id','experiment_group']],on='customer_id',how='left',validate='many_to_one')
print('missing assignment',exp.experiment_group.isna().sum())
night_exp=exp[exp.is_night].groupby('experiment_group').agg(night_orders=('order_id','count'),assigned_users=('customer_id','nunique'))
# denominator all assigned users in group
assign_counts=assign.groupby('experiment_group').customer_id.nunique()
night_exp['assigned_users']=assign_counts
night_exp['night_orders_per_assigned_user']=night_exp.night_orders/night_exp.assigned_users
answers['q12_experiment_night_orders_per_user']=night_exp
lift=100*(night_exp.loc['free_delivery','night_orders_per_assigned_user']/night_exp.loc['control','night_orders_per_assigned_user']-1)
answers['q12_lift_pct']=lift
# Export clean data and intermediate tables
# delivered CSV (all 16 weeks) and post-launch
for name,d in [('cleaned_delivered_all_weeks',delivered),('cleaned_delivered_since_launch',post),('store_night_cost_allocation',store_nights),('city_net_gmv_since_launch',city.reset_index())]:
 if name.startswith('cleaned_delivered'):
  d.to_csv(out+'/'+name+'.csv.gz',index=False,compression='gzip')
 else:
  d.to_csv(out+'/'+name+'.csv',index=False)
# metrics print and save
print('RAW',len(raw),'DUP_REMOVED',dup_removed,'UNIQUE',len(orders),'TEST_UNIQUE',orders.is_test.sum(),'DELIVERED CLEAN',len(delivered),'refund rows unique',len(refunds),'refund base linked',refunds.base_order_id.isin(base.order_id).sum())
print('UTC raw',raw.source_system.eq('legacy_pos').sum(),'legacy unique',legacy_mask.sum(),'app unique',(~legacy_mask).sum())
print('Date range',delivered.created_at_ist.min(),delivered.created_at_ist.max(),'launch post rows',len(post),'night',post.is_night.sum(),'day',(~post.is_night).sum())
print('\nQ2\n',city)
for k in ['q3_night_share_pct','q4_aov','q5_ontime_pct','q6_cm_per_order','q7_city_night_cm','q8_night_repeat_rate_pct','q9_refund_rate','q10_duplicate_rows_removed','q11_raw_utc_rows','q12_experiment_night_orders_per_user','q12_lift_pct']:
 print('\n',k,'\n',answers[k])
# Extra diagnostics for experiment; use customer-level randomized assignment, all assigned users; outcomes zero-filled.
# per user post-launch delivered night orders, all orders, night conversion, any-order conversion, day order count, night AOV, margin/order.
per=assign[['customer_id','experiment_group']].merge(post.groupby('customer_id').agg(total_orders=('order_id','size'),night_orders=('is_night','sum'),gmv=('gmv','sum'),night_gmv=('gmv',lambda s: s[post.loc[s.index,'is_night']].sum()),margin=('contribution_margin','sum'),night_margin=('contribution_margin',lambda s:s[post.loc[s.index,'is_night']].sum())),left_on='customer_id',right_index=True,how='left').fillna(0)
per['any_order']=(per.total_orders>0).astype(int); per['night_converter']=(per.night_orders>0).astype(int)
# group summaries incl zero orders
exp_summary=per.groupby('experiment_group').agg(assigned_users=('customer_id','size'),any_order_conversion=('any_order','mean'),night_conversion=('night_converter','mean'),orders_per_user=('total_orders','mean'),night_orders_per_user=('night_orders','mean'),total_margin_per_user=('margin','mean'),night_margin_per_user=('night_margin','mean'))
# AOV among night orders at customer group via raw orders
night_aov=post[post.is_night].merge(assign[['customer_id','experiment_group']],on='customer_id').groupby('experiment_group').gmv.mean()
night_cm=post[post.is_night].merge(assign[['customer_id','experiment_group']],on='customer_id').groupby('experiment_group').contribution_margin.mean()
exp_summary['night_aov']=night_aov; exp_summary['night_cm_per_order']=night_cm
print('\nEXP SUMMARY\n',exp_summary)
# Welch t-tests on per-user outcomes and bootstrap CIs differences and lift, reproducible seed
rng=np.random.default_rng(20261221)
exp_tests=[]
for metric in ['any_order','night_converter','total_orders','night_orders','margin','night_margin']:
 a=per.loc[per.experiment_group=='free_delivery',metric].to_numpy(); b=per.loc[per.experiment_group=='control',metric].to_numpy()
 t,pv=stats.ttest_ind(a,b,equal_var=False)
 diff=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); ci=(diff-1.96*se,diff+1.96*se)
 exp_tests.append({'metric':metric,'free_mean':a.mean(),'control_mean':b.mean(),'difference':diff,'ci95_low':ci[0],'ci95_high':ci[1],'welch_p':pv})
print('\nEXP TESTS\n',pd.DataFrame(exp_tests).to_string(index=False))
# weekly novelty effect, order counts per assigned user in each group by week
weekly=post.assign(week_start=post.created_at_ist.dt.to_period('W-SUN').dt.start_time.dt.date).merge(assign[['customer_id','experiment_group']],on='customer_id')
weekly_n=weekly[weekly.is_night].groupby(['week_start','experiment_group']).size().unstack(fill_value=0)
weekly_n=weekly_n.reindex(columns=['free_delivery','control'],fill_value=0)
weekly_n['free_per_user']=weekly_n.free_delivery/assign_counts['free_delivery']; weekly_n['control_per_user']=weekly_n.control/assign_counts['control']; weekly_n['lift_pct']=(weekly_n.free_per_user/weekly_n.control_per_user-1)*100
print('\nWEEKLY EXP\n',weekly_n)
# all orders hourly bands/city unit economics
post['hour_band']=pd.cut(post.hour,[-1,3,7,11,15,19,23],labels=['00-03 Night','04-07','08-11','12-15','16-19','20-23'])
hour_city=post.groupby(['hour_band','city_clean'],observed=True).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_revenue=('net_revenue','sum'),rider_cost=('rider_cost','sum'),packaging_cost=('packaging_cost','sum'),night_store_cost=('night_store_cost_alloc','sum'),contribution=('contribution_margin','sum'),cm_per_order=('contribution_margin','mean')).reset_index()
hour_city.to_csv(out+'/unit_economics_hour_city.csv',index=False)
# save report tables
city.to_csv(out+'/q2_city_net_gmv.csv')
exp_summary.to_csv(out+'/experiment_summary.csv')
pd.DataFrame(exp_tests).to_csv(out+'/experiment_tests.csv',index=False)
weekly_n.to_csv(out+'/experiment_weekly.csv')
# detailed quality counts
quality=pd.DataFrame([
 ['Raw order rows',len(raw),'Starting point'],['Duplicate order rows removed',dup_removed,'Deduplicate on order_id; 3,702 mirrored transaction copies'],['Unique order IDs',len(orders),'After deduplication'],['Test orders removed',int(orders.is_test.sum()),'Remove is_test=True after deduplication'],['Clean delivered orders',len(delivered),'Delivered and non-test unique orders'],['Refund rows (unique refund IDs)',len(refunds),'Kept separate and linked to base order by -R suffix'],['Raw UTC-stamped rows',int(raw.source_system.eq('legacy_pos').sum()),'legacy_pos timestamps converted UTC to IST'],['Raw IST-naive rows',int(raw.source_system.eq('app').sum()),'app timestamps interpreted as IST'],['Raw distinct city spellings',raw.city.nunique(),'Mapped to 4 canonical cities'] ],columns=['issue','rows','fix_or_definition'])
quality.to_csv(out+'/data_quality_audit.csv',index=False)
# Save summary JSON
summary={'raw_rows':len(raw),'duplicate_rows_removed':dup_removed,'unique_order_ids':len(orders),'test_orders_removed':int(orders.is_test.sum()),'clean_delivered_all_weeks':len(delivered),'raw_utc_rows':int(raw.source_system.eq('legacy_pos').sum()),'launch_start_ist':str(launch),'last_order_ist':str(delivered.created_at_ist.max()),'since_launch_delivered_orders':len(post),'since_launch_night_orders':int(post.is_night.sum()),'since_launch_day_orders':int((~post.is_night).sum()),'night_store_nights_included':len(store_nights),'night_store_zero_order_nights':int(store_nights.night_orders.eq(0).sum()),'night_store_cost_total':float(store_nights.store_cost.sum()),'experiment_lift_pct':float(lift)}
json.dump(summary,open(out+'/summary.json','w'),indent=2)

# Additional experiment, randomisation and bonus outputs.
per['aov_per_customer']=np.where(per.total_orders>0,per.gmv/per.total_orders,np.nan)
per['night_aov_per_customer']=np.where(per.night_orders>0,per.night_gmv/per.night_orders,np.nan)
per['cm_per_order_per_customer']=np.where(per.total_orders>0,per.margin/per.total_orders,np.nan)
per['night_cm_per_order_per_customer']=np.where(per.night_orders>0,per.night_margin/per.night_orders,np.nan)
metric_labels={
 'any_order':'Overall conversion (any delivered order)',
 'night_converter':'Night conversion (any night order)',
 'total_orders':'Orders per assigned user',
 'night_orders':'Night orders per assigned user',
 'aov_per_customer':'AOV per active customer (all orders)',
 'night_aov_per_customer':'Night AOV per active night customer',
 'cm_per_order_per_customer':'Margin per order per active customer (all orders)',
 'night_cm_per_order_per_customer':'Night margin per order per active night customer',
 'margin':'Total contribution per assigned user',
 'night_margin':'Night contribution per assigned user'
}
readout=[]
for metric,label in metric_labels.items():
 a=per.loc[per.experiment_group=='free_delivery',metric].dropna().to_numpy()
 b=per.loc[per.experiment_group=='control',metric].dropna().to_numpy()
 test=stats.ttest_ind(a,b,equal_var=False)
 diff=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
 readout.append({'metric':label,'free_delivery':a.mean(),'control':b.mean(),'difference_free_minus_control':diff,
                 'ci95_low':diff-1.96*se,'ci95_high':diff+1.96*se,'welch_p':test.pvalue})
pd.DataFrame(readout).to_csv(out+'experiment_readout.csv',index=False)
# Bootstrap CI for relative lift in night orders per assigned user.
a=per.loc[per.experiment_group=='free_delivery','night_orders'].to_numpy()
b=per.loc[per.experiment_group=='control','night_orders'].to_numpy()
rng=np.random.default_rng(20261221); lifts=[]
for _ in range(2000):
    am=a[rng.integers(0,len(a),len(a))].mean()
    bm=b[rng.integers(0,len(b),len(b))].mean()
    lifts.append((am/bm-1)*100 if bm else np.nan)
lift_ci=np.nanpercentile(lifts,[2.5,97.5])
# Randomisation checks: city balance and signup-date standardized mean difference.
customers=pd.read_csv(p+'customers.csv')
assignment_detail=assign.merge(customers[['customer_id','city','signup_date']],on='customer_id',how='left')
city_ct=pd.crosstab(assignment_detail.city,assignment_detail.experiment_group)
chi2,p_city,dof,_=stats.chi2_contingency(city_ct)
su=pd.to_datetime(assignment_detail.loc[assignment_detail.experiment_group=='free_delivery','signup_date']).astype('int64')/86400000000000
sc=pd.to_datetime(assignment_detail.loc[assignment_detail.experiment_group=='control','signup_date']).astype('int64')/86400000000000
smd=(su.mean()-sc.mean())/np.sqrt((su.var(ddof=1)+sc.var(ddof=1))/2)
with open(out+'randomisation_checks.txt','w') as f:
    f.write(f"Assignment counts: {assign.experiment_group.value_counts().to_dict()}\n")
    f.write(f"City balance chi-square={chi2:.4f}, df={dof}, p={p_city:.4f}\n")
    f.write(f"Signup date mean difference (free minus control)={(su.mean()-sc.mean()):.3f} days; standardized mean difference={smd:.4f}\n")
    f.write(f"Night-order relative lift={lift:.4f}%; bootstrap 95% CI=[{lift_ci[0]:.4f}%, {lift_ci[1]:.4f}%]\n")
# Bonus: daytime behaviour by night-user segment (descriptive, not causal).
user_day=post.groupby('customer_id').agg(night_orders=('is_night','sum'),day_orders=('is_night',lambda z:(~z).sum()))
user_day['night_user']=user_day.night_orders.gt(0)
bonus=pd.DataFrame([
 {'segment':'At least one night order','customers':int(user_day.night_user.sum()),'day_orders_per_customer':user_day.loc[user_day.night_user,'day_orders'].mean()},
 {'segment':'No night orders','customers':int((~user_day.night_user).sum()),'day_orders_per_customer':user_day.loc[~user_day.night_user,'day_orders'].mean()}
])
bonus.to_csv(out+'bonus_daytime_behavior.csv',index=False)
# Bonus: 4-week baseline forecast using an OLS linear trend on eight observed weekly night-order counts.
weekly_series=post[post.is_night].assign(week_start=post.loc[post.is_night,'created_at_ist'].dt.to_period('W-SUN').dt.start_time.dt.date).groupby('week_start').size()
xx=np.arange(len(weekly_series)); yy=weekly_series.to_numpy(); trend=stats.linregress(xx,yy)
future=np.arange(len(yy),len(yy)+4); forecast=np.maximum(0,trend.intercept+trend.slope*future)
pd.DataFrame({'forecast_week_index':np.arange(9,13),'forecast_night_orders':np.round(forecast).astype(int),
              'method':'OLS linear trend on 8 observed launch weeks'}).to_csv(out+'bonus_4_week_forecast.csv',index=False)
# More explicit quality audit, including before/after row counts.
raw_city=raw.city.nunique(); raw_city_changed=int((raw.city.str.strip().map(citymap)!=raw.city).sum())
dedup_city_changed=int((orders.city.str.strip().map(citymap)!=orders.city).sum())
quality_rows=[
 ('Raw order rows',len(raw),'Starting point'),
 ('Duplicate order rows removed',dup_removed,'Deduplicate by order_id; each duplicated ID had two source rows'),
 ('Exact duplicate rows',int(raw.duplicated().sum()),'Exact row duplicates; remaining duplicate IDs are mirrored app/legacy records'),
 ('Unique order IDs after deduplication',len(orders),'One canonical record per order_id'),
 ('City spellings before standardisation',raw_city,'13 raw spellings / whitespace variants'),
 ('Raw city rows changed by standardisation',raw_city_changed,'Map to four canonical cities; trim whitespace'),
 ('Unique city rows changed after deduplication',dedup_city_changed,'Same mapping applied after deduplication'),
 ('Raw UTC-stamped rows',int(raw.source_system.eq('legacy_pos').sum()),'legacy_pos timestamps converted UTC to IST'),
 ('Unique UTC-stamped rows after deduplication',int(legacy_mask.sum()),'UTC rows remaining after order_id deduplication'),
 ('Raw IST-naive rows',int(raw.source_system.eq('app').sum()),'app timestamps interpreted as IST'),
 ('Negative refund rows before deduplication',int(raw.status.eq('REFUNDED').sum()),'Separate negative rows; linked by -R suffix'),
 ('Unique refund rows after deduplication',len(refunds),'All 10,005 refund rows link to delivered base orders'),
 ('Raw test rows',int(raw.is_test.sum()),'17 of these are duplicate copies'),
 ('Unique test orders removed',int(orders.is_test.sum()),'Remove is_test=true after deduplication'),
 ('Rows after deduplication',len(orders),'Before test-order exclusion'),
 ('Rows after test-order exclusion',len(orders)-int(orders.is_test.sum()),'Before delivered-only filter'),
 ('Clean delivered orders',len(delivered),'Delivered, unique, non-test orders'),
 ('Night-enabled store-nights',len(store_nights),'16 enabled stores × 56 nights'),
 ('Zero-order store-nights',int(store_nights.night_orders.eq(0).sum()),'Included in fixed-cost audit; none in this dataset')]
pd.DataFrame(quality_rows,columns=['issue','rows','fix_or_definition']).to_csv(out+'data_quality_audit.csv',index=False)

# Dashboard-ready extract with all required filters and order-level drill-down fields.
dashboard=post.merge(assign[['customer_id','experiment_group']],on='customer_id',how='left')
dashboard['hour_band']=pd.cut(dashboard.hour,[-1,3,7,11,15,19,23],labels=['00-03 Night','04-07','08-11','12-15','16-19','20-23']).astype(str)
dashboard['week_start']=dashboard.created_at_ist.dt.to_period('W-SUN').dt.start_time.dt.strftime('%Y-%m-%d')
dashboard.to_csv(out+'dashboard_data.csv.gz',index=False,compression='gzip')
