"""Public record contract. No access to files, network or credentials."""
import hashlib, json, re
from urllib.parse import urlsplit
from datetime import date

KINDS = {"agenda":("ACTIVIKIDS","BELVEILLANCE","COGITO"),"cogito":("COGITO_DIRECT",)}
FIELDS={
    "ACTIVIKIDS":"adr age amax amin auto auto_mode canonical_ids cat co days duree eat ed free id io k lang langFree last lat lieu lng mail mois moisTxt n next note org per pmax pmin pmr pous prix q rain regle resa stat tel th url url_legacy wc z",
    "BELVEILLANCE":"availability booking_method booking_required booking_url category commune date date_end description festival id modes organizer price_label publication_status region source_evidence time title url venue verified",
    "COGITO":"booking_method booking_required category city date description end id is_free location mode official_url price_label registration_url start subject time title",
    "COGITO_DIRECT":"id title date start end time location city mode price_label price_eur is_free organizer speakers speaker_roles subject category format official_url registration_url ticketing_url ticketing_kind language description sources",
    "ed":"amin amax title weekdays e auto src booking_method sources_legacy s prix prog lieu st sid y adr he booking hs",
    "sources":"url label official"
}
BAN=re.compile(r'(?i)javascript\s*:|data\s*:\s*text/html|<\s*/?[a-z!]|(?:token|secret|api_key|password|signature|access_key)=|drive\.google\.com|docs\.google\.com/spreadsheets|github_pat_|gh[pousr]_\w{16}|PRIVATE KEY|gserviceaccount\.com|belgique-je-taime-robots|(?:review|private)/|ID ligne|Note interne|authorization_fingerprint|private_key|client_secret|localhost\b|127\.0\.0\.1')
def digest(record):
    return hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def check_fields(record,engine,depth=0):
    allowed=set(FIELDS[engine].split())|{"cancelled","availability","publication_history","sold_out","hidden"}
    if not isinstance(record,dict) or set(record)-allowed or depth>6:
        raise ValueError('Champs inconnus ou privés')
    for key,value in record.items():
        if key in ("publication_history","ed","sources"):
            if not isinstance(value,list):raise ValueError('Collection illisible')
            for row in value:check_fields(row,engine if key=="publication_history" else key,depth+1)
        elif isinstance(value,dict) or (isinstance(value,list) and any(isinstance(v,(dict,list)) for v in value)):
            raise ValueError('Structure non publique')
        if key in ("url","src","booking","official_url","booking_url","ticketing_url","registration_url") and value:
            u=urlsplit(str(value))
            if u.scheme not in ("https","http") or not u.hostname or "." not in u.hostname or u.username:raise ValueError('Lien non public')
def check_item(item,channel):
    if set(item)!={"engine","record","previous"} or item["engine"] not in KINDS[channel]:raise ValueError('Moteur inattendu')
    if item["previous"] is not None and (channel=="cogito" or not re.fullmatch('[a-f0-9]{64}',item["previous"])):raise ValueError('Version incorrecte')
    e=item["record"]
    check_fields(e,item["engine"])
    raw=json.dumps(e,ensure_ascii=False,allow_nan=False)
    if len(raw.encode())>64000 or BAN.search(raw):raise ValueError("Texte à contrôler")
    if not (e.get("id") and (e.get("title") or e.get("n")) and (e.get("url") or e.get("official_url") or any(d.get('src') for d in e.get("ed",[])))):raise ValueError('Fiche incomplète')
    if item["engine"]=="ACTIVIKIDS":
        if not e.get('ed'):raise ValueError('Sans séance')
        for d in e["ed"]:date.fromisoformat(d["s"])
    else:date.fromisoformat(e['date'])
def validate(batch,channel):
    if set(batch)!={"asof","schema","channel","items"} or batch['schema']!="bjt-public-data-v1" or batch['channel']!=channel or not isinstance(batch['items'],list) or len(batch["items"])>180:raise ValueError("Lot inexploitable")
    date.fromisoformat(batch["asof"])
    seen=set()
    for item in batch['items']:
        check_item(item,channel)
        uid=(item["engine"],item["record"]["id"])
        if uid in seen:raise ValueError('Identité déjà traitée')
        seen.add(uid)
    return True
