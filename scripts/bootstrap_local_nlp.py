"""Prepare the optional local development experiment, using pinned official files."""
import hashlib
import zipfile
import requests
from vnbizgraph.storage import ROOT,save_json

BUILD='b12282'
REV='7dabda4d13d513e3e842b20f0d435c732f172cbe'
MODEL='qwen2.5-3b-instruct-q4_k_m.gguf'
MODEL_HASH='626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d'
FOLDER=ROOT/'.runtime/local-nlp'

def download(url,path,sha):
    if path.exists() and hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==sha:return
    temp=path.with_suffix('.part')
    with requests.get(url,stream=True,timeout=(20,120)) as response:
        response.raise_for_status()
        digest=hashlib.sha256()
        with temp.open('wb') as output:
            for block in response.iter_content(2**20):output.write(block);digest.update(block)
    if digest.hexdigest()!=sha:raise ValueError('Downloaded file checksum differs: '+path.name)
    temp.replace(path)

def main():
    FOLDER.mkdir(exist_ok=True,parents=True)
    r=requests.get('https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/'+BUILD,timeout=30)
    r.raise_for_status()
    name=f'llama-{BUILD}-bin-win-vulkan-x64.zip'
    asset=next(a for a in r.json()['assets'] if a['name']==name)
    sha=asset['digest'].split(':')[1]
    download(asset['browser_download_url'],FOLDER/name,sha)
    with zipfile.ZipFile(FOLDER/name) as z:
        for item in z.namelist():
            if not (FOLDER/item).resolve().is_relative_to(FOLDER.resolve()):raise ValueError('Archive path escapes runtime')
        z.extractall(FOLDER)
    print('Verified runtime; downloading pinned model.',flush=True)
    url=f'https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/{REV}/{MODEL}'
    download(url,FOLDER/MODEL,MODEL_HASH)
    save_json(FOLDER/'versions.json',dict(build=BUILD,binary_sha256=sha,model=MODEL,revision=REV,model_sha256=MODEL_HASH))
    print('Verified local model.',flush=True)

if __name__=='__main__':main()
