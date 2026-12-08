#!/usr/bin/env python3
"""Build an independently identified, display-only Garmin regional edition."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'garmin'))
from openbaremap import ROOT,digest,write
from regions import PERMANENT_ICE, terrain_file,profile,region_path,garmin_work,has_route_overlay,REGIONS
from build import java_path,tools,run
from identities import validate_config,write_tile_args

def compress(source,target):
    with source.open('rb') as src,target.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=4) as dst:shutil.copyfileobj(src,dst)
    return {'path':str(target.relative_to(ROOT)),'sha256':digest(target),'uncompressedSHA256':digest(source)}

def add_permanent_ice_style(style, family_id):
    polygons = style / 'polygons'
    rules = polygons.read_text()
    typ = style / f'OBM{family_id}.txt'
    text = typ.read_text()
    for kind, (label, color, _, code) in PERMANENT_ICE.items():
        rule = f'obm:landcover={kind} [{code} resolution 20]\n'
        if rule not in rules:
            rules = rule + rules
        if f'Type={code}\n' not in text:
            text = text.replace('Type=0x3c,7\n', f'Type={code},7\nType=0x3c,7\n')
            text += (f'\n[_polygon]\nType={code}\nString={label}\nFontStyle=NoLabel\n'
                     f'Xpm="0 0 1 0"\n"a c {color}"\n[end]\n')
    polygons.write_text(rules)
    typ.write_text(text)

def main(region, geometry=None):
    from fetch_region import fetch_dem_padding
    fetch_dem_padding(region)
    p=profile(region);dest=ROOT/'regions'/region/'garmin';dest.mkdir(parents=True,exist_ok=True)
    work=garmin_work(region);work.mkdir(parents=True,exist_ok=True)
    inputs=dest/'inputs';inputs.mkdir(exist_ok=True)
    lock=dest/'inputs.lock.json'
    geometry=geometry if geometry is not None else ROOT/'build'/(region+'-geometry')
    geometry_report=json.loads((geometry/'geometry-report.json').read_text())
    ice_counts = geometry_report.get('permanentIce', {})
    if p.get('permanentIce') and set(ice_counts) != set(PERMANENT_ICE):
        raise ValueError('Rebuild geometry with permanent ice enabled')
    for name,expected in geometry_report['outputs'].items():
        if digest(geometry/name)!=expected:raise ValueError('Geometry checkpoint changed: '+name)
    land_source=ROOT/'build'/(region+'-topography')/'land.geojson'
    if p.get('garminContextBounds'):
        context=dest/'coastal-context';context.mkdir(exist_ok=True)
        land_source=context/'land.geojson'
        coastal=json.loads((ROOT/'coast-sources.lock.json').read_text())
        toolchain=json.loads((ROOT/'topography-toolchain.lock.json').read_text())
        ogr=toolchain['ogr2ogr']['path']
        if digest(ROOT/coastal['path'])!=coastal['sha256'] or digest(ogr)!=toolchain['ogr2ogr']['sha256']:raise ValueError('Garmin coastal source/tool changed')
        if not land_source.exists():
            env=os.environ.copy();env['PROJ_DATA']=str(Path(toolchain['proj_database']['path']).parent)
            source='/vsizip/'+str(ROOT/coastal['path'])+'/land-polygons-split-4326/land_polygons.shp'
            subprocess.run([ogr,'-f','GeoJSON',str(land_source),source,'-spat',*map(str,p['garminContextBounds']),'-clipsrc',*map(str,p['garminContextBounds']),'-lco','COORDINATE_PRECISION=7'],env=env,check=True)
            from polygonal_coast import polygonal_coast
            coastline_filtering=polygonal_coast(land_source, repair_invalid=p.get('repairClippedCoastline',False))
            write(context/'source.json',{'source':coastal,'bounds':p['garminContextBounds'],'sha256':digest(land_source),'coastlineFiltering':coastline_filtering})
        if digest(land_source)!=json.loads((context/'source.json').read_text())['sha256']:raise ValueError('Garmin coastal context changed')
    if not lock.exists():
        records=[]
        for name,path in [('contours',geometry/'contours.geojson'),('landcover',geometry/'landcover.geojson'),('land',land_source)]:records.append(compress(path,inputs/(name+'.geojson.gz')))
        write(lock,{'region':region,'inputs':records})
    for item in json.loads(lock.read_text())['inputs']:
        if digest(ROOT/item['path'])!=item['sha256']:raise ValueError('Garmin input changed')
    style=dest/'style'
    if not style.exists():
        shutil.copytree(ROOT/'garmin/style',style)
        for file in style.iterdir():
            if file.is_file():file.write_text(file.read_text().replace('name:ga','name:'+p.get('nativeLanguage','cy')).replace('OpenBareMap Ireland',p['name']).replace('Full Ireland',p['label']))
        typ=style/'OBM4831.txt';text=typ.read_text().replace('FID=4831','FID='+str(p['garminFamilyId']));typ.unlink();(style/('OBM'+str(p['garminFamilyId'])+'.txt')).write_text(text)
        lines=style/'lines';lines.write_text(lines.read_text().replace('admin_level=2 [','(admin_level=2 | admin_level=4) ['))
    if p.get('coverageBoundary'):
        typ=style/('OBM'+str(p['garminFamilyId'])+'.txt')
        if 'Type=0x10009' not in typ.read_text():
            typ.write_text(typ.read_text()+'\n[_line]\nType=0x10009\nString=National park boundary\nUseOrientation=N\nXpm="32 2 1 1"\n"a c #8c278b"\n"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"\n"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"\n[end]\n[_line]\nType=0x1000a\nString=25 km coverage limit\nUseOrientation=N\nXpm="32 1 2 1"\n"a c #444444"\n". c none"\n"aaaaaaaa........aaaaaaaa........"\n[end]\n')
            if p.get('coverageBoundaryLabel'):
                typ.write_text(typ.read_text().replace('25 km coverage limit',p['coverageBoundaryLabel']))
            lines=style/'lines';lines.write_text('obm:park_boundary=yes [0x10009 resolution 16]\nobm:coverage_boundary=yes [0x1000a resolution 16]\n'+lines.read_text())
        if has_route_overlay(p) and 'Type=0x1000d' not in typ.read_text():
            label = p.get('routeOverlayLabel', 'Camino Francés')
            typ.write_text(typ.read_text()+f'\n[_line]\nType=0x1000d\nString={label}\nUseOrientation=N\nXpm="32 2 1 1"\n"a c #743b83"\n"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"\n"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"\n[end]\n')
            lines=style/'lines';lines.write_text('obm:camino_route=yes [0x1000d resolution 18]\n'+lines.read_text())
    # Coast/background geometry must survive low-detail polygon size filtering.
    polygons=style/'polygons'
    rules=polygons.read_text().replace('obm:sea=yes [','obm:sea=yes { set mkgmap:skipSizeFilter=true } [').replace('natural=land [','natural=land { set mkgmap:skipSizeFilter=true } [')
    polygons.write_text(rules)
    if p.get('permanentIce'):
        add_permanent_ice_style(style, p['garminFamilyId'])
    # Dissolve overlapping source buffers into valid outer rings for Java readers.
    from region_coverage import polygon_union
    polygon=dest/'coverage.poly'
    if not polygon.exists():polygon_union(region,polygon)
    copyright_file=dest/'copyright.txt'
    copyright_text = (ROOT/'garmin/copyright.txt').read_text().replace('Ireland',p['label']).replace('Townlands','Inherited font and pattern assets')
    copyright_file.write_text(copyright_text.rstrip() + '\n')
    if p.get('terrainNotice'):copyright_file.write_text(copyright_file.read_text().replace('Terrain Tiles / Mapzen composite elevation; see distributed attribution',p['terrainNotice']))
    if p.get('permanentIceSourceNote'):
        copyright_file.write_text(copyright_file.read_text().rstrip()+'\n\n'+p['permanentIceSourceNote']+'\n')
    native_name=p.get('garminName',p['name'].replace('/','-'))
    options=['--max-jobs=2','--style-file='+str(style),'--family-id='+str(p['garminFamilyId']),'--product-id=1','--family-name='+native_name,'--series-name=OpenBareMap Garmin 2.0','--description='+native_name+' 2.0','--code-page=1252','--lower-case','--name-tag-list=name:en,name,name:'+p.get('nativeLanguage','cy'),'--levels=0:24,1:23,2:22,3:20,4:18,5:16','--gmapsupp','--transparent','--draw-priority=25','--add-pois-to-areas','--dem='+str(work/'hgt'),'--dem-poly='+str(polygon),'--dem-dists=3312,3312,13248,26512,53024,106048','--dem-interpolation=bilinear','--copyright-file='+str(copyright_file)]
    if p.get('coverageBoundary'):
        credit=p.get('boundaryAttribution','Fuente: Organismo Autónomo Parques Nacionales (MITECO/OAPN), CC BY 4.0')
        topic = 'Map coverage' if p.get('clipToCoverage') else 'National park boundary'
        if p.get('routeCorridor'):
            topic = p.get('routeOverlayLabel','Camino')+' route and coverage'
        copyright_file.write_text(copyright_file.read_text()+f'\n{topic}: {credit}. See boundary-source.json.\n')
    from garmin_render_coverage import generate as generate_render_coverage
    generate_render_coverage(region)
    config={'routing':False,'transparent':True,'drawPriority':25,'nativeLevels':[24,23,22,20,18,16],'hikingLineResolution':24,'hikingLineWidthPixels':4,'buildingResolution':24,'fineContourResolution':23,'closeDetailLineTypes':['path','track','farm-track','forest-track','walking-route','cycling-route','bridleway','cycleway','steps'],'regionalRenderMask':'render-coverage.lock.json','coverage':p['coverage'],'contourIntervalMetres':20,'familyId':p['garminFamilyId'],'tileStartId':p['garminTileStartId'],'compilerOptions':options,'garminPackageRevision':p.get('garminPackageRevision',p['mapVersion'])}
    validate_config(region,config)
    write(dest/'config.json',config);tools()
    if not (work/'prepared.json').exists():run([sys.executable,'garmin/prepare_inputs.py','--region',region],work/'prepare.log')
    footprint=json.loads((dest/'render-coverage.lock.json').read_text())
    if json.loads((work/'prepared.json').read_text()).get('renderFootprintSHA256')!=footprint['geometry']['sha256']:raise ValueError('Stale regional overlays; use a fresh OPENBAREMAP_BUILD_ROOT')
    if digest(work/'overlays.osm.gz')!=json.loads((work/'prepared.json').read_text())['overlay_sha256']:raise ValueError('Prepared overlay changed')
    if not (work/'combined.osm.pbf').exists():run([sys.executable,'garmin/merge_inputs.py','--region',region],work/'merge.log')
    merged=json.loads((work/'merge-record.json').read_text())
    if digest(work/'combined.osm.pbf')!=merged['combinedSHA256'] or digest(work/'overlays.osm.gz')!=merged['overlaySHA256'] or json.loads(region_path(region,'sources.lock.json').read_text())['osm']['sha256']!=merged['osmSHA256']:raise ValueError('Merged Garmin source changed')
    split=work/'split'
    if not split.exists():
        split.mkdir()
        command=[java_path(),'-Xmx6g','-jar',str(ROOT/'garmin/tools/splitter-r654/splitter.jar'),'--mapid='+str(p['garminTileStartId']),'--description='+native_name,'--max-nodes=1000000','--max-threads=2','--keep-complete=true','--output=pbf','--polygon-file='+str(polygon),'--output-dir='+str(split),*(['--ignore-osm-bounds=true'] if p.get('ignoreSourceHeaderBounds',p.get('clipSource')) else []),str(work/'combined.osm.pbf')]
        write(work/'splitter-record.json',{'command':command,'combinedSHA256':merged['combinedSHA256'],'coverageSHA256':digest(polygon),'ignoreSourceHeaderBounds':bool(p.get('ignoreSourceHeaderBounds',p.get('clipSource')))})
        run(command,work/'splitter.log')
    elif not (split/'template.args').exists():raise ValueError('Incomplete split stage')
    if p.get('clipSource') or p.get('garminCoverageBounds'):
        from garmin_split_coverage import validate_split
        write(work/'split-coverage-validation.json',validate_split(split/'areas.list',p))
        for name in ('splitter-record.json','split-coverage-validation.json'):
            shutil.copyfile(work/name,dest/name)
    # Cached split chunks retain their old source names after an identity change.
    # Assign output map IDs from the current reserved range, not template.args.
    source_tiles=sorted(split.glob('[0-9]*.osm.pbf'))
    if not source_tiles:raise ValueError('No split sources')
    compile_args=work/'compile-tiles.args'
    expected=write_tile_args(source_tiles,compile_args,region,native_name)
    compile_dir=work/'compile'
    if not compile_dir.exists():
        compile_dir.mkdir();command=[java_path(),'-Xmx6g','-jar',str(ROOT/'garmin/tools/mkgmap-r4924/mkgmap.jar'),'--output-dir='+str(compile_dir),*options,'-c',str(compile_args),str(style/('OBM'+str(p['garminFamilyId'])+'.txt'))]
        write(compile_dir/'build.json',{'status':'started','command':command,'osm':json.loads(region_path(region,'sources.lock.json').read_text())['osm'],'demPaddingLockSHA256':digest(dest/'dem-padding.lock.json'),'combinedSourceSHA256':merged['combinedSHA256'],'inputsLockSHA256':digest(lock),'style':{f.name:digest(f) for f in style.iterdir() if f.is_file()}})
        run(command,work/'compile.log')
        compiled=json.loads((compile_dir/'build.json').read_text());compiled.update(status='compiled; inspection pending',outputSHA256=digest(compile_dir/'gmapsupp.img'))
        write(compile_dir/'build.json',compiled)
    else:
        compiled=json.loads((compile_dir/'build.json').read_text())
        if compiled['status']!='compiled; inspection pending' or digest(compile_dir/'gmapsupp.img')!=compiled['outputSHA256']:raise ValueError('Existing Garmin compile is incomplete or changed')
        if compiled['combinedSourceSHA256']!=merged['combinedSHA256'] or compiled['style']!={f.name:digest(f) for f in style.iterdir() if f.is_file()} or '--transparent' not in compiled['command'] or '--draw-priority=25' not in compiled['command']:raise ValueError('Stale Garmin compile; use a fresh OPENBAREMAP_BUILD_ROOT')
    actual={p.stem for p in compile_dir.glob('[0-9]*.img')}
    if expected!=actual:raise ValueError('Garmin sections missing: '+str(sorted(expected-actual)))
    image=compile_dir/'gmapsupp.img'
    if not image.is_file() or not 0<image.stat().st_size<4*1024**3:raise ValueError('Missing image or exceeds FAT32 single-file limit')
    java=Path(java_path());javac=java.with_name('javac');jar=ROOT/'garmin/tools/mkgmap-r4924/mkgmap.jar'
    subprocess.run([str(javac),'-cp',str(jar),'-d',str(work),str(ROOT/'garmin/InspectMap.java'),str(ROOT/'garmin/CheckRegionalBackgrounds.java')],check=True)
    with (dest/'background-validation.txt').open('w') as out:subprocess.run([str(java),'-Xmx2g','-cp',str(work)+':'+str(jar),'CheckRegionalBackgrounds',region,str(image)],stdout=out,check=True)
    properties=[]
    if not p.get('requireBogFeatures',True):properties.append('-Dopenbaremap.requireBog=false')
    if not p.get('requireSummitFeatures',True):properties.append('-Dopenbaremap.requireSummits=false')
    if not p.get('requireIndexContours',True):properties.append('-Dopenbaremap.requireIndexContours=false')
    if p.get('inspectionNames') == []:properties.append('-Dopenbaremap.allowNoAnchors=true')
    command=[str(java),*properties,'-Xmx2g','-cp',str(work)+':'+str(jar),'InspectMap',str(compile_dir),*p.get('inspectionNames',['London','Cardiff','Newcastle upon Tyne','Plymouth','Carlisle'])]
    with (dest/'inspection.json').open('w') as out:subprocess.run(command,stdout=out,check=True)
    inspection = json.loads((dest/'inspection.json').read_text())
    if p.get('permanentIce'):
        polygons_by_type = inspection['polygonInstancesAtHighestDetail']
        for kind, count in ice_counts.items():
            if count and not polygons_by_type.get(PERMANENT_ICE[kind][3]):
                raise ValueError(f'No Garmin {kind} polygons survived compilation')
    # Inspect the prospective binary together with the other installed products.
    subprocess.run([str(javac),'-cp',str(jar),'-d',str(work),str(ROOT/'garmin/ValidateMapSet.java')],check=True)
    companions=[region_path(r,'garmin/dist')/profile(r).get('garminFilename','OpenBareMap-'+'-'.join(part.title() for part in r.split('-'))+'.img') for r in REGIONS if r!=region and region_path(r,'garmin/dist').is_dir()]
    companions=[f for f in [*companions,ROOT/'garmin/dist/OpenBareMap-My-Tracks.img'] if f.exists()]
    with (dest/'map-set-validation.txt').open('w') as out:subprocess.run([str(java),'-Djava.awt.headless=true',*(['-Dopenbaremap.scotland.tiles='+str(len(expected))] if region=='scotland' else []),'-Xmx2g','-cp',str(work)+':'+str(jar),'ValidateMapSet',*map(str,companions),str(image)],stdout=out,check=True)
    dist=dest/'dist';dist.mkdir(exist_ok=True);output=dist/p.get('garminFilename','OpenBareMap-England-Wales.img')
    if output.exists():raise FileExistsError(output)
    shutil.copyfile(image,output)
    if digest(output)!=digest(image):raise ValueError('Distribution copy mismatch')
    from build_distribution_instructions import garmin_instructions
    (dist/'INSTALL.txt').write_text(garmin_instructions(region,output.name))
    shutil.copyfile(copyright_file,dist/'ATTRIBUTION.txt')
    if p.get('coverageBoundary'):shutil.copyfile(region_path(region,'boundary-source.json'),dist/'boundary-source.json')
    for name in ('terrain-attribution.md','terrain-data-sources.md'):shutil.copyfile(terrain_file(region,name),dist/name)
    write(dest/'build-report.json',{'status':'compiled and structurally inspected; hardware rendering pending','familyId':p['garminFamilyId'],'garminPackageRevision':config['garminPackageRevision'],'routing':False,'output':{'path':str(output.relative_to(ROOT)),'bytes':output.stat().st_size,'sha256':digest(output)},'inspection':inspection})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--region',choices=REGIONS[1:],required=True);parser.add_argument('--geometry',type=Path);args=parser.parse_args();main(args.region,args.geometry)
