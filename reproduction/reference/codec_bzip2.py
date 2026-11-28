"""Archived bzip2 pack/unpack routines from the R013D experiment."""
import bz2
import hashlib
import shutil
import struct
from pathlib import Path
from RUN_R013D import CHUNK, MAX_INPUT, MAPPINGS, ChannelParser, StopRun, require, split_channels

MiB = 1024 * 1024
MAGIC = b'H13S'
FMT = '<4sBBBBQ32s'
HEAD = struct.calcsize(FMT)
PAIR = '<QQ'

def file_sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def encode_bz2_file(source,output):
    zipper=bz2.BZ2Compressor(9)
    with source.open('rb') as s,output.open('xb') as f:
        for part in iter(lambda:s.read(CHUNK),b''):
            coded=zipper.compress(part)
            if coded:f.write(coded)
        f.write(zipper.flush())
    return output.stat().st_size,file_sha(output)

def pack_struct(source,off,n,mode,td,target):
    require(mode in MAPPINGS and n<=MAX_INPUT,'ENCODE_STRUCT_RANGE')
    paths,rawsizes,rawsha,tags=split_channels(source,off,n,mode,td)
    packed=[];payload_hashes=[];codedsizes=[]
    for i,p in enumerate(paths):
        encoded=td/('CH'+str(i)+'.bz2')
        size,dig=encode_bz2_file(p,encoded)
        packed.append(encoded);payload_hashes.append(dig);codedsizes.append(size)
    count=len(paths); overhead=HEAD+count*struct.calcsize(PAIR)
    header=struct.pack(FMT,MAGIC,1,MAPPINGS[mode][2],1,count,n,bytes.fromhex(rawsha))
    with target.open('xb') as out:
        out.write(header)
        for orig,comp in zip(rawsizes,codedsizes):out.write(struct.pack(PAIR,orig,comp))
        for p in packed:
            with p.open('rb') as src:
                shutil.copyfileobj(src,out,CHUNK)
    require(target.stat().st_size==sum(codedsizes)+overhead,'CODED_LENGTH_MISMATCH')
    return {'coded_bytes':target.stat().st_size,'sha256':file_sha(target),
            'container_overhead_bytes':overhead,'channel_raw_bytes':rawsizes,
            'channel_encoded_bytes':codedsizes,'channel_payload_sha256':payload_hashes,
            'input_sha256':rawsha,'tag_closures':tags,'format':'H13S-v1',
            'coder_bz2_streams':count}

def pack_plain(source,off,n,target):
    zipper=bz2.BZ2Compressor(9);h=hashlib.sha256()
    with source.open('rb') as inp,target.open('xb') as out:
        inp.seek(off);left=n
        while left:
            part=inp.read(min(left,CHUNK));require(bool(part),'PLAIN_READ_SHORT')
            left-=len(part);h.update(part)
            coded=zipper.compress(part)
            if coded:out.write(coded)
        out.write(zipper.flush())
    return {'coded_bytes':target.stat().st_size,'sha256':file_sha(target),
            'container_overhead_bytes':0,'channel_raw_bytes':[n],
            'channel_encoded_bytes':[target.stat().st_size],
            'channel_payload_sha256':[file_sha(target)],'input_sha256':h.hexdigest(),
            'tag_closures':0,'format':'raw-BZ2', 'coder_bz2_streams':1}

class BZReader:
    """One channel, restricted by exact compressed and uncompressed lengths."""
    def __init__(self,p,offset,coded_size,raw_size):
        self.f=p.open('rb');self.f.seek(offset)
        self.coded_left=coded_size;self.raw_len=raw_size
        self.dec=bz2.BZ2Decompressor();self.buffer=b'';self.index=0
        self.generated=0;self.consumed=0
    def _refill(self):
        while self.index>=len(self.buffer):
            if self.dec.eof:raise StopRun('BZ2_EARLY_EOF')
            if self.dec.needs_input:
                require(self.coded_left>0,'BZ2_TRUNCATED_STREAM')
                part=self.f.read(min(8192,self.coded_left))
                require(bool(part),'BZ2_FILE_TRUNCATED')
                self.coded_left-=len(part)
            else:part=b''
            fresh=self.dec.decompress(part,max_length=CHUNK)
            require(not self.dec.unused_data,'BZ2_EXTRA_COMPRESSED_DATA')
            self.generated+=len(fresh)
            require(self.generated<=self.raw_len,'BZ2_OUTPUT_TOO_LONG')
            self.buffer=fresh;self.index=0
            if fresh:return
            if self.dec.eof:raise StopRun('BZ2_EARLY_EOF')
    def get_byte(self):
        require(self.consumed<self.raw_len,'CHANNEL_EXHAUSTED')
        if self.index>=len(self.buffer):self._refill()
        b=self.buffer[self.index];self.index+=1;self.consumed+=1
        return b
    def finish(self):
        require(self.consumed==self.raw_len,'CHANNEL_UNCONSUMED')
        require(self.index==len(self.buffer),'BZ2_UNCONSUMED_BUFFER')
        while not self.dec.eof:
            if self.dec.needs_input:
                require(self.coded_left>0,'BZ2_TRUNCATED_END')
                part=self.f.read(min(8192,self.coded_left))
                require(bool(part),'BZ2_SHORT_END');self.coded_left-=len(part)
            else:part=b''
            extra=self.dec.decompress(part,max_length=CHUNK)
            require(not extra and not self.dec.unused_data,'BZ2_HIDDEN_TRAILING_OUTPUT')
        require(self.coded_left==0 and self.generated==self.raw_len,'BZ2_LEFTOVER_OR_SIZE')
        self.f.close()
    def close(self):self.f.close()

def unpack_struct(archive,output,expected_mode):
    require(expected_mode in MAPPINGS,'DECODE_MODE_UNKNOWN')
    limit=archive.stat().st_size
    with archive.open('rb') as f:
        raw=f.read(HEAD)
        require(len(raw)==HEAD,'H13_HEADER_SHORT')
        magic,ver,modeid,backend,count,n,digest=struct.unpack(FMT,raw)
        mapping,cexpected,idexpected=MAPPINGS[expected_mode]
        require(magic==MAGIC and ver==1 and modeid==idexpected and backend==1
                and count==cexpected and n<=MAX_INPUT,'H13_HEADER_BAD')
        entries=[]
        for _ in range(count):
            pair=f.read(struct.calcsize(PAIR));require(len(pair)==16,'H13_TABLE_SHORT')
            a,b=struct.unpack(PAIR,pair)
            require(a<=n and 0<b<=2*a+MiB,'H13_TABLE_RANGE')
            entries.append((a,b))
    overhead=HEAD+16*count
    require(sum(a for a,b in entries)==n,'H13_RAW_SIZE_SUM')
    require(overhead+sum(b for a,b in entries)==limit,'H13_CODED_SIZE_SUM')
    readers=[];cursor=overhead
    try:
        for r,c in entries:
            readers.append(BZReader(archive,cursor,c,r));cursor+=c
        parser=ChannelParser(expected_mode);hashout=hashlib.sha256();written=0;buf=bytearray()
        with output.open('xb') as out:
            for _ in range(n):
                idx=parser.count-1 if parser.inside else parser.mapping[parser.label]
                byte=readers[idx].get_byte()
                # consumes the same byte and updates parser according to frozen rules
                require(parser.consume(byte)==idx,'DECODE_PARSER_INCONSISTENT')
                buf.append(byte)
                if len(buf)>=CHUNK:
                    out.write(buf);hashout.update(buf);written+=len(buf);buf.clear()
            if buf:out.write(buf);hashout.update(buf);written+=len(buf)
        for reader in readers:reader.finish()
        require(written==n and hashout.digest()==digest,'H13_OUTPUT_SHA_MISMATCH')
        return {'decoded_bytes':written,'decoded_sha256':hashout.hexdigest(),
                'container_overhead_bytes':overhead,'tag_closures':parser.tag_closures}
    finally:
        for reader in readers:reader.close()

def unpack_plain(archive,output,expected_length):
    digest=hashlib.sha256();n=0
    with bz2.BZ2File(archive,'rb') as f,output.open('xb') as out:
        while True:
            part=f.read(CHUNK)
            if not part:break
            n+=len(part);require(n<=expected_length,'PLAIN_DECODE_OVERFLOW')
            out.write(part);digest.update(part)
    require(n==expected_length,'PLAIN_DECODE_LENGTH')
    return {'decoded_bytes':n,'decoded_sha256':digest.hexdigest()}
