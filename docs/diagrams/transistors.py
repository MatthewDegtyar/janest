#!/usr/bin/env python3
"""Draws the real layout from the final GDS, with every transistor marked. Needs klayout's Python package:
.ttsetup/precheck-venv/bin/python docs/diagrams/transistors.py   (then rsvg-convert, see the end)"""
import klayout.db as d, re, pathlib, subprocess
H=pathlib.Path(__file__).parent; NAME="tt_um_matthewdegtyar_protocol_emulator"
ly=d.Layout(); ly.read(str(H/f"../../runs/wokwi/final/gds/{NAME}.gds")); top=ly.top_cell(); U=ly.dbu
LAY=[("nwell",(31,0),"#1c2c3f",1),("active",(1,0),"#2f8f5b",1),("poly",(5,0),"#d0453a",1),("gate",None,"#ffe14a",1),("contact",(6,0),"#0c0f14",.9),
     ("m1",(8,0),"#4aa3ff",.38),("m2",(10,0),"#d9d9ec",.3),("m3",(30,0),"#c77dff",.3),("m4",(50,0),"#8bd450",.22)]
filler=lambda n: re.search("decap|fill",n)
cells=[(i.cell.name,i.dbbox()) for i in top.each_inst() if i.cell.name.startswith("sg13")]
def draw(x0,y0,x1,y1,skip=(),label=None):
    """SVG shapes for a window in microns; y is flipped so the picture matches the layout."""
    win=d.Region(d.DBox(x0,y0,x1,y1).to_itype(U)); o=[]; reg=lambda l: (d.Region(top.begin_shapes_rec_touching(ly.layer(*l),win.bbox()))&win).merged()
    act,pol=reg((1,0)),reg((5,0)); g=(act&pol).merged()
    for n,l,c,al in LAY:
        if n in skip: continue
        r=g if n=="gate" else act if n=="active" else pol if n=="poly" else reg(l); p=[]
        for q in r.each():
            for loop in [q.each_point_hull()]+[q.each_point_hole(h) for h in range(q.holes())]: p.append("M"+"L".join(f"{a.x*U-x0:.3f} {y1-a.y*U:.3f}" for a in loop)+"Z")
        o.append(f'<path d="{"".join(p)}" fill="{c}" fill-opacity="{al}" fill-rule="evenodd"/>')
    return "".join(o), g.count()
def svg(w,h,body,bg="#0c0f14"): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Helvetica,Arial,sans-serif"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</svg>'
def view(k,x,y,w,h,win,inner):
    x0,y0,x1,y1=win; return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {x1-x0} {y1-y0}">{inner}</svg><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#fff" stroke-width="2"/>'
def txt(x,y,s,f=17,w=400,c="#e8ecf2"): return f'<text x="{x}" y="{y}" font-size="{f}" font-weight="{w}" fill="{c}">{s}</text>'
def main():
    # full-detail picture of the corner that holds all the logic
    A=(25,606,262,710.64); s,_=draw(*A); (H/"transistors_full.svg").write_text(svg(A[2]-A[0],A[3]-A[1],s))
    # step-by-step picture
    W=1724; o=txt(60,50,"The real layout: UART chip from milestone 1",28,700)+txt(60,78,"Drawn from the manufacturing file. This is the only full layout we have; the new pin engine has not been laid out yet.",16,400,"#aab3c0")
    o+=txt(60,122,"1. The whole chip, 1.72 x 0.71 mm. Blue: working logic (5,524 transistors). Grey: filler cells that steady the power supply.",18,700)
    k=.62*1; hh=710.64*k; ww=1724.16*k; ox=60; oy=140
    o+=f'<rect x="{ox}" y="{oy}" width="{ww}" height="{hh}" fill="#39414d" stroke="#fff" stroke-width="2"/>'
    for n,b in cells:
        if not filler(n): o+=f'<rect x="{ox+b.left*k:.2f}" y="{oy+(710.64-b.top)*k:.2f}" width="{b.width()*k:.2f}" height="{b.height()*k:.2f}" fill="#4aa3ff"/>'
    B=(150,630,210,666); D=[b for n,b in cells if n.endswith("dfrbpq_1") and B[0]+4<b.left<B[2]-20 and B[1]+4<b.bottom<B[3]-8][0]
    o+=f'<rect x="{ox+B[0]*k}" y="{oy+(710.64-B[3])*k}" width="{(B[2]-B[0])*k}" height="{(B[3]-B[1])*k}" fill="none" stroke="#ffe14a" stroke-width="3"/>'
    lx=ox+ww+40
    for i,(c,t) in enumerate([("#ffe14a","transistor (red crossing green)"),("#2f8f5b","silicon that carries current"),("#d0453a","gate material"),("#4aa3ff","metal wire, layer 1"),("#d9d9ec","metal wire, layer 2"),("#c77dff","metal wire, layer 3"),("#8bd450","metal wire, layer 4 (power)")]):
        o+=f'<rect x="{lx}" y="{oy+40+i*38}" width="26" height="20" fill="{c}"/>'+txt(lx+38,oy+56+i*38,t)
    o+=txt(lx,oy+18,"Colours in 2 and 3",18,700)
    y=oy+hh+50; s,n=draw(*B); o+=txt(60,y,f"2. The yellow box, {B[2]-B[0]} x {B[3]-B[1]} µm, all layers: {n:,} transistors, including filler.",18,700)
    h2=W*(B[3]-B[1])/(B[2]-B[0]); o+=view(1,60,y+18,W,h2,B,s); q=W/(B[2]-B[0])
    o+=f'<rect x="{60+(D.left-B[0])*q}" y="{y+18+(B[3]-D.top)*q}" width="{D.width()*q}" height="{D.height()*q}" fill="none" stroke="#fff" stroke-width="5"/>'
    y+=h2+68; mid=(D.bottom+D.top)/2; Cw=(D.left+.32,mid-2.1,D.right-.32,mid+2.1); s,n=draw(*Cw,skip=("m2","m3","m4")); assert n==32,n; h3=W*(Cw[3]-Cw[1])/(Cw[2]-Cw[0])
    o+=txt(60,y,f"3. The white box: one flip-flop, which stores a single bit. About 13 x 4 µm. Each of the 32 yellow bars is a transistor; upper wiring is hidden.",18,700)+view(1,60,y+18,W,h3,Cw,s)
    T=y+18+h3+40; (H/"transistors.svg").write_text(svg(1844,round(T),o)); print("corner shown",A,"flip-flop window transistors",n)
main()
for a,w in(("transistors",1844),("transistors_full",10000)): subprocess.run(["rsvg-convert","--unlimited","-w",str(w),str(H/f"{a}.svg"),"-o",str(H/f"{a}.png")],check=True)
