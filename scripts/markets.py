"""Read only explicit dates from two official public agenda pages."""
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo
import json,re,sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

SITES={"aud":"https://www.auderghem.be/les-brocantes-auderghem","bvm":"https://brusselsvintagemarket.be/agenda"}
MONTHS="janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
AGENT='BelgiqueJeTaimeAgenda/1.0 (+https://cloelia50.github.io/belgique-je-taime-site/methodologie.html)'
FILE=Path(__file__).resolve().parents[1]/"volet6/catalogue.json"
class Blocks(HTMLParser):
    def __init__(self):
        super().__init__();self.blocks=[];self.buf=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('li','h2','h3','h4','p','br'):self.flush()
    def handle_endtag(self,tag):
        if tag in ('li','h2','h3','h4','p'):self.flush()
    def handle_data(self,data):self.buf.append(data)
    def flush(self):
        if self.buf:self.blocks.append(" ".join(" ".join(self.buf).split()))
        self.buf=[]
def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':AGENT}),timeout=16) as resp:
        if urlsplit(resp.url).hostname!=urlsplit(url).hostname or not resp.url.startswith("https://"):raise ValueError("Changement de source")
        data=resp.read(2000001)
        if len(data)>2000000:raise ValueError("Page trop volumineuse")
        return data.decode('utf-8')
def download(url):
    robots=RobotFileParser()
    try:robots.parse(fetch("https://"+urlsplit(url).hostname+"/robots.txt").splitlines())
    except Exception as e:
        if getattr(e,'code',0)!=404:raise
        robots.parse([])
    if not robots.can_fetch(AGENT,url):raise ValueError("Lecture non autorisée")
    page=Blocks();page.feed(fetch(url));page.flush()
    return page.blocks
def parse(src,lines,now):
    found={}
    for line in lines:
        if src=='aud':
            m=re.fullmatch(r'Dimanche\s+(\d{1,2})\.(\d{1,2})\.(\d{4})\s*[-–—]\s*(Viaduc Herrmann-Debroux(?: \(vêtements\))?|Boulevard du Souverain|Parking du Carrefour)',line,re.I)
            if not m:continue
            d=date(int(m[3]),int(m[2]),int(m[1]))
            title='Brocante de vêtements' if 'vêtement' in line else 'Brocante d’Auderghem'
            city='Auderghem';loc=m[4].split(" (")[0];description='Consultez le calendrier communal pour les informations pratiques.'
        else:
            m=re.fullmatch(r'Dimanche\s+(\d{1,2})(?:er)?\s+([a-zéû]+)\s+(\d{4})\s*[·—–-]\s*(\d{1,2})h\s+à\s+(\d{1,2})h',line,re.I)
            if not m or not 0<=int(m[4])<int(m[5])<=23:continue
            d=date(int(m[3]),MONTHS.index(m[2].lower())+1,int(m[1]))
            title="Brussels Vintage Market";city="Bruxelles";loc="Halles Saint-Géry · Place Saint-Géry 1"
            description=f"Marché vintage de {int(m[4])} h à {int(m[5])} h. Vêtements, accessoires et objets de seconde main."
        if d<now or d>now+timedelta(days=450) or d.weekday()!=6:continue
        uid='V6-'+src.upper()+'-'+d.isoformat()
        found[uid]=dict(id=uid,title=title,category='vintage',date=d.isoformat(),city=city,location=loc,description=description,
                        source_url=SITES[src],editorial_status='Date annoncée dans l’agenda officiel')
    return found
def update(data,now,fetcher=download):
    existing={x["id"]:x for x in data["items"]}
    for src,url in SITES.items():
        try:
            rows=parse(src,fetcher(url),now)
            if not rows or len(rows)>75:raise ValueError("Aucune date exploitable ou volume inattendu")
            existing.update(rows)
            print(src,len(rows),"dates annoncées")
        except Exception as exc:
            print("::warning::Agenda",src,"indisponible, dernière version conservée.",type(exc).__name__)
    data['items']=sorted(existing.values(),key=lambda x:(x.get("date") or "9999",x["id"]))
    data['verification_note']="Dates issues des calendriers officiels. Vérifiez les éventuels changements avant de partir."
    return data
def write(data,now):
    old=json.loads(FILE.read_text())
    if data!=old:
        data['updated_at']=now.isoformat()
        FILE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=="__main__":
    now=datetime.now(ZoneInfo('Europe/Brussels')).date()
    data=update(json.loads(FILE.read_text()),now)
    write(data,now)
    if not any((x.get('date') or "")>=now.isoformat() for x in data['items']):sys.exit("Aucune prochaine date, vérifier les sources")
