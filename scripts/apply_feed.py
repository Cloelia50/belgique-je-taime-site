"""Reconcile public-only deltas and keep the three offline HTML copies in sync."""
from pathlib import Path
import json,re,sys
from datetime import datetime,date,timedelta
from zoneinfo import ZoneInfo
from public_contract import validate,digest
ROOT=Path(__file__).resolve().parents[1]
LOC={'ACTIVIKIDS':('activikids/data/catalog.json','events','ak-data'),
     'BELVEILLANCE':('belveillance/catalogue.json','items','bv-embedded-data'),
     'COGITO':('cogito/canonical.json','events','cogito-data')}
def dump(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def save(p,raw):
    if p.exists() and p.read_text()==raw:return
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_name(p.name+'.tmp')
    tmp.write_text(raw,encoding="utf-8");tmp.replace(p)
def page(p,tag):
    tagpattern=r'<script type="application/json" id="'+re.escape(tag)+r'">([\s\S]*?)</script>'
    html=p.read_text()
    hits=list(re.finditer(tagpattern,html))
    if len(hits)!=1:raise ValueError('Bloc HTML manquant '+tag)
    m=hits[0]
    return html[:m.start(1)],json.loads(m[1]),html[m.end(1):]
def index(rows):
    by_id={x['id']:x for x in rows}
    if not by_id or len(by_id)!=len(rows):raise ValueError("Identités manquantes ou en double")
    return by_id
def merge(maps,channel,batch,now):
    validate(batch,channel)
    when=date.fromisoformat(batch['asof'])
    if not now-timedelta(days=5)<=when<=now:raise ValueError("Lot périmé")
    pending=[]
    for item in batch['items']:
        engine=item['engine'];record=item['record'];before=item['previous']
        uid=record['id'];current=maps[engine].get(uid)
        if current==record:continue
        if before!=(digest(current) if current else None):raise ValueError('La version affichée a changé. Recalculer le lot.')
        if engine=="COGITO_DIRECT" and uid in maps["COGITO"]:raise ValueError("Conférence déjà classée")
        if engine=="ACTIVIKIDS":
            if not all(isinstance(record.get(k),list) for k in ('th','mois','ed','days')):raise ValueError("Filtres incomplets")
            old={d.get("sid") or (d["s"],d.get("hs")) for d in (current or {}).get("ed",[])}
            new={d.get("sid") or (d["s"],d.get("hs")) for d in record["ed"]}
            if not old.issubset(new):raise ValueError("Séance disparue")
        if engine=="BELVEILLANCE" and not(record.get('verified') is True and record.get('publication_status')=='Autorisé'):raise ValueError("Autorisation absente")
        pending.append((engine,uid,record))
    for engine,uid,record in pending:maps[engine][uid]=record
    return len(pending)
def run(root=ROOT,now=None):
    now=now or datetime.now(ZoneInfo("Europe/Brussels")).date()
    day=now.isoformat()
    raw={};maps={};html={};file={}
    for engine,(f,key,tag) in LOC.items():
        raw[engine]=read(root/f);maps[engine]=index(raw[engine][key])
        file[engine]=root/f.split('/')[0]/"index.html"
        html[engine]=page(file[engine],tag)
    cg=html['COGITO'][1];all_cog=index(cg['events'])
    maps['COGITO_DIRECT']={k:x for k,x in all_cog.items() if k not in maps["COGITO"]}
    state=root/'actualites/etat.json'
    receipts=read(state) if state.exists() else {}
    for channel in ('agenda','cogito'):
        inp=root/('actualites/'+channel+'.json')
        if not inp.exists():continue
        data=read(inp)
        fingerprint=digest(data)
        if receipts.get(channel,{}).get("digest")==fingerprint:continue
        changes=merge(maps,channel,data,now)
        receipts[channel]={'digest':fingerprint,'asof':data["asof"],'applied':day,'changes':changes}
        print(channel,changes,"modifications")
    from activikids_sessions import BATCH, reviewed_calendar, update_page
    migrate = receipts.get('agenda',{}).get('digest') == BATCH and 'function sessionKey(d)' not in html['ACTIVIKIDS'][2]
    if migrate:
        reviewed_calendar(maps['ACTIVIKIDS'])
    # Keep direct and canonical events, with one public object per identity.
    by_id={**maps["COGITO_DIRECT"],**maps["COGITO"]}
    future=list(by_id.values())
    if not set(all_cog)<=set(by_id):raise ValueError("Régression de l'agenda")
    bv=html['BELVEILLANCE'][1]
    result={}
    for eng,(f,key,tag) in LOC.items():
        data=raw[eng];rows=list(maps[eng].values())
        index(rows)
        if data[key]!=rows:
            data[key]=rows;data["asof" if eng=="ACTIVIKIDS" else "updated_at"]=day
            result[root/f]=dump(data)+"\n"
    if cg['events']!=future or cg['export_meta'].get('event_count')!=len(future):
        cg['events']=future;cg['export_meta'].update(event_count=len(future),generated_on=day)
    bdata=raw['BELVEILLANCE']['items']
    if bv.get('belveillance')!=bdata or bv.get('cogito')!=future:
        bv.update(belveillance=bdata,cogito=future,built=day)
    for eng,contents in [('ACTIVIKIDS',raw['ACTIVIKIDS']),('COGITO',cg),('BELVEILLANCE',bv)]:
        a,_,b=html[eng]
        result[file[eng]]=a+dump(contents).replace("<","\\u003c")+b
    if migrate:
        result[file['ACTIVIKIDS']]=update_page(result[file['ACTIVIKIDS']])
    market=root/"volet6/index.html"
    if market.is_file():
        start,_,end=page(market,'market-data')
        result[market]=start+dump(read(root/'volet6/catalogue.json')).replace("<","\\u003c")+end
    permanent=root/"sorties-permanentes/index.html"
    if permanent.is_file():
        start,_,end=page(permanent,"permanent-data")
        result[permanent]=start+dump(read(root/"sorties-permanentes/catalogue.json")).replace("<","\\u003c")+end
    if receipts:result[state]=dump(receipts)+"\n"
    for p,s in result.items():save(p,s)
    print("Cohérence des agendas",len(maps['ACTIVIKIDS']),len(bdata),len(future))
if __name__=="__main__":run()
