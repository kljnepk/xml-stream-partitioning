"""Brotli CLI, framing and digest routines from F014."""
from __future__ import annotations
import hashlib
import shutil
import struct
import subprocess
from pathlib import Path

BRO_WINDOW = 22
BRO_QUALITY = 11
MAGIC = b'H14F'
HDR = '<4sBBBBQ32s'
HEAD = struct.calcsize(HDR)
CHUNK = 1048576

class StopF014(Exception):pass

def need(x,msg):
    if not x:raise StopF014(msg)

def filehash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(CHUNK),b''):h.update(block)
    return h.hexdigest()

def compress(source:Path,target:Path,brotli:str):
    need(not target.exists() and not target.is_symlink(),'BROTLI_OUTPUT_EXISTS')
    proc=subprocess.run([brotli,'-q',str(BRO_QUALITY),'-w',str(BRO_WINDOW),'-o',str(target),str(source)],
                        check=False,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    need(proc.returncode==0,'BROTLI_COMPRESS_FAILED:'+proc.stderr.decode('utf8','replace')[:250])
    need(target.is_file() and target.stat().st_size>0,'BROTLI_OUTPUT_INVALID')
    return target.stat().st_size

def envelope(output:Path,mode:int,channel_raw_sizes:list[int],channel_paths:list[Path],src_sha:str,src_size:int):
    need(not output.exists(),'ENVELOPE_EXISTS')
    n=len(channel_paths)
    need(n==(1 if mode==0 else 6),'ENVELOPE_CHANNEL_COUNT')
    compressed_sizes=[p.stat().st_size for p in channel_paths]
    need(sum(channel_raw_sizes)==src_size,'ENVELOPE_RAW_CHANNEL_TOTAL')
    need(all(x>0 for x in compressed_sizes),'EMPTY_ENCODED_CHANNEL')
    overhead=HEAD+n*16
    with output.open('xb') as out:
        out.write(struct.pack(HDR,MAGIC,1,mode,2,n,src_size,bytes.fromhex(src_sha)))
        for x,y in zip(channel_raw_sizes,compressed_sizes):out.write(struct.pack('<QQ',x,y))
        for cp in channel_paths:
            with cp.open('rb') as inp:shutil.copyfileobj(inp,out,CHUNK)
    actual=output.stat().st_size
    need(actual==overhead+sum(compressed_sizes),'ENVELOPE_FINAL_SIZE')
    return {'mode':'raw' if mode==0 else 'sem','size':actual,'sha256':filehash(output),
            'overhead':overhead,'raw_channel_bytes':channel_raw_sizes,
            'compressed_channel_bytes':compressed_sizes,
            'compressed_channel_sha256':[filehash(p) for p in channel_paths]}
