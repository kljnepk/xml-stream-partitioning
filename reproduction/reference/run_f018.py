"""Frozen XZ and container routines from F018."""
import hashlib
from pathlib import Path
import lzma
import shutil
import struct
import time

CHUNK = 1024 * 1024
PRESET = 9 | lzma.PRESET_EXTREME
HDR = "<4sBBBBQ32s"
OVERHEAD = struct.calcsize(HDR) + 6 * 16


class StopF018(Exception):pass


def need(cond,why):
    if not cond:raise StopF018(why)


def xz_compress_file(source,dest):
    need(not dest.exists() and not dest.is_symlink(),'COMPRESS_TARGET_EXISTS')
    c=lzma.LZMACompressor(format=lzma.FORMAT_XZ,preset=PRESET)
    t=time.monotonic();n=0
    with source.open('rb') as inp,dest.open('xb') as out:
        for b in iter(lambda:inp.read(CHUNK),b''):
            n+=len(b)
            data=c.compress(b)
            if data:out.write(data)
        out.write(c.flush())
    need(dest.stat().st_size>=32,'XZ_EMPTY')
    return {'input_bytes':n,'bytes':dest.stat().st_size,'seconds':round(time.monotonic()-t,3),'sha256':hf(dest)}


def package_sem(dest,sha,length,paths,compressed):
    need(len(paths)==len(compressed)==6,'CHANNEL_COUNT')
    raws=[p.stat().st_size for p in paths]
    packed=[p.stat().st_size for p in compressed]
    need(sum(raws)==length and all(x>=32 for x in packed),'CHANNEL_SIZES')
    with dest.open('xb') as out:
        out.write(struct.pack(HDR,b'H18X',1,2,3,6,length,bytes.fromhex(sha)))
        for u,c in zip(raws,packed):out.write(struct.pack('<QQ',u,c))
        for p in compressed:
            with p.open('rb') as inp:shutil.copyfileobj(inp,out,CHUNK)
    need(dest.stat().st_size==OVERHEAD+sum(packed),'ENCODE_LENGTH')
    return {'bytes':dest.stat().st_size,'sha256':hf(dest),'overhead_bytes':OVERHEAD,
        'raw_channels_bytes':raws,'compressed_channels_bytes':packed}

def hf(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda:f.read(CHUNK),b''):h.update(part)
    return h.hexdigest()
