"""Check portable archives, hashes, exact source files and dataset contents."""
import hashlib
import json
import zipfile
from vnbizgraph.storage import ROOT,read_json,save_json,now,digest

def main():
    folder=ROOT/'release';manifest=read_json(folder/'manifest.json');checks=[]
    for record in manifest['files']:
        path=folder/record['file'];hasher=hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''):hasher.update(block)
        assert hasher.hexdigest()==record['sha256'], 'Archive SHA256 mismatch'
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None, 'Archive CRC failure'
            assert len(archive.namelist())==record['members'], 'Archive member count mismatch'
        checks.append({'file':record['file'],'sha256_verified':True,'crc_verified':True,'members':record['members']})
    with zipfile.ZipFile(folder/'source-and-results.zip') as archive:
        run=json.loads(archive.read('results/extraction_run.json'))
        for name,expected in run['source_sha256'].items():
            assert hashlib.sha256(archive.read(name)).hexdigest()==expected, 'Packaged extraction source differs: '+name
    with zipfile.ZipFile(folder/'wikipedia-data.zip') as archive:
        inputs=json.loads(archive.read('data/processed/input_snapshot.json'))
        names=set(archive.namelist())
        for p in inputs['pages']+inputs.get('historical',[]):
            assert f'data/raw_revisions/{p["language"]}/{p["page_id"]}-{p["revision_id"]}.json' in names, 'Missing replay revision'
        data=[[json.loads(line) for line in archive.read(f'data/processed/{name}.jsonl').decode('utf-8').splitlines() if line.strip()] for name in ('nodes','edges','evidence')]
        fingerprint=digest(json.dumps(data,sort_keys=True,ensure_ascii=False))
        assert fingerprint==manifest['neo4j']['snapshot'], 'Packaged graph differs from imported graph'
        assert len(data[0])==manifest['metrics']['accepted_nodes'] and len(data[1])==manifest['metrics']['accepted_edges']
    result={'checked_at':now(),'passed':True,'archives':checks,'snapshot':fingerprint,'replay_revisions_present':len(inputs['pages'])+len(inputs.get('historical',[])),
            'packaged_source_matches_extraction':True,'packaged_graph_matches_neo4j':True}
    save_json(folder/'package_verification.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
