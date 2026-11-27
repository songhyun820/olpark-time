# 한국체육산업개발 공공데이터 CSV → data.js (올팍타임 화면용 요약 데이터)
import os,csv,io,json,collections,datetime as dt,statistics as st,re
import sys
here=os.path.dirname(os.path.abspath(__file__))
# 사용: python build_data.py [CSV 폴더] [출력 data.js]  (기본: ../data → 같은 폴더 data.js)
d=sys.argv[1] if len(sys.argv)>1 else os.path.join(here,"..","data")
OUTJS=sys.argv[2] if len(sys.argv)>2 else os.path.join(here,"data.js")
def rd(fn): return list(csv.reader(io.StringIO(open(os.path.join(d,fn),"rb").read().decode("cp949","replace"))))
F="%Y-%m-%d %H:%M"
# 1) 입출차: 요일x시간 입차·출차·동시주차·체류
rows=rd("올림픽공원 입출차 정보.csv")[1:]
ent=collections.defaultdict(int); ext=collections.defaultdict(int)
stay=collections.defaultdict(list); daily=collections.Counter(); stays=[]; occh=collections.defaultdict(float)
for _,a,b in rows:
    try: A=dt.datetime.strptime(a,F); B=dt.datetime.strptime(b,F)
    except: continue
    if B<A: continue
    daily[A.strftime("%Y-%m-%d")]+=1
    ent[(A.date(),A.hour)]+=1; ext[(B.date(),B.hour)]+=1
    m=(B-A).total_seconds()/60; stays.append(m)
    if m>=30: stay[(A.weekday(),A.hour)].append(m)   # 주차 시간 중앙값은 30분 이상 머문 방문 차량 기준 (짧은 승하차·통과 제외)
    # 시간대별 평균 동시 주차 대수: 차마다 머문 분을 시간 칸에 나눠 더한다 (그 시간 동안 공원 안에 있던 차의 평균 대수)
    tt=A.replace(minute=0)
    while tt<B:
        ee=tt+dt.timedelta(hours=1); ov=(min(B,ee)-max(A,tt)).total_seconds()/3600
        if ov>0: occh[(tt.date(),tt.hour)]+=ov
        tt=ee
days=sorted({k[0] for k in ent})
occ=occh   # 요일x시간 '그 시간 동안 공원 안에 있던 차의 평균 대수'
def wk(table,fn=st.mean):
    out=[[0]*24 for _ in range(7)]
    for w in range(7):
        ds=[x for x in days if x.weekday()==w]
        for h in range(24): out[w][h]=round(fn([table.get((x,h),0) for x in ds]),1)
    return out
park=dict(period=[str(days[0]),str(days[-1])],n=len(stays),
  entries=wk(ent),exits=wk(ext),occupancy=wk(occ),
  stayMedian=[[round(st.median(stay[(w,h)])) if len(stay[(w,h)])>=20 else None for h in range(24)] for w in range(7)],
  stayDist=[sum(1 for m in stays if lo<=m<hi) for lo,hi in ((0,30),(30,60),(60,120),(120,180),(180,300),(300,600),(600,1e9))],
  stayMedianAll=round(st.median(stays)),stayMedianVisit=round(st.median([m for m in stays if m>=30])),
  daily=[[k,v,dt.date.fromisoformat(k).weekday()] for k,v in sorted(daily.items())])
# 2) 주차구역 혼잡 기록
c=rd("주차장 혼잡도 정보.csv")[1:]
zones=collections.defaultdict(lambda:{"원활":0,"혼잡":0,"만차":0,"hours":collections.Counter()})
cd=[]
for _,zid,z,lv,date,tm in c:
    zones[z][lv]+=1
    if lv=="만차": zones[z]["hours"][int(tm[:2])]+=1
    cd.append(date)
zl=[]
for z,v in zones.items():
    n=v["원활"]+v["혼잡"]+v["만차"]
    zl.append(dict(zone=z,n=n,ok=v["원활"],busy=v["혼잡"],full=v["만차"],fullHours=sorted(v["hours"].items())))
zl.sort(key=lambda x:(len(x["zone"]),x["zone"]))
wd=collections.Counter(dt.date.fromisoformat(x).weekday() for x in cd)
cong=dict(period=[min(cd),max(cd)],n=len(c),zones=zl,byWeekday=[wd.get(i,0) for i in range(7)])
# 3) 월별 주차
m=rd("월별주차현황.csv")[1:]
monthly=[dict(y=int(a),m=int(re.sub(r"\D","",b)),place=p,n=int(n)) for a,b,p,n in m]
# 4) 강좌 (센터별 최신 월, 100건 이상)
def courses(fn,center,ix):
    g=rd(fn); r=g[1:]
    cnt=collections.Counter(x[ix["month"]][:7] for x in r if x[ix["month"]][:2]=="20")
    mon=max(k for k,v in cnt.items() if v>=100)
    out=[]
    for x in r:
        if x[ix["month"]][:7]!=mon: continue
        tm=x[ix["time"]].replace("~","-")
        try: fee=int(x[ix["fee"]]); cap=int(x[ix["cap"]])
        except: continue
        out.append([center,x[ix["sport"]].strip(),x[ix["name"]].strip(),tm,x[ix["days"]].replace("(","").replace(")",""),x[ix["target"]].strip(),fee,cap])
    return mon,out
spec=[("올림픽수영장 강좌정보.csv","올림픽수영장",dict(month=3,sport=4,name=5,time=6,cap=7,days=8,target=9,fee=10)),
 ("올림픽스포츠센터 강좌정보.csv","올림픽스포츠센터",dict(month=3,sport=4,name=5,time=6,cap=7,days=8,target=9,fee=10)),
 ("분당스포츠센터 강좌정보.csv","분당스포츠센터",dict(month=3,sport=4,name=5,time=6,cap=7,days=8,target=9,fee=10)),
 ("일산스포츠센터 강좌정보.csv","일산스포츠센터",dict(month=2,sport=3,name=4,time=5,cap=6,days=7,target=8,fee=9))]
cl=[]; cm={}
for fn,cn,ix in spec:
    mon,o=courses(fn,cn,ix); cm[cn]=mon; cl+=o
# 5) 테니스장
t=rd("테니스장 이용 정보.csv")[1:]
tennis=[dict(kind=k,ym=s[:7],n=int(n)) for _,k,s,e,n in t]
# 6) FAQ
f=rd("자주 묻는 질문정보.csv")[1:]
faq=[dict(cat=x[2].strip(),q=x[3].strip(),a=x[4].strip()) for x in f]
# 7) 타 기관: 서울교통공사 승하차인원(2025) — 공원 앞 지하철역 하차 인원, 요일x시간 평균
#    1~8호선 파일(올림픽공원 5호선·몽촌토성 8호선) + 9호선 2·3단계 파일(한성백제·올림픽공원 9호선)
SUBWAY_FILES=["서울교통공사 승하차인원 2025 올림픽공원·몽촌토성.csv","서울교통공사 9호선 승하차인원 2025 한성백제·올림픽공원.csv"]
subway=None; tot=collections.defaultdict(int); dates=set(); names=set(); nrows=0
for fn in SUBWAY_FILES:
    if not os.path.exists(os.path.join(d,fn)): continue
    g=rd(fn); hd=g[0]; nrows+=len(g)-1
    h6=next(k for k,c in enumerate(hd) if c.startswith("06") and "07" in c)   # '06-07시간대' 또는 '06시-07시'
    for x in g[1:]:
        if x[5] not in ("하차","순하차"): continue
        dd=dt.date.fromisoformat(x[1]); dates.add(dd)
        line=x[2] if x[2].endswith("호선") else x[2]+"호선"; names.add(f"{x[4].split('(')[0]}({line})")
        for k,v in enumerate(x[h6:h6+18]): tot[(dd,6+k)]+=int(v or 0)   # 06-07시 … 23-24시
if dates:
    ds=sorted(dates); al=[[None]*24 for _ in range(7)]
    for w in range(7):
        dw=[x for x in ds if x.weekday()==w]
        for hh in range(6,24): al[w][hh]=round(st.mean([tot.get((x,hh),0) for x in dw]))
    subway=dict(period=[str(ds[0]),str(ds[-1])],n=nrows,stations=sorted(names),alight=al)
D=dict(built=str(dt.date.today()),park=park,cong=cong,monthly=monthly,courses=cl,courseMonth=cm,tennis=tennis,faq=faq,subway=subway)
open(OUTJS,"w",encoding="utf-8").write("window.DATA="+json.dumps(D,ensure_ascii=False,separators=(",",":"))+";")
print("ok",len(stays),len(cl),cm,os.path.getsize(OUTJS))
print("occ max",max(max(r) for r in park["occupancy"]),"stay median",park["stayMedianAll"],park["stayDist"])
print([ (z["zone"],z["n"],z["full"]) for z in zl])
