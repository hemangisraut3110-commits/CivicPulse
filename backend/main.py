from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pathlib import Path
import sqlite3, csv, io, json, math, uuid, datetime, os

ROOT=Path(__file__).resolve().parent.parent
DB=Path(os.getenv('DATABASE_PATH', str(ROOT/'civicpulse.db')))
DB.parent.mkdir(parents=True, exist_ok=True)
app=FastAPI(title='CivicPulse API', version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])

def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
 with conn() as c:
  c.execute('''CREATE TABLE IF NOT EXISTS sites(site_id TEXT PRIMARY KEY, ward TEXT, issue_type TEXT, asset_condition REAL, service_signal REAL, field_history REAL, independent_signal REAL, report_volume REAL, channel_reach REAL, report_quality REAL, severity REAL, travel_cost REAL, latitude REAL, longitude REAL, updated_at TEXT)''')
  c.execute('''CREATE TABLE IF NOT EXISTS complaints(id TEXT PRIMARY KEY, site_id TEXT, ward TEXT, issue_type TEXT, description TEXT, latitude REAL, longitude REAL, source TEXT, created_at TEXT, incident_id TEXT)''')
  c.execute('''CREATE TABLE IF NOT EXISTS inspections(id TEXT PRIMARY KEY, site_id TEXT, outcome TEXT, notes TEXT, officer TEXT, created_at TEXT)''')
  c.execute('''CREATE TABLE IF NOT EXISTS resolutions(id TEXT PRIMARY KEY, site_id TEXT, department TEXT, status TEXT, notes TEXT, updated_at TEXT)''')
  if c.execute('SELECT COUNT(*) FROM sites').fetchone()[0]==0: load_seed(c)

def load_seed(c):
 p=ROOT/'data'/'ward_data.csv'
 if not p.exists(): return
 with p.open(encoding='utf-8-sig') as f:
  lines=(line for line in f if line.strip())
  for r in csv.DictReader(lines):
   c.execute('INSERT OR REPLACE INTO sites VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',tuple(r[k] for k in ['site_id','ward','issue_type','asset_condition','service_signal','field_history','independent_signal','report_volume','channel_reach','report_quality','severity','travel_cost','latitude','longitude'])+(datetime.datetime.now(datetime.timezone.utc).isoformat(),))

def score(r):
 ev_fields=['asset_condition','service_signal','field_history','independent_signal']; vis_fields=['report_volume','channel_reach','report_quality']
 vals=[]
 for k in ev_fields+vis_fields:
  v=r[k]
  if v is None: raise ValueError(f'Missing {k}')
  v=float(v)
  if not 0<=v<=100: raise ValueError(f'{k} must be 0–100')
  vals.append(v)
 e=vals[0]*.25+vals[1]*.30+vals[2]*.25+vals[3]*.20
 v=vals[4]*.50+vals[5]*.25+vals[6]*.25
 sources=sum(x>=50 for x in vals[:4]); gap=max(0,e-v)
 if e>=65 and v<=40 and sources>=2: label='POTENTIAL HIDDEN NEED'
 elif e>=65: label='KNOWN / REPORTED NEED'
 elif e<40: label='LOW EVIDENCE'
 else: label='UNCERTAIN — GATHER EVIDENCE'
 return {'issue_evidence':round(e,1),'reporting_visibility':round(v,1),'need_voice_gap':round(gap,1),'supporting_sources':sources,'evidence_coverage':'%d of 4 signals ≥50'%sources,'classification':label}

def get_sites():
 with conn() as c: return [dict(x) for x in c.execute('SELECT * FROM sites').fetchall()]
def analyse():
 out=[]
 for r in get_sites():
  s=score(r); out.append({**r,**s,'recommendation': 'Human field inspection candidate: strong independent evidence with low reporting visibility.' if s['classification']=='POTENTIAL HIDDEN NEED' else 'Review reports and coordinate response.' if s['classification']=='KNOWN / REPORTED NEED' else 'Gather further evidence before prioritising.' if s['classification'].startswith('UNCERTAIN') else 'Continue routine monitoring.'})
 return sorted(out,key=lambda x:(x['classification']=='POTENTIAL HIDDEN NEED',x['issue_evidence'],x['need_voice_gap']),reverse=True)

@app.on_event('startup')
def startup(): init_db()
@app.get('/')
def home(): return FileResponse(ROOT/'frontend'/'index.html')
@app.get('/api/health')
def health(): return {'status':'ok','product':'CivicPulse','database':'SQLite','mode':'demonstration dataset'}
@app.get('/api/overview')
def overview():
 a=analyse(); return {'sites':len(a),'potential_hidden':sum(x['classification']=='POTENTIAL HIDDEN NEED' for x in a),'wards':len(set(x['ward'] for x in a)),'inspections':len(list_inspections()),'avg_gap':round(sum(x['need_voice_gap'] for x in a)/max(1,len(a)),1),'items':a}
@app.get('/api/sites')
def sites(): return analyse()
@app.get('/api/sites/{site_id}')
def site(site_id:str):
 x=next((x for x in analyse() if x['site_id']==site_id),None)
 if not x: raise HTTPException(404,'Site not found')
 with conn() as c: x['complaints']=[dict(z) for z in c.execute('SELECT * FROM complaints WHERE site_id=? ORDER BY created_at DESC',(site_id,))]; x['inspections']=[dict(z) for z in c.execute('SELECT * FROM inspections WHERE site_id=? ORDER BY created_at DESC',(site_id,))]
 return x
class Complaint(BaseModel):
 site_id:str=''; ward:str; issue_type:str; description:str; latitude:float; longitude:float; source:str='Citizen portal'
@app.post('/api/complaints')
def add_complaint(x:Complaint):
 cid='CP-'+uuid.uuid4().hex[:7].upper(); incident='INC-'+uuid.uuid4().hex[:6].upper(); now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 with conn() as c:
  # Conservative duplicate candidate: same category within 150m. Preserve both reports; link for review.
  rows=c.execute('SELECT * FROM complaints WHERE lower(issue_type)=lower(?)',(x.issue_type,)).fetchall(); match=None
  for r in rows:
   d=haversine(x.latitude,x.longitude,r['latitude'],r['longitude'])
   if d<=0.15: match=r['incident_id']; break
  c.execute('INSERT INTO complaints VALUES(?,?,?,?,?,?,?,?,?,?)',(cid,x.site_id,x.ward,x.issue_type,x.description,x.latitude,x.longitude,x.source,now,match or incident))
 return {'id':cid,'incident_id':match or incident,'duplicate_candidate':bool(match),'message':'Report stored. Similar nearby reports are linked as a review candidate; original submissions are retained.'}
def haversine(a,b,c,d):
 R=6371; p1,p2=math.radians(a),math.radians(c); dp=math.radians(c-a); dl=math.radians(d-b); h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2; return 2*R*math.asin(math.sqrt(h))
@app.get('/api/complaints')
def complaints():
 with conn() as c:return [dict(x) for x in c.execute('SELECT * FROM complaints ORDER BY created_at DESC')]
@app.post('/api/import')
async def import_csv(file:UploadFile=File(...)):
 if not file.filename.lower().endswith('.csv'): raise HTTPException(400,'For this prototype, upload a CSV file.')
 raw=(await file.read()).decode('utf-8-sig'); reader=csv.DictReader(io.StringIO(raw)); rows=list(reader)
 aliases={'site_id':['site_id','location_id','site','id'],'ward':['ward','area','zone'],'issue_type':['issue_type','infrastructure_type','category'],'asset_condition':['asset_condition','road_quality'],'service_signal':['service_signal','service_level'],'field_history':['field_history','previous_inspections'],'independent_signal':['independent_signal','external_evidence'],'report_volume':['report_volume','complaint_count'],'channel_reach':['channel_reach','reporting_reach'],'report_quality':['report_quality','complaint_quality'],'severity':['severity','priority'],'travel_cost':['travel_cost'],'latitude':['latitude','lat'],'longitude':['longitude','long','lng']}
 headers=reader.fieldnames or []; mapping={k:next((h for h in headers if h.lower().strip() in v),None) for k,v in aliases.items()}; missing=[k for k in aliases if mapping[k] is None]
 if missing: raise HTTPException(400,'Could not map required columns: '+', '.join(missing))
 inserted=0; errors=[]
 with conn() as c:
  for i,r in enumerate(rows,2):
   try:
    vals=[r[mapping[k]] for k in aliases]; nums=[float(v) for v in vals[3:]]
    if any(not 0<=v<=100 for v in nums[:9]): raise ValueError('scoring fields must be 0–100')
    if not -90<=float(vals[12])<=90 or not -180<=float(vals[13])<=180: raise ValueError('invalid coordinates')
    c.execute('INSERT OR REPLACE INTO sites VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',tuple(vals)+(datetime.datetime.now(datetime.timezone.utc).isoformat(),)); inserted+=1
   except Exception as e: errors.append(f'Row {i}: {e}')
 return {'inserted':inserted,'total_rows':len(rows),'mapping':mapping,'errors':errors,'note':'Imported rows replace matching site IDs; source data remains your responsibility.'}
class PlanRequest(BaseModel): budget:int=Field(default=4,ge=1,le=100); min_wards:int=Field(default=1,ge=0,le=30)
@app.post('/api/plan')
def plan(q:PlanRequest):
 a=analyse(); # explainable heuristic with ward diversity first, then fill by priority
 for x in a: x['priority_score']=round(.42*x['issue_evidence']+.23*x['severity']+.20*(100-x['supporting_sources']*15)+.15*(100-x['travel_cost']),1)
 chosen=[]; seen=set()
 for x in sorted(a,key=lambda z:z['priority_score'],reverse=True):
  if x['ward'] not in seen and len(seen)<q.min_wards and len(chosen)<q.budget: chosen.append(x);seen.add(x['ward'])
 for x in sorted(a,key=lambda z:z['priority_score'],reverse=True):
  if len(chosen)>=q.budget:break
  if x not in chosen:chosen.append(x)
 return {'budget':q.budget,'selected':chosen,'method':'Transparent greedy heuristic with ward-diversity first pass','optimality':'Not guaranteed optimal; use as decision support and verify constraints.'}
class Inspection(BaseModel):site_id:str; outcome:str; notes:str=''; officer:str='Demo field officer'
def list_inspections():
 with conn() as c:return [dict(x) for x in c.execute('SELECT * FROM inspections ORDER BY created_at DESC')]
@app.get('/api/inspections')
def inspections():return list_inspections()
@app.post('/api/inspections')
def inspect(x:Inspection):
 if x.outcome not in ['CONFIRMED','NOT_FOUND','RE_INSPECT']:raise HTTPException(400,'Invalid outcome')
 iid='VIS-'+uuid.uuid4().hex[:7].upper()
 with conn() as c:c.execute('INSERT INTO inspections VALUES(?,?,?,?,?,?)',(iid,x.site_id,x.outcome,x.notes,x.officer,datetime.datetime.now(datetime.timezone.utc).isoformat()))
 return {'id':iid,'status':'saved'}
@app.get('/api/evaluation')
def evaluation():
 a=analyse(); k=min(4,len(a)); civic=a[:k]; baseline=sorted(a,key=lambda x:x['reporting_visibility'],reverse=True)[:k]
 # Demonstration metric based only on existing field outcomes; no synthetic labels are invented.
 confirmed={x['site_id'] for x in list_inspections() if x['outcome']=='CONFIRMED'}
 return {'budget':k,'civicpulse_sites':[x['site_id'] for x in civic],'baseline_sites':[x['site_id'] for x in baseline],'confirmed_civicpulse':len(confirmed & {x['site_id'] for x in civic}),'confirmed_baseline':len(confirmed & {x['site_id'] for x in baseline}),'verified_outcomes':len(confirmed),'warning':'Metrics are provisional and based only on recorded field confirmations. With no verified outcomes, effectiveness cannot be claimed.'}
class Resolution(BaseModel):site_id:str;department:str;status:str='OPEN';notes:str=''
@app.post('/api/resolutions')
def resolution(x:Resolution):
 rid='RES-'+uuid.uuid4().hex[:7].upper()
 with conn() as c:c.execute('INSERT INTO resolutions VALUES(?,?,?,?,?,?)',(rid,x.site_id,x.department,x.status,x.notes,datetime.datetime.now(datetime.timezone.utc).isoformat()))
 return {'id':rid,'status':'saved'}
@app.get('/api/resolutions')
def resolutions():
 with conn() as c:return [dict(x) for x in c.execute('SELECT * FROM resolutions ORDER BY updated_at DESC')]

app.mount('/assets',StaticFiles(directory=ROOT/'frontend'),name='assets')
