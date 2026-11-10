"""Download an isolated Neo4j runtime from official software distributors."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import zipfile
import requests

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'.runtime'
VERSION='5.26.33'

def download(url,path):
    if path.exists(): return
    tmp=path.with_suffix('.part')
    with requests.get(url,stream=True,timeout=(20,180)) as r:
        r.raise_for_status()
        with tmp.open('wb') as f:
            for block in r.iter_content(1024*1024): f.write(block)
    tmp.replace(path)
    print(f'downloaded {path.name}: {path.stat().st_size} bytes',flush=True)

def unpack(archive):
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            target=(RUNTIME/member.filename).resolve()
            if not target.is_relative_to(RUNTIME.resolve()): raise ValueError('Unsafe zip entry')
        z.extractall(RUNTIME)

def main():
    RUNTIME.mkdir(exist_ok=True)
    manifest_path=RUNTIME/'downloads.json'
    frozen=ROOT/'results/runtime_downloads.json'
    manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else (json.loads(frozen.read_text()) if frozen.exists() else {})
    if 'java' not in manifest:
        response=requests.get('https://api.adoptium.net/v3/assets/latest/21/hotspot',params={'architecture':'x64','image_type':'jre','os':'windows'},timeout=60)
        response.raise_for_status()
        package=response.json()[0]['binary']['package']
        manifest['java']={k:package[k] for k in ('link','checksum','name')}
    java_zip=RUNTIME/manifest['java']['name']
    download(manifest['java']['link'],java_zip)
    if hashlib.sha256(java_zip.read_bytes()).hexdigest()!=manifest['java']['checksum']: raise RuntimeError('Java checksum mismatch')
    if not list(RUNTIME.glob('jdk*/bin/java.exe')): unpack(java_zip)
    url=f'https://dist.neo4j.org/neo4j-community-{VERSION}-windows.zip'
    neo_zip=RUNTIME/f'neo4j-{VERSION}.zip'
    download(url,neo_zip)
    manifest['neo4j']={'version':VERSION,'url':url,'sha256':hashlib.sha256(neo_zip.read_bytes()).hexdigest()}
    manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    frozen.parent.mkdir(exist_ok=True)
    frozen.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    home=RUNTIME/f'neo4j-community-{VERSION}'
    if not home.exists(): unpack(neo_zip)
    java=next(RUNTIME.glob('jdk*/bin/java.exe'))
    config='''server.default_listen_address=127.0.0.1
server.bolt.enabled=true
server.bolt.listen_address=127.0.0.1:17687
server.bolt.advertised_address=127.0.0.1:17687
server.http.enabled=true
server.http.listen_address=127.0.0.1:17474
server.http.advertised_address=127.0.0.1:17474
server.https.enabled=false
dbms.security.auth_enabled=false
server.memory.heap.initial_size=256m
server.memory.heap.max_size=768m
server.memory.pagecache.size=256m
dbms.usage_report.enabled=false
'''
    (home/'conf/neo4j.conf').write_text(config,encoding='utf-8')
    try:
        with socket.create_connection(('127.0.0.1',17687),timeout=2):
            print('Bolt port already listening; importer will verify database.',flush=True); return
    except OSError: pass
    output=(RUNTIME/'neo4j-console.log').open('ab')
    args=[str(java),'-Xms256m','-Xmx768m','-XX:+UseG1GC','-XX:+ExitOnOutOfMemoryError',
          '--add-opens=java.base/java.nio=ALL-UNNAMED','--add-opens=java.base/java.io=ALL-UNNAMED',
          '--add-opens=java.base/sun.nio.ch=ALL-UNNAMED','-cp',str(home/'lib/*'),
          'org.neo4j.server.CommunityEntryPoint',f'--home-dir={home}',f'--config-dir={home / "conf"}']
    process=subprocess.Popen(args,cwd=home,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    (RUNTIME/'neo4j.pid').write_text(str(process.pid))
    for attempt in range(60):
        if process.poll() is not None: raise RuntimeError((RUNTIME/'neo4j-console.log').read_text(errors='replace')[-8000:])
        try:
            with socket.create_connection(('127.0.0.1',17687),timeout=1):
                print(f'Neo4j started: PID {process.pid}, bolt://127.0.0.1:17687, http://127.0.0.1:17474',flush=True); return
        except OSError: time.sleep(1)
    raise TimeoutError('Neo4j startup timed out; inspect .runtime/neo4j-console.log')

if __name__=='__main__': main()
