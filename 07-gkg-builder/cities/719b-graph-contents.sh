#!/bin/bash
# 719b (build chat): after the missing parts are added: what each low-fidelity graph holds, side by side: entity classes, relations, measured values, columns filled. Read only, counts only.
set -u
~/geometis-venv/bin/python - <<'P'
import pandas as pd, psycopg
DB={"sf_high":("geometis","us-ca-san-francisco"),"sf_low":("geometis_common","us-ca-san-francisco"),"oak":("geometis_oakland","us-ca-oakland"),"sac":("geometis_sacramento","us-ca-sacramento"),"fre":("geometis_fresno","us-ca-fresno"),"riv":("geometis_riverside","us-ca-riverside"),"lb":("geometis_long_beach","us-ca-long-beach"),"sto":("geometis_stockton","us-ca-stockton"),"bak":("geometis_bakersfield","us-ca-bakersfield"),"sj":("geometis_san_jose","us-ca-san-jose"),"sd":("geometis_san_diego","us-ca-san-diego")}
Q={"entity class":"select uko_class, count(*) from gkg.entity where geofence_id='{g}' group by 1","relation":"select r.curie, count(e.rid) from gkg.relation_type r left join gkg.edge e using (rid) group by 1","measured value":"select kind||' / '||variable, count(*) from gkg.measured_value group by 1"}
R={k:{} for k in Q}; N={}
for n,(d,g) in DB.items():
    with psycopg.connect(f"dbname={d}",options="-c default_transaction_read_only=on") as c:
        for k,q in Q.items(): R[k][n]=dict(c.execute(q.format(g=g)).fetchall())
        t=[x[0] for x in c.execute("select table_name from information_schema.tables where table_schema='gkg' and table_type='BASE TABLE'").fetchall()]; N[n]={x:c.execute(f'select count(*) from gkg."{x}"').fetchone()[0] for x in t}
        N[n]|={"column road_segment."+x:c.execute(f"select count({x}) from gkg.road_segment").fetchone()[0] for x in [y[0] for y in c.execute("select column_name from information_schema.columns where table_schema='gkg' and table_name='road_segment'").fetchall()]}
R["table or column"]=N
for k,v in R.items():
    f=pd.DataFrame(v).fillna(0).astype(int).sort_index(); low=f.drop(columns="sf_high"); z=(low==0).any(axis=1)&(low>0).any(axis=1)
    print(f"== {k}: kinds present per graph",(f>0).sum().to_dict()); print("-- present in some low-fidelity graphs and absent in others"); print(low[z].to_string())
    if k!="table or column": print("-- in high-fidelity San Francisco only:",int(((f.sf_high>0)&(low==0).all(axis=1)).sum()))
P
