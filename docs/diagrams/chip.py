#!/usr/bin/env python3
"""Draws docs/diagrams/chip.svg: how the parts connect, and a to-scale floorplan sketch."""
import pathlib
C=dict(eng="#2f6fb7",mem="#6b4fa0",sh="#2c7d5b",ctl="#a8541f",pin="#4a5562")
o=[]
def box(x,y,w,h,c,t,sub=(),fs=17):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="5" fill="{C[c]}" stroke="#fff" stroke-width="2"/>')
    n=[(t,fs,700)]+[(s,fs-4,400) for s in sub]; H=sum(f+5 for _,f,_ in n); yy=y+h/2-H/2
    for s,f,wt in n:
        yy+=f+5; o.append(f'<text x="{x+w/2:.1f}" y="{yy-6:.1f}" font-size="{f}" font-weight="{wt}" fill="#fff" text-anchor="middle">{s}</text>')
def txt(x,y,s,f=16,w=400,c="#222",a="start"): o.append(f'<text x="{x}" y="{y}" font-size="{f}" font-weight="{w}" fill="{c}" text-anchor="{a}">{s}</text>')
def arr(x1,y1,x2,y2,both=True):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#444" stroke-width="2.5" marker-end="url(#a)"{" marker-start=%surl(#a)%s"%(chr(34),chr(34)) if both else ""}/>')
L=60
txt(L,48,"Protocol emulator: planned chip (Option A)",28,700)
txt(L,76,"The approved plan, not a layout. OUT OF DATE: the first real engine came out over twice this size, so we are building 3, not 5.",16,400,"#555")
txt(L,122,"How the parts connect",21,700)
# connection diagram
box(L,150,190,300,"ctl","Control",["SERV RISC-V core","2 KB memory","setup and slow","decisions"])
box(L,500,190,80,"ctl","Host SPI port",["loads programs"])
for i in range(5):
    y=150+i*87; box(380,y,130,77,"mem","Program",["256 steps"],16); box(520,y,300,77,"eng",f"Pin engine {i+1}",["1 step per clock, deadlines, FIFOs"],16)
    arr(256,y+38,374,y+38)
    arr(826,y+38,1384,y+38)
box(960,150,290,425,"sh","Shared helpers",["2 bit transducers","(NRZI, Manchester, bit stuffing)","","2 programmable CRC units"])
box(1390,150,200,425,"pin","Pin routing",["any engine","to any pin","","open-drain on","two-way pins"])
for y,s in((190,"8 inputs"),(362,"8 outputs"),(534,"8 two-way")):
    arr(1596,y,1672,y,s=="8 two-way") if s!="8 inputs" else arr(1672,y,1596,y,False)
    txt(1684,y+6,s,17,700)
arr(155,454,155,496)
# floorplan, 1 um = 1 unit
Y=690; txt(L,Y-26,"Floorplan sketch, to scale: 1724 x 711 µm (8x4 tiles)",21,700)
o.append(f'<rect x="{L-4}" y="{Y-4}" width="1732" height="719" fill="#e9e9e4" stroke="#222" stroke-width="3"/>')
cw=248
for i in range(5):
    x=L+i*cw; box(x+5,Y+4,236.8,118.8,"mem",f"Program SRAM {i+1}",["256 x 16"]); box(x+2,Y+127,cw-4,581,"eng",f"Pin engine {i+1}",["+ 2 FIFOs"])
x=L+5*cw; W=1724-5*cw
box(x+(W-416.6)/2,Y+4,416.6,191.3,"mem","Control SRAM",["512 x 32 (2 KB)"])
y=Y+199; h=(711-199-4)
def row(items,hh):
    global y; t=sum(a for a,*_ in items); xx=x+2
    for a,c,n,s in items:
        w=(W-4)*a/t; box(xx,y,w,hh,c,n,s,16); xx+=w
    y+=hh
row([(1,"sh","Transducer 1",[]),(1,"sh","Transducer 2",[])],h*57.2/99.5)
row([(5.2,"sh","CRC 1",[]),(5.2,"sh","CRC 2",[]),(11.8,"pin","Pin routing",[])],h*22.2/99.5)
row([(12.6,"ctl","SERV core",[]),(7.5,"ctl","Host SPI",[])],h*20.1/99.5)
txt(L,Y+744,"Logic boxes include their share of space for wiring and the clock tree. The layout tool decides the real shapes and positions.",16,400,"#555")
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1844 1460" font-family="Helvetica,Arial,sans-serif"><defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#444"/></marker></defs><rect width="1844" height="1460" fill="#fff"/>{"".join(o)}</svg>'
pathlib.Path(__file__).with_name("chip.svg").write_text(svg)
