#!/usr/bin/env python3
"""Export complete selected editions as static PMTiles browser previews."""
import argparse,hashlib,json,shutil,sqlite3,sys,tarfile,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from regions import terrain_html,ROOT,active_map,profile,region_style,basemap_attribution,REGIONS
from pmtiles.convert import mbtiles_to_pmtiles
from pmtiles.reader import Reader,MmapSource
from package_resources import build_capped_coast, copy_regional_fonts
from package_preview_ui import package_ui

def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def build(output,origin,regions=None,cached_preview=None):
 # Reuse a verified release's protocol library and licence for offline exports.
 if cached_preview is not None:
  cached_preview=Path(cached_preview)
  cached=json.loads((cached_preview/'manifest.json').read_text())
  if cached.get('pmtilesJS')!='4.5.0' or digest(cached_preview/'assets/pmtiles.js')!=cached.get('librarySHA256'):
   raise ValueError('Cached PMTiles library version or checksum differs from its release manifest')
  if not (cached_preview/'assets/PMTiles-LICENSE.txt').is_file():raise ValueError('Cached PMTiles licence is missing')
 regions=regions or [item['id'] for item in json.loads((ROOT/'config/preview-regions.json').read_text())]
 if output.exists():raise FileExistsError(output)
 output.mkdir(parents=True);assets=output/'assets';assets.mkdir();maps=output/'data';maps.mkdir()
 for folder in ['fonts','sprites']:shutil.copytree(ROOT/'viewer'/folder,assets/folder)
 for region in regions:copy_regional_fonts(region,assets/'fonts')
 for file in ['maplibre-gl.js','maplibre-gl.css','LICENSE.txt']:shutil.copyfile(ROOT/'viewer/vendor'/file,assets/file)
 (assets/'terrain-attribution.html').write_text(terrain_html(regions))
 shutil.copyfile(ROOT/'viewer/townlands.geojson',assets/'townlands.geojson')
 if cached_preview is not None:
  for name in ['pmtiles.js','PMTiles-LICENSE.txt']:shutil.copyfile(cached_preview/'assets'/name,assets/name)
 else:
  package=output/'pmtiles.tgz';urllib.request.urlretrieve('https://registry.npmjs.org/pmtiles/-/pmtiles-4.5.0.tgz',package)
  with tarfile.open(package) as archive:
   for member in archive.getmembers():
    if member.name=='package/dist/pmtiles.js':(assets/'pmtiles.js').write_bytes(archive.extractfile(member).read())
  if not (assets/'pmtiles.js').is_file():raise ValueError('Missing browser protocol library')
  package.unlink()
  urllib.request.urlretrieve('https://raw.githubusercontent.com/protomaps/PMTiles/main/LICENSE',assets/'PMTiles-LICENSE.txt')
 package_ui(output,regions)
 jobs=[];records={}
 for region in regions:
  p=profile(region);active=active_map(region);directory=output/region;directory.mkdir(exist_ok=True);(maps/region).mkdir();records[region]={}
  style=region_style(region)
  for name,item in active['datasets'].items():
   source=ROOT/item['path']
   if digest(source)!=item['sha256']:raise ValueError('Selected input changed: '+str(source))
   target=maps/region/(name+'.pmtiles');jobs.append((region,name,source,target,item['sha256']))
  coast=output/('coast-'+region+'.mbtiles')
  build_capped_coast(ROOT/active['datasets']['topography']['path'],coast)
  jobs.append((region,'coast',coast,maps/region/'coast.pmtiles',digest(coast)))
  for source_name,source in style['sources'].items():
   if source['type']=='vector' or source['type']=='raster':
    name='grid' if source_name==p['gridSource'] else source_name
    source.pop('tiles',None);source['url']='pmtiles://'+origin.rstrip('/')+'/data/'+region+'/'+name+'.pmtiles'
   elif source_name=='townlands':source['data']=origin.rstrip('/')+'/assets/townlands.geojson'
  style['sources']['basemap']['attribution']=basemap_attribution(p)
  style['sources']['hillshade']['attribution']=p.get('terrainAttribution','Terrain Tiles / Mapzen · Copernicus EU-DEM · USGS · NOAA')+' · <a href="'+origin.rstrip('/')+'/assets/terrain-attribution.html">Terrain attribution</a>'
  style['sources'][p['gridSource']]['attribution']=p['gridName']+' ('+p['gridCRS']+')'
  style['glyphs']=origin.rstrip('/')+'/assets/fonts/{fontstack}/{range}.pbf';style['sprite']=origin.rstrip('/')+'/assets/sprites/outdoors'
  write(directory/'style.json',style)
 def convert(job):
  region,name,source,target,sha=job;print('Converting',region,name,flush=True)
  mbtiles_to_pmtiles(str(source),str(target),None)
  with target.open('rb') as f:
   reader=Reader(MmapSource(f));header=reader.header()
  with sqlite3.connect(source) as db:count=db.execute('SELECT COUNT(*) FROM tiles').fetchone()[0]
  if header['addressed_tiles_count']!=count:raise ValueError('Tile count changed')
  return region,name,{'sourceSHA256':sha,'bytes':target.stat().st_size,'sha256':digest(target),'tiles':count}
 with ThreadPoolExecutor(max_workers=2) as pool:
  for region,name,record in pool.map(convert,jobs):records[region][name]=record
 for region in regions:(output/('coast-'+region+'.mbtiles')).unlink()
 write(output/'manifest.json',{'regions':records,'pmtilesPython':'3.8.1','pmtilesJS':'4.5.0','librarySHA256':digest(assets/'pmtiles.js'),'dataOrigin':origin,'scope':'Complete selected map tiles; no regional or zoom sampling.'})
 print('Complete previews exported:',', '.join(regions),output,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--origin',required=True);p.add_argument('--regions',nargs='+',choices=list(REGIONS));p.add_argument('--cached-preview',type=Path,help='Reuse manifest-verified PMTiles 4.5.0 assets from an existing preview');args=p.parse_args();build(args.output.resolve(),args.origin,args.regions,args.cached_preview)
