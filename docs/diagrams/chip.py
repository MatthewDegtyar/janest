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
txt(L,48,"Protocol emulator: planned chip, 3 engines",28,700)
txt(L,76,"A plan, not a layout. The engine's size is measured from its real design (before layout); the other logic blocks are prototype estimates, ±30%.",16,400,"#555")
txt(L,122,"How the parts connect",21,700)
box(L,150,210,290,"ctl","Control",["SERV RISC-V core","2 KB memory","setup and slow decisions"])
box(L,500,210,80,"ctl","Host SPI port",["loads programs"])
arr(165,444,165,496)
o.append('<rect x="392" y="140" width="716" height="310" rx="8" fill="none" stroke="#888" stroke-width="2" stroke-dasharray="7 5"/>')
for i in range(3):
    y=150+i*100; box(402,y,160,90,"mem",f"Program {i+1}",["256 steps"]); box(572,y,526,90,"eng",f"Pin engine {i+1}",["one step per clock, exact deadlines","own CRC unit and 2 FIFOs"])
arr(276,295,386,295); arr(1114,295,1334,295)
box(572,500,526,80,"sh","2 shared bit transducers",["recode bits: NRZI, Manchester, bit stuffing"]); arr(835,454,835,496)
box(1340,150,230,430,"pin","Pin routing",["any engine to any pin","","shared input","synchronisers","","open-drain on","two-way pins"])
for y,t in((190,"8 inputs"),(365,"8 outputs"),(540,"8 two-way")):
    arr(1576,y,1662,y,t=="8 two-way") if t!="8 inputs" else arr(1662,y,1576,y,False)
    txt(1674,y+6,t,17,700)
# floorplan, 1 um = 1 unit. Logic boxes = cell area x 1.15 glue x 1.25 clock tree and timing repair
K=1.15*1.25*1000; ENG,FIFO,TD,PIN,SERV,SPI=79.9,21.0,28.6,11.7,12.6,7.5      # thousand um2
used=(K*(3*(ENG+FIFO)+2*TD+PIN+SERV+SPI)+3*236.8*118.78+416.64*191.34)/(1724*711)
Y=690; txt(L,Y-26,"Floorplan sketch, to scale: 1724 x 711 µm (8x4 tiles)",21,700)
o.append(f'<rect x="{L-4}" y="{Y-4}" width="1732" height="719" fill="#e9e9e4" stroke="#222" stroke-width="3"/>')
cw,ew=350,340; eh=K*(ENG+FIFO)/ew
for i in range(3):
    x=L+4+i*cw; box(x+(ew-236.8)/2,Y+4,236.8,118.8,"mem",f"Program SRAM {i+1}",["256 x 16"]); box(x,Y+130,ew,eh,"eng",f"Pin engine {i+1}",["includes CRC and 2 FIFOs"])
x=L+4+3*cw; W=1724-3*cw-8
box(x+(W-416.6)/2,Y+4,416.6,191.3,"mem","Control SRAM",["512 x 32 (2 KB)"])
y=Y+202; th=K*TD/(W/2)
box(x,y,W/2,th,"sh","Transducer 1"); box(x+W/2,y,W/2,th,"sh","Transducer 2"); y+=th; rh=K*(PIN+SERV+SPI)/W; xx=x
for a,c,n in((PIN,"pin","Pin routing"),(SERV,"ctl","SERV core"),(SPI,"ctl","Host SPI")):
    w=K*a/rh; box(xx,y,w,rh,c,n,(),16); xx+=w
txt(L+862,Y+650,f"Free space: about {100*(1-used):.0f}% of the chip",19,700,"#444","middle")
txt(L,Y+744,"Logic boxes allow 25% extra for the clock tree and timing repair. If that comes out as high as in our UART layout, about 34% stays free instead.",16,400,"#555")
txt(L,Y+768,"The layout tool decides the real shapes and positions, and spreads the free space around for wiring.",16,400,"#555")
print(f"used {used:.1%}")
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1844 1485" font-family="Helvetica,Arial,sans-serif"><defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#444"/></marker></defs><rect width="1844" height="1485" fill="#fff"/>{"".join(o)}</svg>'
pathlib.Path(__file__).with_name("chip.svg").write_text(svg)
