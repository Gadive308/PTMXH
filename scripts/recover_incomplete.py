"""Recover legacy batches that crashed before page/alias persistence."""
from vnbizgraph.collect import WikiClient
from vnbizgraph.storage import ROOT,read_json,save_json,now

def main():
    client=WikiClient();recovered=[]
    for path in sorted((ROOT/'data/manifests/requests').glob('*.json')):
        record=read_json(path)
        alias=ROOT/'data/raw'/record['language']/('aliases-'+path.stem.split('-',1)[1]+'.json')
        complete=bool(record.get('completed_at')) if record.get('manifest_version')==2 else alias.exists()
        if complete:continue
        print('Recovering',path.name,flush=True)
        count=client.fetch(record['language'],record['requested_titles'])
        recovered.append({'manifest':path.relative_to(ROOT).as_posix(),'stored_pages':count,'request_titles':len(record['requested_titles'])})
    save_json(ROOT/'results/request_recovery_completed.json',{'completed_at':now(),'recovered_batches':recovered,'note':'Cached API responses are reused; invalid page records are logged and skipped, valid pages are retained.'})
    print(recovered,flush=True)

if __name__=='__main__':main()
