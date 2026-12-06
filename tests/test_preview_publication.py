import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from publish_preview_ui import stage,CACHE_POLICY
class PreviewPublicationTests(unittest.TestCase):
 def test_only_small_ui_files_are_staged_for_every_public_prefix(self):
  with tempfile.TemporaryDirectory() as tmp:
   out=stage(Path(tmp)/'ui');files=[p for p in out.rglob('*') if p.is_file()]
   self.assertEqual({p.name for p in files},{'index.html','preview.js','preview.css','region.json'})
   metadata=[p for p in files if p.name=='region.json']
   route_labels={json.loads(p.read_text())['routeOverlayLabel'] for p in metadata}
   self.assertEqual(route_labels,{
    'Rota Vicentina','Lycian Way','Camino Portugués','Camino del Norte','Camino Primitivo',
    'Jordan Trail','Via Transilvanica','Camino Inglés','Camino de Invierno','Camino Sanabrés',
    'Appalachian Trail 1/8 Springer Mountain–Davenport Gap',
    'Appalachian Trail 2/8 Davenport Gap–Damascus',
    'Appalachian Trail 3/8 Damascus–Daleville',
    'Appalachian Trail 4/8 Daleville–Harpers Ferry',
    'Appalachian Trail 5/8 Harpers Ferry–Delaware Water Gap',
    'Appalachian Trail 6/8 Delaware Water Gap–North Adams',
    'Appalachian Trail 7/8 North Adams–Gorham',
    'Appalachian Trail 8/8 Gorham–Katahdin',
    'Pacific Crest Trail 1/10 Campo–Cajon Pass',
    'Pacific Crest Trail 2/10 Cajon Pass–Walker Pass',
    'Pacific Crest Trail 3/10 Walker Pass–Tuolumne Meadows',
    'Pacific Crest Trail 4/10 Tuolumne Meadows–Donner Summit',
    'Pacific Crest Trail 5/10 Donner Summit–Burney Falls',
    'Pacific Crest Trail 6/10 Burney Falls–Ashland',
    'Pacific Crest Trail 7/10 Ashland–Willamette Pass',
    'Pacific Crest Trail 8/10 Willamette Pass–Cascade Locks',
    'Pacific Crest Trail 9/10 Cascade Locks–Snoqualmie Pass',
    'Pacific Crest Trail 10/10 Snoqualmie Pass–Canada Border',
    'John Muir Trail',
    'Via Francigena',
    'Camino Finisterre and Muxía',
    'Vía de la Plata',
    'Camino Mozárabe',
    'Camino Lebaniego and Vadiniense',
    'Via Podiensis / GR 65',
    'Via Tolosana / Camino Aragonés',
    'Via di Francesco',
    'Camino Ignaciano',
    'Fátima Ways',
    'South West Coast Path',
    'West Highland Way',
    'Kerry Way',
    'Dingle Way',
    'Wicklow Way',
   })
   legacy=out/'OpenBareMap/preview-v2/england-wales/index.html';catalog=json.loads((ROOT/'config/preview-regions.json').read_text());latest=next(e['url'] for e in catalog if e['id']=='england-wales')
   self.assertEqual(len([p for p in files if p.name=='index.html']),len(catalog)+1)
   self.assertIn('http-equiv="refresh"',legacy.read_text());self.assertIn(latest,legacy.read_text())
   self.assertIn('must-revalidate',CACHE_POLICY)
