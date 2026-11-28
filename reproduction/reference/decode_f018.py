"""Unmodified decoding routines from the independent F018 decoder."""
import hashlib
import lzma
import mmap
import struct
from pathlib import Path

CHUNK = 1024 * 1024
LIMIT = 1_000_000_000
MAGIC = b"H18X"
FORMAT = "<4sBBBBQ32s"
HEADER = struct.calcsize(FORMAT)


class BadStream(Exception): pass


def need(ok,why):
    if not ok: raise BadStream(why)


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(CHUNK),b''): h.update(b)
    return h.hexdigest()


class Cursor:
    LABELS={b'title':1,b'id':2,b'timestamp':3,b'text':4}
    def __init__(self):
        self.inside=False;self.context=0;self.phase=0;self.word=bytearray()
    def channel(self):return 5 if self.inside else self.context
    def advance(self,b):
        if not self.inside:
            if b==60:self.inside=True;self.phase=0;self.word.clear()
            return
        if self.phase!=2:
            if self.phase==0 and b not in (9,10,11,12,13,32):self.phase=1
            if self.phase==1:
                if (65<=b<=90 or 97<=b<=122 or 48<=b<=57 or b in (45,58,95)):
                    if len(self.word)>=9:self.phase=2;self.word.clear()
                    else:self.word.append(b+32 if 65<=b<=90 else b)
                else:self.phase=2
        if b==62:
            self.context=self.LABELS.get(bytes(self.word),0)
            self.inside=False


def header(path):
    path=Path(path)
    need(path.is_file() and not path.is_symlink(),'ARCHIVE_MISSING_OR_SYMLINK')
    with path.open('rb') as src:
        need(path.stat().st_size>=HEADER+6*16,'HEADER_TRUNCATED')
        magic,version,mode,backend,n,total,expected=struct.unpack(FORMAT,src.read(HEADER))
        need((magic,version,mode,backend,n)==(MAGIC,1,2,3,6),'FORMAT_ID')
        need(0<total<=LIMIT,'SOURCE_SIZE')
        sizes=[struct.unpack('<QQ',src.read(16)) for _ in range(6)]
    need(sum(raw for raw,comp in sizes)==total,'RAW_LENGTH_SUM')
    need(all(0<=raw<=total and 32<=comp<=LIMIT for raw,comp in sizes),'CHANNEL_LENGTH_BOUNDS')
    need(HEADER+6*16+sum(comp for raw,comp in sizes)==path.stat().st_size,'PACKED_LENGTH_SUM')
    return total,expected,sizes


def unpack_stream(path, dest, n):
    count=0
    with lzma.open(path,'rb') as src,dest.open('xb') as dst:
        for b in iter(lambda:src.read(CHUNK),b''):
            count+=len(b)
            need(count<=n,'DECOMPRESS_EXCEEDS_CHANNEL_LENGTH')
            dst.write(b)
    need(count==n,'DECOMPRESS_UNDERRUN')


def merge(channels,dest,total,expected):
    need(not dest.exists() and not dest.is_symlink(),'DEST_EXISTS')
    handles=[];views=[]
    try:
        for p in channels:
            f=p.open('rb');handles.append(f)
            views.append(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) if p.stat().st_size else b'')
        cursor=Cursor();used=[0]*6;buf=bytearray()
        with dest.open('xb') as out:
            for i in range(total):
                ch=cursor.channel();pos=used[ch]
                need(pos<len(views[ch]),'CHANNEL_UNDERFLOW')
                b=views[ch][pos];used[ch]+=1
                buf.append(b);cursor.advance(b)
                if len(buf)==CHUNK:
                    out.write(buf);buf.clear()
                if (i+1)%(128*1024*1024)==0:
                    print('F018_DECODE_PROGRESS_BYTES='+str(i+1),flush=True)
            if buf:out.write(buf)
        need(used==[len(x) for x in views],'CHANNEL_TRAILING_DATA')
    finally:
        for view in views:
            if hasattr(view,'close'):view.close()
        for f in handles:f.close()
    need(dest.stat().st_size==total,'DECODE_SIZE')
    got=digest(dest)
    need(got==expected.hex(),'DECODE_SHA256')
    return got


def decode_sem(archive,dest,workdir):
    archive=Path(archive);dest=Path(dest);workdir=Path(workdir)
    need(workdir.is_dir() and not workdir.is_symlink(),'WORKDIR_INVALID')
    total,expected,sizes=header(archive)
    paths=[]
    with archive.open('rb') as src:
        src.seek(HEADER+6*16)
        for i,(raw,compressed) in enumerate(sizes):
            packed=workdir/f'pack{i}.xz';plain=workdir/f'plain{i}.raw'
            need(not packed.exists() and not plain.exists(),'WORK_OUTPUT_EXISTS')
            with packed.open('xb') as out:
                left=compressed
                while left:
                    b=src.read(min(CHUNK,left));need(bool(b),'COMPRESSED_TRUNCATED')
                    out.write(b);left-=len(b)
            unpack_stream(packed,plain,raw)
            packed.unlink()
            paths.append(plain)
            print('F018_DECODE_CHANNEL='+str(i)+' RAW_BYTES='+str(raw),flush=True)
    d=merge(paths,dest,total,expected)
    return {'method':'sem_xz_9e','archive_bytes':archive.stat().st_size,'decoded_bytes':total,'decoded_sha256':d,'exact':True}


def decode_raw(archive,dest,total,expected):
    archive=Path(archive);dest=Path(dest)
    need(archive.is_file() and not archive.is_symlink() and not dest.exists(),'NATIVE_PATH')
    count=0;h=hashlib.sha256()
    with lzma.open(archive,'rb') as src,dest.open('xb') as out:
        for b in iter(lambda:src.read(CHUNK),b''):
            count+=len(b);need(count<=total,'NATIVE_OVERSIZE')
            out.write(b);h.update(b)
    need(count==total and h.hexdigest()==expected,'NATIVE_SHA_OR_LENGTH')
    return {'method':'raw_xz_9e','archive_bytes':archive.stat().st_size,'decoded_bytes':count,'decoded_sha256':h.hexdigest(),'exact':True}
