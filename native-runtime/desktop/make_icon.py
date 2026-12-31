"""Original local app icon; standard-library only."""
import struct, zlib, math, pathlib
def chunk(t,b):return struct.pack(">I",len(b))+t+b+struct.pack(">I",zlib.crc32(t+b)&0xffffffff)
def png(n):
    def seg(p,a,b):
        x,y=p;ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay
        t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        return math.hypot(x-ax-t*dx,y-ay-t*dy)
    def pix(x,y):
        qx=abs(x-.5)-.36;qy=abs(y-.5)-.36
        d=math.hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-.13
        if d>0:return (0,0,0,0)
        col=(20+int(13*y),72+int(43*y),67+int(24*y),255)
        # A continuous thread forming a stylized letter A, without external artwork.
        pts=[(.25,.73),(.47,.25),(.51,.25),(.75,.73)]
        if min(seg((x,y),pts[i],pts[i+1]) for i in range(3))<.035 or seg((x,y),(.36,.56),(.64,.56))<.03:col=(238,248,232,255)
        if math.hypot(x-.73,y-.27)<.047:col=(238,201,115,255)
        return col
    raw=bytearray()
    for j in range(n):
        raw.append(0)
        for i in range(n):
            v=[pix((i+(a+.5)/3)/n,(j+(b+.5)/3)/n) for a in range(3) for b in range(3)]
            alpha=sum(c[3] for c in v)
            raw.extend([round(sum(c[k]*c[3] for c in v)/alpha) if alpha else 0 for k in range(3)]+[round(alpha/9)])
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")
sizes=[16,32,48,64,128,256];images=[png(x) for x in sizes];o=6+16*len(sizes);table=b""
for n,b in zip(sizes,images):
    table+=struct.pack("<BBBBHHII",n%256,n%256,0,0,1,32,len(b),o);o+=len(b)
pathlib.Path(__file__).with_name("Ariadne.ico").write_bytes(struct.pack("<HHH",0,1,len(sizes))+table+b"".join(images))
