"""Launch the local page with a one-use, 45 second browser ticket."""
import webbrowser
import httpx
from app.session import KEY

def link():
    base='http://127.0.0.1:8765'
    with httpx.Client(base_url=base,trust_env=False,timeout=5) as client:
        r=client.post('/v1/ticket',headers={'Authorization':'Bearer '+KEY.read_text()})
        r.raise_for_status()
        return base+'/#'+r.json()['ticket']

if __name__=='__main__':
    webbrowser.open(link())
