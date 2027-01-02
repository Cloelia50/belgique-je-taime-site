"""After a commit, check the deployed browser data instead of trusting a Git receipt."""
import json,re,time,subprocess
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
BASE="https://cloelia50.github.io/belgique-je-taime-site/"
PAGES={'activikids/':'ak-data','belveillance/':'bv-embedded-data','cogito/':'cogito-data','volet6/':'market-data','sorties-permanentes/':'permanent-data'}
def extract(html,tag):
    found=re.search('<script type="application/json" id="'+re.escape(tag)+'">([\\s\\S]*?)</script>',html)
    if not found:raise ValueError("Bloc public absent")
    return json.loads(found[1])
def check(p,revision):
    url=BASE+p+"?version="+revision[:12]
    with urlopen(Request(url,headers={"User-Agent":"BelgiqueJeTaime-public-check/1.0"}),timeout=10) as r:
        if not r.url.startswith(BASE) or r.status!=200:raise ValueError("Page indisponible")
        body=r.read(9500000).decode('utf8')
    path=ROOT/p
    if path.is_dir():path/='index.html'
    ref=path.read_text()
    if p == 'activikids/' and "function sessionKey(d)" in ref:
        if not all(token in body for token in ("function sessionKey(d)","function byOuting(rows)","sessionKey(x)===b.getAttribute('data-sid')")):
            return False
    if p in PAGES:return extract(body,PAGES[p])==extract(ref,PAGES[p])
    if p.endswith('.json'):return json.loads(body)==json.loads(ref)
    if p=="":return 'id="services"' in body and all('href="'+x+'/"' in body for x in ('ecotank','activikids','belveillance','cogito','lirabelge','volet6'))
    return re.findall(r'<article\b.*?</article>',body,re.S)==re.findall(r'<article\b.*?</article>',ref,re.S) and '<h1' in body
def main():
    revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip()
    pending=list(PAGES)+['','guides/sorties-ce-week-end/','belveillance/catalogue.json']
    if (ROOT/'actualites/etat.json').exists():pending.append('actualites/etat.json')
    for delay in (0,15,20,25,30,40):
        time.sleep(delay)
        def compare(p):
            try:return check(p,revision)
            except Exception as e:
                print("En attente",p,type(e).__name__)
                return False
        with ThreadPoolExecutor(max_workers=3) as pool:
            pending=[p for p,ok in zip(pending,pool.map(compare,pending)) if not ok]
        if not pending:
            print("GitHub Pages a diffusé les catalogues et la sélection du week-end.")
            return
    raise SystemExit("Pages à surveiller après déploiement : "+", ".join(x or 'accueil' for x in pending))
if __name__=="__main__":main()
