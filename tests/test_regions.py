from pathlib import Path
import hashlib
import json
import sys
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from regions import ROOT,profile,region_path,region_style,active_map,process_script

class RegionalEditionTests(unittest.TestCase):
    def test_finished_release_survives_removed_intermediates_but_rejects_changed_maps(self):
        import run_full_region
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);region=root/'regions/england-wales';region.mkdir(parents=True)
            tile=root/'map.mbtiles';tile.write_bytes(b'verified release checkpoint')
            selection=region/'active-map.json'
            selection.write_text(json.dumps({'storageRevision':'2.0.0-england-wales-r3','datasets':{'basemap':{'path':tile.name,'sha256':hashlib.sha256(tile.read_bytes()).hexdigest()}}}))
            (region/'garmin').mkdir();(region/'garmin/build-report.json').write_text('{}')
            with patch.object(run_full_region,'ROOT',root),patch.object(run_full_region,'region_path',return_value=selection),patch.object(run_full_region,'run') as run:
                run_full_region.main('england-wales')
                scripts=[c.args[0] for c in run.call_args_list]
                self.assertNotIn('scripts/fetch_region.py',scripts)
                self.assertNotIn('scripts/build_topography.py',scripts)
                self.assertIn('scripts/validate_region.py',scripts)
                run.reset_mock();tile.write_bytes(b'changed release')
                with self.assertRaisesRegex(ValueError,'Selected dataset changed'):run_full_region.main('england-wales')
                run.assert_not_called()

    def test_ireland_defaults_and_mobile_baseline_are_preserved(self):
        self.assertEqual(region_path('ireland','active-map.json'),ROOT/'active-map.json')
        shared=json.loads((ROOT/'style/openbaremap.json').read_text())
        ireland=region_style()
        self.assertNotIn('national-trails',shared['sources'])
        self.assertIn('national-trails',ireland['sources'])
        self.assertEqual(len(ireland['sources']['national-trails']['data']['features']),55)
        self.assertEqual(active_map(),json.loads((ROOT/'active-map.json').read_text()))
        from regions import accepted_ireland_baseline
        baseline=accepted_ireland_baseline()
        for relative,expected in baseline['files'].items():
            self.assertRegex(expected,r'^[0-9a-f]{64}$')
            payload=ROOT/relative
            if not payload.exists():continue
            with payload.open('rb') as stream:
                self.assertEqual(hashlib.file_digest(stream,'sha256').hexdigest(),expected,relative)

    def test_england_wales_style_has_only_resolvable_regional_sources(self):
        style=region_style('england-wales');ids=[l['id'] for l in style['layers']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertNotIn('townlands',style['sources']);self.assertNotIn('irish-grid',style['sources'])
        self.assertIn('british-grid',style['sources'])
        for layer in style['layers']:
            if 'source' in layer:self.assertIn(layer['source'],style['sources'])
        self.assertNotIn('name_ga',json.dumps(style))
        self.assertIn('name_cy',json.dumps(style))
        self.assertEqual(style['sources']['coast']['bounds'],profile('england-wales')['coastContextBounds'])

    def test_full_extent_and_independent_garmin_identity(self):
        p=profile('england-wales')
        self.assertEqual(p['sourceSlugs'],['england','wales','isle-of-man'])
        self.assertEqual(p['sourceBaseOverrides']['isle-of-man'],'https://download.geofabrik.de/europe/')
        self.assertIn('Isle of Man',p['coverage'])
        self.assertEqual(p['terrainBounds'],[-7,49,3,56])
        self.assertNotEqual(p['garminFamilyId'],json.loads((ROOT/'garmin/config.json').read_text())['familyId'])
        self.assertEqual(p['contourIntervalMetres'],20)
        self.assertEqual(p['gridCRS'],'EPSG:27700')
        with self.assertRaises(ValueError):region_path('../ireland','active-map.json')

    def test_welsh_processing_preserves_access_fields_and_shared_classification(self):
        lua=shutil.which('lua')
        if not lua:self.skipTest('Lua runtime unavailable')
        cases=(ROOT/'tests/fixtures/process_cases.lua').read_text().replace('name:ga','name:cy').replace('name_ga','name_cy')
        cases += '\nrun("way",{highway="path",designation="public_footpath",horse="no",bicycle="yes",foot="designated",sac_scale="hiking",trail_visibility="good"},false)\nlocal p=find("transportation").attributes;assert(p.designation=="public_footpath" and p.horse=="no" and p.bicycle=="yes" and p.foot=="designated" and p.sac_scale=="hiking" and p.trail_visibility=="good")\n'
        with tempfile.TemporaryDirectory() as directory:
            script=Path(directory)/'process.lua';fixture=Path(directory)/'cases.lua'
            script.write_text(process_script('england-wales'));fixture.write_text(cases)
            result=subprocess.run([lua,str(fixture),str(script)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
