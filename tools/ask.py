"""Local client. Keep the ephemeral browser-session key out of shell history."""
import re
import sys
import json
import httpx

def ask(question):
    with httpx.Client(base_url='http://127.0.0.1:8765',trust_env=False,timeout=60) as client:
        page=client.get('/')
        page.raise_for_status()
        key=re.search(r'data-session="([A-Za-z0-9_-]+)"',page.text)[1]
        response=client.post('/v1/ask',json={'question':question},headers={'Authorization':'Bearer '+key})
        response.raise_for_status()
        return response.json()

if __name__=='__main__':
    print(json.dumps(ask(' '.join(sys.argv[1:])),ensure_ascii=False,indent=2))
