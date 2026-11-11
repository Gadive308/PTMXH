"""Source-bound local NLP experiment. Outputs are development candidates only."""
import json
import os
import subprocess
import time
import requests
from vnbizgraph.storage import ROOT,read_json,save_json,now,digest
from vnbizgraph.schema import RELATIONS
from bootstrap_local_nlp import FOLDER,MODEL

PROMPT="""Extract only direct business relationships explicitly asserted by this Wikipedia sentence.
Use verbatim names in the sentence, or the supplied article title only when the text clearly refers to that person/company.
For roles use person -> company, subsidiary -> parent, founder -> company, owner -> company. Use an empty array for unidentified endpoints, denials, intentions, and government or university roles.
Do not infer ownership from founding, trade, leadership, or relatives. Include no outside knowledge. Copy a supporting quote exactly from the sentence.
Allowed predicates: """
URL='http://127.0.0.1:18739'
SCHEMA={'type':'object','properties':{'edges':{'type':'array','maxItems':5,'items':{'type':'object','properties':{
    'source':{'type':'string'},'relation':{'type':'string','enum':list(RELATIONS)},'target':{'type':'string'},'quote':{'type':'string'}},
    'required':['source','relation','target','quote'],'additionalProperties':False}}},'required':['edges'],'additionalProperties':False}

def main():
    data=read_json(ROOT/'results/coverage_trial/sentence_diagnostic.json')
    out=ROOT/'results/coverage_trial/local_model_probe.json'
    setup=read_json(FOLDER/'versions.json')
    result={'started_at':now(),'configuration':setup,'temperature':0,'seed':114,'schema':SCHEMA,'system_prompt':PROMPT+', '.join(RELATIONS),
            'independent':False,'accepted_into_graph':False,'items':[]}
    server=next(FOLDER.rglob('llama-server.exe'))
    args=[str(server),'-m',str(FOLDER/MODEL),'--host','127.0.0.1','--port','18739','-ngl','99','-c','4096','-np','1']
    with (FOLDER/'server.log').open('ab') as log:
        proc=subprocess.Popen(args,cwd=server.parent,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        try:
            for _ in range(120):
                if proc.poll() is not None:raise RuntimeError('Local model failed to start; see server.log')
                try:
                    if requests.get(URL+'/health',timeout=2).ok:break
                except requests.RequestException:pass
                time.sleep(1)
            else:raise TimeoutError('Local model did not become ready')
            for row in data['items']:
                payload=json.dumps(row,ensure_ascii=False)
                response=requests.post(URL+'/v1/chat/completions',json={'messages':[{'role':'system','content':result['system_prompt']},{'role':'user','content':payload}],
                    'temperature':0,'seed':114,'max_tokens':650,'response_format':{'type':'json_schema','json_schema':{'name':'extraction','schema':SCHEMA}}},timeout=180)
                response.raise_for_status()
                raw=response.json()['choices'][0]['message']['content']
                try:edges=json.loads(raw)['edges']
                except (ValueError,KeyError):edges=[]
                bound=[e for e in edges if e['source']!=e['target'] and e['quote'] and e['quote'] in row['text'] and all(e[k] and (e[k] in row['text'] or e[k]==row['page']) for k in ('source','target'))]
                result['items'].append({'source_input':row,'input_sha256':digest(payload),'raw_response':raw,'source_bound_candidates':bound})
                save_json(out,result)
                print(len(result['items']),len(bound),flush=True)
            result['completed_at']=now();save_json(out,result)
        finally:
            proc.terminate();proc.wait(timeout=30)

if __name__=='__main__':main()
