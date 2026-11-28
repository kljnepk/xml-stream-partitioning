#!/usr/bin/env python3
"""H14F-v1 independent streaming decoder; uses only the physical archive and Brotli CLI.
Never reads the original enwik9. Recreates every byte in a separate output file.
"""
from __future__ import annotations
import hashlib,mmap,os,struct,subprocess,sys
from pathlib import Path

MAGIC=b'H14F'
FMT='<4sBBBBQ32s'
HEAD=struct.calcsize(FMT)
MAX_RAW=1_000_000_000
CHUNK=1048576

class DecodeError(ValueError):pass

def need(ok,msg):
    if not ok:raise DecodeError(msg)

def file_sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for part in iter(lambda:f.read(CHUNK),b''):h.update(part)
    return h.hexdigest()

class XmlReader:
    """Distinct decoder state machine; no import of the encoder or R013D."""
    __slots__=('is_tag','context','phase','word')
    LABELS={b'title':1,b'id':2,b'timestamp':3,b'text':4}
    def __init__(self):
        self.is_tag=False;self.context=0;self.phase=0;self.word=bytearray()
    def channel(self):return 5 if self.is_tag else self.context
    def advance(self,b):
        if not self.is_tag:
            if b==60:
                self.is_tag=True;self.phase=0;self.word.clear()
            return
        if self.phase!=2:
            if self.phase==0:
                if b in (9,10,11,12,13,32):pass
                else:self.phase=1
            if self.phase==1:
                if 65<=b<=90 or 97<=b<=122 or 48<=b<=57 or b in (45,58,95):
                    if len(self.word)>=9:
                        self.phase=2;self.word.clear()
                    else:self.word.append(b+32 if 65<=b<=90 else b)
                else:self.phase=2
        if b==62:
            self.context=self.LABELS.get(bytes(self.word),0)
            self.is_tag=False

def inspect_archive(archive:Path):
    sz=archive.stat().st_size
    need(sz>=HEAD,'HEADER_TRUNCATED')
    with archive.open('rb') as f:
        header=f.read(HEAD)
        magic,version,mode,backend,nchan,total,origsha=struct.unpack(FMT,header)
        need(magic==MAGIC and version==1,'HEADER_MAGIC_VERSION')
        need(backend==2 and mode in (0,3),'BACKEND_MODE')
        need(nchan==(1 if mode==0 else 6),'CHANNEL_COUNT')
        need(0<=total<=MAX_RAW,'SOURCE_LENGTH')
        need(sz>=HEAD+nchan*16,'CHANNEL_TABLE_TRUNCATED')
        table=[struct.unpack('<QQ',f.read(16)) for _ in range(nchan)]
        need(sum(u for u,c in table)==total,'RAW_CHANNEL_SIZE_SUM')
        need(all(0<c<=MAX_RAW for u,c in table),'COMPRESSED_CHANNEL_SIZE')
        need(sum(c for u,c in table)==sz-HEAD-16*nchan,'FILE_SIZE_SUM')
    return mode,total,origsha,table

def decode(archive:Path,dest:Path,work:Path,brotli:str):
    need(archive.is_file() and not archive.is_symlink(),'ARCHIVE_MISSING')
    need(not dest.exists() and not dest.is_symlink(),'DECODE_DEST_EXISTS')
    need(work.is_dir() and not work.is_symlink(),'WORKDIR_MISSING')
    mode,total,digest,table=inspect_archive(archive)
    rawfiles=[];total_dec=0
    with archive.open('rb') as src:
        src.seek(HEAD+16*len(table))
        for i,(usize,csize) in enumerate(table):
            compressed=work/('slot'+str(i)+'.br')
            plain=work/('slot'+str(i)+'.bin')
            need(not compressed.exists() and not plain.exists(),'TMP_FILE_EXISTS')
            with compressed.open('xb') as out:
                left=csize
                while left:
                    buf=src.read(min(left,CHUNK))
                    need(bool(buf),'COMPRESSED_TRUNCATION')
                    out.write(buf);left-=len(buf)
            proc=subprocess.run([brotli,'-d','-o',str(plain),str(compressed)],check=False,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            need(proc.returncode==0,'BROTLI_DECODE_FAILED_'+str(i)+':'+proc.stderr.decode('utf8','replace')[:180])
            need(plain.is_file() and plain.stat().st_size==usize,'DECODED_CHANNEL_BAD_LENGTH_'+str(i))
            total_dec+=plain.stat().st_size
            rawfiles.append(plain)
            compressed.unlink()
    need(total_dec==total,'RAW_TOTAL_DRIFT')
    del compressed
    if mode==0:
        with rawfiles[0].open('rb') as src,dest.open('xb') as dst:
            for block in iter(lambda:src.read(CHUNK),b''):dst.write(block)
    else:
        handles=[];maps=[]
        try:
            for item in rawfiles:
                h=item.open('rb');handles.append(h)
                maps.append(mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) if item.stat().st_size else b'')
            offsets=[0]*6;parser=XmlReader()
            with dest.open('xb') as f:
                buff=bytearray()
                for i in range(total):
                    c=parser.channel();pos=offsets[c]
                    need(pos<len(maps[c]),'SOURCE_CHANNEL_UNDERFLOW')
                    b=maps[c][pos];offsets[c]=pos+1
                    buff.append(b);parser.advance(b)
                    if len(buff)>=CHUNK:
                        f.write(buff);buff.clear()
                if buff:f.write(buff)
            need(offsets==[len(m) for m in maps],'SOURCE_CHANNEL_NOT_EXHAUSTED')
        finally:
            for m in maps:
                if hasattr(m,'close'):m.close()
            for h in handles:h.close()
    need(dest.stat().st_size==total,'DECODED_FILE_LENGTH')
    got=file_sha(dest)
    need(got==digest.hex(),'FINAL_ORIGINAL_SHA256')
    return {'mode':'raw' if mode==0 else 'sem','decoded_bytes':total,'decoded_sha256':got,
            'channels':len(table),'archive_bytes':archive.stat().st_size}

