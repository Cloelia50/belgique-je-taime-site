from datetime import date
import unittest,copy
from pathlib import Path
from tempfile import TemporaryDirectory
from apply_feed import merge,run,read,dump,ROOT,LOC,index
from markets import parse,update
from public_contract import digest
import shutil
class Publication(unittest.TestCase):
    def setUp(self):
        self.now=date(2027,1,2)
        self.maps={'COGITO':{},'COGITO_DIRECT':{}}
        self.event={'id':'demo','date':'2027-01-03','official_url':'https://example.org/event','title':'Musée'}
        self.feed={'schema':'bjt-public-data-v1','asof':'2027-01-02','channel':'agenda','items':[{'engine':'COGITO','record':self.event,'previous':None}]}
    def apply(self):return merge(self.maps,"agenda",self.feed,self.now)
    def test_multiple_receipts(self):
        self.assertEqual(self.apply(),1)
        self.assertEqual(self.apply(),0)
        self.assertEqual(len(self.maps['COGITO']),1)
    def test_freshness(self):
        self.feed['asof']='2026-01-02'
        with self.assertRaises(ValueError):self.apply()
    def test_reject_private_fields(self):
        self.event['internal_note']='non'
        with self.assertRaises(ValueError):self.apply()
    def test_stale(self):
        self.maps['COGITO']['demo']={**self.event,'time':'17:00'}
        with self.assertRaises(ValueError):self.apply()
        self.feed['items'][0]['previous']=digest(self.maps['COGITO']['demo'])
        self.event['time']='18:00'
        self.assertEqual(self.apply(),1)
    def test_atomic(self):
        self.feed['items'].append(dict(previous=None,engine='COGITO',record={**self.event,'id':'x'}))
        self.maps['COGITO']['x']={**self.event,'id':'x','time':'12:00'}
        with self.assertRaises(ValueError):self.apply()
        self.assertNotIn('demo',self.maps['COGITO'])
    def test_agendas(self):
        lines=['Dimanche 10.01.2027 - Boulevard du Souverain','Dimanche 10.01.2027 - Boulevard du Souverain','Dimanche 21.12.2025 - Parking du Carrefour','Dimanche 1er août 2027 · 10h à 18h','Dimanche 03.01.2027 - lieu inconnu']
        for k in ('aud','bvm'):self.assertEqual(len(parse(k,lines,self.now)),1)
        data={'items':[{'id':'x'}]}
        def down(url):raise TimeoutError()
        import contextlib,io
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(update(data,self.now,down)['items'],[{'id':'x'}])
    def test_integrated(self):
        import contextlib,io
        with TemporaryDirectory() as d:
            root=Path(d)
            for path,_,_ in LOC.values():
                for f in (path,path.split('/')[0]+'/index.html'):
                    (root/f).parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(ROOT/f,root/f)
            (root/'actualites').mkdir()
            (root/'actualites/agenda.json').write_text(dump(self.feed))
            with contextlib.redirect_stdout(io.StringIO()):
                run(root,self.now)
                snapshot={p:p.read_bytes() for p in root.rglob('*') if p.is_file()}
                run(root,self.now)
            self.assertEqual(snapshot,{p:p.read_bytes() for p in root.rglob('*') if p.is_file()})
            for f in ('belveillance/index.html','cogito/index.html','cogito/canonical.json'):
                self.assertIn('"id":"demo"',(root/f).read_text())
if __name__=="__main__":unittest.main()
