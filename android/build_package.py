#!/usr/bin/env python3
"""Package the current shared map resources for offline MapLibre Android use."""
from pathlib import Path
import argparse,hashlib,json,shutil,sqlite3,sys,zipfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from package_resources import build_capped_coast, copy_map_file, copy_regional_fonts
from regions import REGIONS,terrain_file,apply_terrain_notice,profile, active_map, region_style, provenance_files, region_path, basemap_attribution, coverage_notice

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def assemble(output, region='ireland'):
    edition=profile(region)
    if output.exists():raise FileExistsError(output)
    output.mkdir(parents=True);package=output/'OpenBareMap';package.mkdir();(package/'maps').mkdir()
    active=active_map(region);files={};databases={}
    for name,item in active['datasets'].items():
        src=ROOT/item['path'];relative=f'maps/{name}.mbtiles'
        if sha(src)!=item['sha256']:raise ValueError('Selected map changed: '+name)
        dst=package/relative;copy_map_file(src,dst)
        if sha(dst)!=item['sha256']:raise ValueError('Copied map differs: '+name)
        files[edition['gridSource'] if name=='grid' else name]=relative
        databases[name]={'path':relative,'sha256':sha(dst)}
    build_capped_coast(package/'maps/topography.mbtiles',package/'maps/coast.mbtiles');files['coast']='maps/coast.mbtiles';databases['coast']={'path':'maps/coast.mbtiles','sha256':sha(package/'maps/coast.mbtiles'),'derivedFrom':active['datasets']['topography']['sha256']}
    for src,target in [('viewer/fonts','fonts'),('viewer/sprites','sprites'),('app-legend' if region=='ireland' else 'regions/'+region+'/legend','legend')]:shutil.copytree(ROOT/src,package/target)
    copy_regional_fonts(region, package/'fonts')
    if edition['townlands']:shutil.copyfile(ROOT/'viewer/townlands.geojson',package/'townlands.geojson')
    shutil.copyfile(terrain_file(region,'terrain-attribution.html'),package/'terrain-attribution.html')
    (package/'provenance').mkdir()
    for source in provenance_files(region):
        shutil.copyfile(source,package/'provenance'/source.name)
    shutil.copyfile(ROOT/'regions'/region/'region.json',package/'provenance/region.json')
    for name in ['terrain-attribution.md','terrain-data-sources.md']:shutil.copyfile(terrain_file(region,name),package/'provenance'/name)
    style=region_style(region)
    for name,path in files.items():
        source=style['sources'][name];source.pop('tiles',None);source['url']='mbtiles://{package}/'+path
    if edition['townlands']:style['sources']['townlands']['data']='{package}/townlands.geojson'
    style['glyphs']='{package}/fonts/{fontstack}/{range}.pbf';style['sprite']='{package}/sprites/outdoors'
    style['sources']['basemap']['attribution']=basemap_attribution(edition)
    style['sources']['hillshade']['attribution']=edition.get('terrainAttribution','Terrain Tiles / Mapzen · Copernicus EU-DEM · USGS · NOAA')
    write(package/'style.json',style)
    write(package/'manifest.json',{'packageFormat':'openbaremap-android-resources-v1','mapVersion':active.get('mapVersion','2.0.0'),'region':region,'displayName':edition['label'],'bounds':edition['bounds'],'coverage':edition.get('coverage',edition['label']),'storageRevision':active.get('storageRevision','original'),'styleRevision':active.get('styleRevision','shared'),'regionStyleSHA256':sha(region_path(region,'style.json')) if region!='ireland' else sha(ROOT/'style/openbaremap.json'),'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'sourceStyleSHA256':sha(ROOT/'style/openbaremap.json'),'renderer':'MapLibre Native Android','sourceFiles':files,'databases':databases,'contourIntervalMetres':active.get('contourIntervalMetres',10),'osmSnapshot':json.loads(region_path(region,'sources.lock.json').read_text())['osm']['snapshot_date'],'inheritedAssets':('Pinned OpenBareMap 1.1 townland points, fixed grid, glyphs and original patterns.' if edition['townlands'] else f"Pinned font glyphs and original patterns; generated {edition['gridName']} ({edition['gridCRS']})."),'requiresRuntimePathResolution':True})
    (package/'ATTRIBUTION.txt').write_text('OpenBareMap\n\n© OpenStreetMap contributors. OSM-derived databases: ODbL 1.0.\nhttps://www.openstreetmap.org/copyright\nhttps://opendatacommons.org/licenses/odbl/1-0/\n\nElevation: Terrain Tiles / Mapzen composite, including Copernicus EU-DEM, USGS and NOAA. See terrain-attribution.html and provenance/terrain-data-sources.md. Not claimed to use pure SRTM.\n\nOpen Sans glyphs: Apache License 2.0, see fonts/LICENSE-APACHE-2.0.txt.\nCustom style and pattern assets: OpenBareMap.\nTownlands and Irish Grid inherited from OpenBareMap 1.1; see provenance.\n\nMake full attribution accessible in the host app.\n')
    if not edition['townlands']:
        notice=package/'ATTRIBUTION.txt'
        notice.write_text(notice.read_text().replace('Townland label points and fixed Irish Grid are inherited from OpenBareMap 1.1; source dates/generation recipes are not newly asserted.', f"{edition['gridName']} generated using {edition['gridCRS']}; font glyphs and original patterns inherited from OpenBareMap 1.1.").replace('Townlands and Irish Grid inherited from OpenBareMap 1.1; see provenance.', f"{edition['gridName']} generated using {edition['gridCRS']}; see provenance."))
    if edition.get('coverageBoundary'):
        notice=package/'ATTRIBUTION.txt'
        notice.write_text(notice.read_text()+'\n'+coverage_notice(edition)+'\n')
    if edition.get('nationalTrails'):
        notice=package/'ATTRIBUTION.txt'
        notice.write_text(notice.read_text()+'\nNational Trails / Ways: Sport Ireland Long Distance Waymarked Ways, licensed CC BY 4.0; Northern Ireland Waymarked Ways from OpenStreetMap contributors, ODbL 1.0. See provenance/national-trails-sources.json.\n')
    apply_terrain_notice(package,region)
    resources=sorted(p for p in package.rglob('*') if p.is_file())
    (package/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(package).as_posix()+'\n' for p in resources))
    validation={'files':len(resources)+1,'databases':{},'androidDeviceRenderingTested':False}
    for name,path in files.items():
        db=sqlite3.connect((package/path).as_uri()+'?mode=ro',uri=True);integrity=db.execute('PRAGMA integrity_check').fetchone()[0];assert integrity=='ok';validation['databases'][name]={'integrity':integrity,'zooms':list(db.execute('SELECT MIN(zoom_level),MAX(zoom_level) FROM tiles').fetchone())};db.close()
    archive=export_zip(output)
    validation['zip']={'name':archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive)};write(output/'validation.json',validation);print(json.dumps(validation,indent=2))
def export_zip(output):
    package=output/'OpenBareMap'
    for line in (package/'SHA256SUMS.txt').read_text().splitlines():
        digest,name=line.split('  ',1)
        path=(package/name).resolve()
        if not path.is_relative_to(package.resolve()) or sha(path)!=digest:raise ValueError('Package checksum mismatch: '+name)
    archive=output/'OpenBareMap-Android.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for p in sorted(package.rglob('*')):
            if p.is_file():
                entry=zipfile.ZipInfo(p.relative_to(package).as_posix(),date_time=(2026,10,26,0,0,0));entry.external_attr=0o100644<<16;z.writestr(entry,b'') if p.stat().st_size==0 else None
                if p.stat().st_size:
                    with p.open('rb') as src,z.open(entry,'w',force_zip64=p.stat().st_size>=2**31) as dst:shutil.copyfileobj(src,dst,1024*1024)
    return archive
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);p.add_argument('--region',choices=REGIONS,default='ireland');p.add_argument('--zip-only',action='store_true',help='Export ZIP from the existing checksum-verified package');args=p.parse_args();output=(args.output or (ROOT/'android/package' if args.region=='ireland' else ROOT/'regions'/args.region/'android')).resolve();print(export_zip(output)) if args.zip_only else assemble(output,args.region)
