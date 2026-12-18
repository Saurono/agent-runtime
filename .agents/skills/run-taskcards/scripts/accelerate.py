"""Optional, fixed-hash Windows accelerator. Nonstandard line endings use Python."""
import ctypes, hashlib, sys, os, platform, functools
from pathlib import Path

DIGEST="4ba72f0e6e9c4230a348c4ade4d1810ae6f0afe71774a80029bf06d5248789fd"

@functools.lru_cache(maxsize=1)
def kernel():
    if sys.platform!="win32" or platform.machine().lower() not in ("amd64","x86_64") or os.getenv("AR_PURE_PYTHON")=="1":
        return None
    try:
        lib=Path(__file__).resolve().parent.parent/"native"/"ar_lines.dll"
        if not lib.is_file() or lib.is_symlink() or hashlib.sha256(lib.read_bytes()).hexdigest()!=DIGEST:
            return None
        call=ctypes.CDLL(str(lib)).ar_select_v1
        size=ctypes.c_size_t
        call.argtypes=[ctypes.c_char_p,size,ctypes.c_char_p,size,size,ctypes.POINTER(size),size]
        call.restype=size
        return call
    except (OSError,AttributeError):
        return None

def select(data,text,match,offset,limit,width):
    if len(data)<65536 or not text.isascii() or not match.isascii() or len(match)>128:
        return None
    # Sparse newlines favour the C-level split/find path in CPython.
    if data.count(b"\n",0,65536)<256:
        return None
    func=kernel()
    if not func or any(x in data for x in (b"\v",b"\f",b"\x1c",b"\x1d",b"\x1e")):
        return None
    if b"\r" in data and data.count(b"\r")!=data.count(b"\r\n"):
        return None
    data=data.removeprefix(b"\xef\xbb\xbf")
    needle=match.encode("ascii")
    buf=(ctypes.c_size_t*(4*limit))()
    count=func(data,len(data),needle,len(needle),min(offset,len(data)+1),buf,limit)
    hits=[]; clipped=0
    for i in range(min(limit,max(0,count-offset))):
        line,pos,n,col=buf[i*4:i*4+4]
        start=max(0,col-width//3) if n>width else 0
        piece=text[pos+start:pos+min(start+width,n)]
        hits.append([line,start+1,n,piece])
        clipped+=int(n>width)
    return count,hits,clipped
