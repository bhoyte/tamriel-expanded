# Read-only: what Skyrim's own data says about slaughterfish
import sys,struct,collections,mmap
sys.path.insert(0,'.');sys.dont_write_bytecode=True
from engine.adapters import skyrim as sk
print(sk.DEFAULT_ESM)
import zlib
buf=open(sk.DEFAULT_ESM,'rb').read()
def fields(d):
    i=0;big=None
    while i+6<=len(d):
        k,n=d[i:i+4],struct.unpack_from('<H',d,i+4)[0];i+=6
        if k==b'XXXX': big=struct.unpack_from('<I',d,i)[0];i+=n;continue
        if big is not None: n,big=big,None
        yield k,d[i:i+n];i+=n
def data(o,size,flags):
    d=buf[o+24:o+24+size]
    return zlib.decompress(d[4:]) if flags&0x40000 else d
want={};races={};move={};names={};refs=[]
def walk(i,end):
    while i<end:
        k=buf[i:i+4];size=struct.unpack_from('<I',buf,i+4)[0]
        if k==b'GRUP':
            lab=buf[i+8:i+12];ty=struct.unpack_from('<i',buf,i+12)[0]
            if ty==0 and lab not in(b'NPC_',b'RACE',b'MOVT',b'CELL',b'WRLD',b'LVLN',b'GMST'): i+=size;continue
            walk(i+24,i+size);i+=size;continue
        flags,fid=struct.unpack_from('<II',buf,i+8)
        if k in(b'NPC_',b'RACE',b'MOVT',b'LVLN',b'ACHR',b'GMST'):
            f=list(fields(data(i,size,flags)))
            if k==b'ACHR': refs.append((fid,flags,f))
            else:
                e=next((v[:-1].decode('latin1') for q,v in f if q==b'EDID'),'')
                names[fid]=(k.decode(),e,f)
        i+=24+size
walk(24+struct.unpack_from('<I',buf,4)[0],len(buf))
fish={i for i,(k,e,f) in names.items() if 'laughterfish' in e or 'laughterFish' in e}
for i in fish:
    k,e,f=names[i];print(hex(i),k,e)
    for q,v in f:
        if q==b'AIDT': print('   aggression,confidence,energy,resp,mood,assist,aggroR,warn,attack:',list(v[:6]),v[6:8],struct.unpack('<III',v[8:20]))
        if q==b'ACBS': print('   ACBS flags,mag,stam,level,cmin,cmax,speed,disp,tmpl,health,bleed:',struct.unpack('<IhhHHHHhHhH',v[:24]))
        if q==b'DATA' and k=='RACE': fl=struct.unpack_from('<%df'%((len(v)-36)//4),v,36);print('   race DATA floats',[round(x,2) for x in fl][:24])
        if q==b'ATKD': print('   attack dmg mult,chance',struct.unpack_from('<ff',v),'reach?',[round(x,1) for x in struct.unpack_from('<%df'%((len(v)-16)//4),v,16)][:7])
        if q==b'ATKE': print('   ',v[:-1].decode())
        if q in(b'WKMV',b'RNMV',b'SWMV',b'FLMV',b'SPED'): print('  ',q,[round(x,1) for x in struct.unpack('<%df'%(len(v)//4),v)] if q==b'SPED' else hex(struct.unpack('<I',v)[0]))
print('--- movement types that swim');
for i,(k,e,f) in names.items():
    if k=='MOVT' and ('wim' in e or 'laughter' in e): print('  ',hex(i),e,[[round(x,1) for x in struct.unpack('<%df'%(len(v)//4),v)] for q,v in f if q==b'SPED'])
base=set(i for i in fish if names[i][0] in('NPC_','LVLN'))
near=[]
for i in names:
    if names[i][0]=='NPC_' and i not in base:
        for q,v in names[i][2]:
            if q==b'TPLT' and struct.unpack('<I',v)[0] in base: base.add(i)
n=collections.Counter();sc=[];pts=[]
for fid,flags,f in refs:
    b=next((struct.unpack('<I',v)[0] for q,v in f if q==b'NAME'),0)
    if b in base:
        n[names[b][1]]+=1
        s=next((struct.unpack('<f',v)[0] for q,v in f if q==b'XSCL'),1.0);sc.append((round(s,2),hex(fid)))
        p=next((struct.unpack('<6f',v)[:3] for q,v in f if q==b'DATA'),None);pts.append(p)
print('--- placed',n,sum(n.values()));print('scales',sorted(sc,reverse=True)[:8])
import math
c=((-9+.5)*4096,(-14+.5)*4096)
for r in(4096,8192,16384,24576): print('within',round(r*.01428),'m of that lake cell:',sum(1 for p in pts if p and math.dist(p[:2],c)<r))
