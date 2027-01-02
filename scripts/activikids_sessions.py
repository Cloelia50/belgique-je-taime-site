"""One-time, version-checked conversion of the embedded Activikids page."""
from copy import deepcopy
from public_contract import digest

BATCH = "b658ed62bc1b1b3ddf1f7b47b45478f55f83701031d1c588c24c3a6127fae14a"


def reviewed_calendar(events):
    # The January dates are listed on the Les Coeurs de Bois programme.
    # Both Wolubilis performances only have waiting lists.
    # Retain all the historical editions and their public identifiers.
    for uid, expected in {
        "EVT-0257":"d5e4c4bfcd854a8e69d8c9895f265196c493da216e7b010e154336d7f06bb0b6",
        "EVT-0258":"55fbb347c92a9d0acaa9ce69465180fca945b1f7cbfc0394c5cfb0b52c691121",
        "EVT-X-95F0338D22CD68":"395aab5811f61189e4a0a48e22eac1035a18936d214acfb023fe4ff7610aef4d"
    }.items():
        if digest(events[uid]) != expected:
            raise ValueError("Revoir le programme actualisé avant correction")
        e = events[uid] = deepcopy(events[uid])
        by_date = {d["s"]:d for d in e["ed"]}
        if uid == "EVT-X-95F0338D22CD68":
            by_date["2027-01-14"]["hidden"] = True
            by_date["2027-01-16"].pop("hidden")
            by_date["2027-01-16"]["he"] = "15:40"
        else:
            day,slug = ("2027-02-14","pirates") if uid=="EVT-0257" else ("2027-04-18","pierre-et-le-loup")
            by_date[day].update(sold_out=True, src="https://www.wolubilis.be/a-voir/"+slug+"/")


def update_page(html):
    def edit(old, new):
        nonlocal html
        if html.count(old) != 1:
            raise ValueError("Version de page incompatible : "+old[:42])
        html = html.replace(old,new)

    edit("var so=OCC.filter(function(o){return passEvent(o.e,{priceEdition:o.d})&&passDate(o)}).length;",
         "var so=byOuting(listSoon()).length;")
    edit("var COORDS=DATA.coords, THEMES=DATA.themes;", """var COORDS=DATA.coords, THEMES=DATA.themes;
// Municipal reference points, never presented as precise venue coordinates.
Object.entries({'Charleroi':[50.4167,4.4442],'Brugelette':[50.5833,3.85],
 'Frameries':[50.4089,3.8906],'Liège':[50.6397,5.5706],'Anvers':COORDS.Antwerpen,
 'Gand':[51.05,3.7333],'Louvain':[50.8833,4.7],'Mortsel':[51.15,4.45]})
 .forEach(function(pair){if(!COORDS[pair[0]])COORDS[pair[0]]=pair[1]});""")
    edit("if(p.mode==='commune'&&p.radius===0)return co===p.commune;",
         """if(p.mode==='commune'&&p.radius===0){
    var alias={'Bruxelles':'Bruxelles-Ville','Antwerpen':'Anvers'};
    return (alias[co]||co)===(alias[p.commune]||p.commune);
  }""")
    edit("||c==='Bruxelles'||c==='Forêt de Soignes'","||c==='Bruxelles'||c==='Antwerpen'||c==='Forêt de Soignes'")
    edit(".ak .ak-when-line{", """.ak .ak-times{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 9px}
.ak .ak-time{padding:7px 11px;min-height:40px;background:var(--ak-surface);border:1px solid var(--c);color:var(--ak-text);border-radius:16px;cursor:pointer;font:inherit;font-weight:700;font-size:14px}
.ak .ak-time:hover,.ak .ak-time:focus-visible{background:var(--ak-lilac);outline:2px solid currentColor;outline-offset:1px}
.ak .ak-when-line{""")
    edit("OCC.sort(function(a,b){return a.s<b.s?-1:a.s>b.s?1:(a.e.n<b.e.n?-1:1)});",
         """function sessionKey(d){return d?(d.sid||d.hs||''):''}
function bySession(a,b){
  return a.s.localeCompare(b.s)||(a.hs||'99:99').localeCompare(b.hs||'99:99');
}
OCC.sort(function(a,b){return bySession(a.d,b.d)||a.e.n.localeCompare(b.e.n,'fr')});
// Only combine matching timed sessions after applying the visitor's filters.
function byOuting(rows){
  var groups=new Map(),cards=[];
  rows.forEach(function(o){
    var d=o.d;
    if(!d.hs||!d.sid||o.s!==o.en){cards.push(o);return}
    var key=JSON.stringify([o.e.id,o.s,d.lieu,d.prix,d.title,d.prog,d.src]);
    var card=groups.get(key);
    if(!card){
      card=Object.assign({},o,{slots:[d]});groups.set(key,card);cards.push(card);
    }else if(card.slots.some(function(x){return x.hs===d.hs})){cards.push(o)}
    else card.slots.push(d);
  });
  return cards;
}
function timeChoices(o){
  return '<div class="ak-times" role="group" aria-label="Choisir une séance">'+o.slots.map(function(d){
    return '<button class="ak-time" type="button" data-open="'+esc(o.e.id)+'" data-occ="'+esc(d.s)+'" data-sid="'+esc(sessionKey(d))+'" aria-label="'+esc(o.e.n+' à '+d.hs)+'">'+esc(d.hs)+'</button>';
  }).join('')+'</div>';
}""")
    edit("var rows=listSoon(),gs=groupsSoon(rows);total=rows.length;",
         "var sessions=listSoon(),rows=byOuting(sessions),gs=groupsSoon(rows);total=rows.length;")
    edit("label=total===1?'rendez-vous':'rendez-vous';",
         "label=(total===1?'sortie':'sorties')+(sessions.length>total?' · '+sessions.length+' créneaux':'');")
    edit("n=OCC.filter(function(o){return passEvent(o.e,{priceEdition:o.d})&&passDate(o,d[0])}).length",
         "n=byOuting(OCC.filter(function(o){return passEvent(o.e,{priceEdition:o.d})&&passDate(o,d[0])})).length")
    edit("""data-occ="'+esc(o.s)+'">'+block""","""data-occ="'+esc(o.s)+'" data-sid="'+esc(sessionKey(o.d))+'">'+block""")
    edit("""(when?'<p class="ak-when-line">'+esc(when)+'</p>':'')""",
         """(o.slots&&o.slots.length>1?timeChoices(o):when?'<p class="ak-when-line">'+esc(when)+'</p>':'')""")
    edit("""data-fromsur="1"><span""","""data-sid="'+esc(sessionKey(o&&o.d))+'" data-fromsur="1"><span""")
    edit("function openEvent(id,occStart){","function openEvent(id,occStart,sid){")
    edit("var ups=e.ed.filter(function(d){return d.s&&(d.e||d.s)>=TODAY&&d.st!=='annulee'}).sort(function(a,b){return a.s<b.s?-1:1});",
         "var ups=e.ed.filter(function(d){return d.s&&d.st!=='annulee'&&occurrenceStillRelevant({e:e,d:d,s:d.s,en:d.e||d.s})}).sort(bySession);")
    edit("var cur=ups.filter(function(d){return d.s===occStart})[0]||ups[0];",
         """var cur=ups.find(function(d){return d.s===occStart&&(!sid||sessionKey(d)===sid)})||ups[0];
  if(cur)ups=[cur].concat(ups.filter(function(d){return d!==cur}));""")
    edit("""op.getAttribute('data-occ'));return""","""op.getAttribute('data-occ'),op.getAttribute('data-sid'));return""")
    edit("""data-ics="'+esc(e.id)+'" data-occ""","""data-ics="'+esc(e.id)+'" data-sid="'+esc(sessionKey(cur))+'" data-occ""")
    edit("""data-share="'+esc(e.id)+'" data-occ""","""data-share="'+esc(e.id)+'" data-sid="'+esc(sessionKey(cur))+'" data-occ""")
    for day in ("os","os2"):
        edit("return x.s==="+day+"}", "return x.s==="+day+"&&sessionKey(x)===b.getAttribute('data-sid')}")
    edit("""dateRange({s:d2.s,en:d2.e||d2.s}):''""","""dateRange({s:d2.s,en:d2.e||d2.s})+(hours(d2)?' · '+hours(d2):''):''""")
    edit("if(!endTimeAppliesOnDay(o,day))return true;", """if(day===TODAY&&o.s===o.en&&o.d.hs&&!o.d.he&&/^ED-BJT-FAM-2701-/.test(o.d.sid||'')){
    return hmMinutes(o.d.hs)>=hmMinutes(NOWHM);
  }
  if(!endTimeAppliesOnDay(o,day))return true;""")
    edit("if(e._dur==null)return false;", """var duration=sessionDuration(e,skip.priceEdition);
    if(duration==null)return false;""")
    edit("e._dur>100","duration>90")
    edit("e._dur<100||e._dur>300","duration<=90||duration>=300")
    edit("e._dur<300","duration<300")
    edit("function hours(d){", """function sessionDuration(e,d){
  if(d&&d.s===d.e&&d.hs&&d.he&&d.he>d.hs)return hmMinutes(d.he)-hmMinutes(d.hs);
  return e._dur;
}
function hours(d){""")
    edit("e.duree?{t:e.duree,c:''}", "cur&&cur.he&&cur.hs&&cur.he>cur.hs&&cur.s===cur.e?{t:sessionDuration(e,cur)+' min',c:''}:e.duree?{t:e.duree,c:''}")
    return html
