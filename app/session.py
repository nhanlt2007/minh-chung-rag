"""Owner-only control file. Keep it outside the web root and git."""
import os
import secrets
import stat
import tempfile
from pathlib import Path

KEY = Path(__file__).resolve().parents[1]/'.runtime'/'control'

def issue(path):
    folder=path.parent
    folder.mkdir(mode=0o700, exist_ok=True)
    st=folder.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode & 0o077:
        raise PermissionError('Session directory must belong to the user with mode 0700.')
    value=secrets.token_urlsafe(32)
    with tempfile.NamedTemporaryFile(dir=folder,mode='w',delete=False) as f:
        f.write(value)
    os.replace(f.name,path)
    return value
