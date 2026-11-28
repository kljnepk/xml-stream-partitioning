"""Archived parser routines from experiment R013D."""
import hashlib

CHUNK = 64 * 1024
MAX_INPUT = 1_000_000_000
MAPPINGS = {"tag": ((0, 0, 0, 0, 0), 2, 1), "sem": ((0, 1, 2, 3, 4), 6, 3)}


class StopRun(Exception):pass


def require(ok,why):
    if not ok:raise StopRun(why)


class TagPrefix:
    """Constant-memory equivalent of historical tag_label(tag_buf)."""
    __slots__=('phase','token')
    WHITE=b' \t\n\r\v\f'
    LABELS={b'title':1,b'id':2,b'timestamp':3,b'text':4}
    def __init__(self):self.phase=0;self.token=bytearray()
    def feed(self,b):
        if self.phase==2:return
        if self.phase==0:
            if b in self.WHITE:return
            self.phase=1
        if 65<=b<=90 or 97<=b<=122 or 48<=b<=57 or b in (45,58,95):
            # 9 = length of longest recognized token: timestamp
            if len(self.token)>=9:self.phase=2;self.token.clear()
            else:self.token.append(b+32 if 65<=b<=90 else b)
        else:self.phase=2
    def label(self):return self.LABELS.get(bytes(self.token),0)


class ChannelParser:
    __slots__=('mapping','count','label','inside','tracker','tag_closures')
    def __init__(self,mode):
        self.mapping,self.count,_=MAPPINGS[mode]
        self.label=0;self.inside=False;self.tracker=TagPrefix();self.tag_closures=0
    def consume(self,b):
        if self.inside:
            index=self.count-1
            self.tracker.feed(b)
            if b==62:
                self.label=self.tracker.label();self.tag_closures+=1;self.inside=False
        else:
            index=self.mapping[self.label]
            if b==60:
                self.inside=True;self.tracker=TagPrefix()
        return index


def split_channels(source,off,n,mode,td,read_chunk=CHUNK):
    require(0<=n<=MAX_INPUT and read_chunk>0,'SPLIT_RANGE')
    mapping,count,_=MAPPINGS[mode]
    paths=[td/('CH'+str(i)+'.raw') for i in range(count)]
    files=[p.open('xb') for p in paths]
    parser=ChannelParser(mode)
    totals=[0]*count
    rawhash=hashlib.sha256(); buffer=[bytearray() for _ in paths]
    try:
        with source.open('rb') as data:
            data.seek(off);left=n
            while left:
                part=data.read(min(left,read_chunk))
                require(bool(part),'SOURCE_SHORT_READ');left-=len(part);rawhash.update(part)
                for b in part:buffer[parser.consume(b)].append(b)
                for i,values in enumerate(buffer):
                    if values:files[i].write(values);totals[i]+=len(values);values.clear()
        require(sum(totals)==n,'CHANNEL_TOTAL_BAD')
    finally:
        for f in files:f.close()
    return paths,totals,rawhash.hexdigest(),parser.tag_closures
