#!/usr/bin/env python3
"""Draws docs/diagrams/wiring.svg: what is wired up today, from src/project.v and test/lockstep/lockstep_top.v."""
import pathlib
o=[]; C=dict(real="#2f6fb7",reg="#2c7d5b",test="#ffffff",pin="#4a5562")
def txt(x,y,s,f=15,w=400,c="#222",a="start",mono=False): o.append(f'<text x="{x}" y="{y}" font-size="{f}" font-weight="{w}" fill="{c}" text-anchor="{a}"{" font-family=%sMenlo,monospace%s"%(chr(34),chr(34)) if mono else ""}>{s}</text>')
def box(x,y,w,h,c,t,sub=()):
    fg="#222" if c=="test" else "#fff"
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{C[c]}" stroke="{"#777" if c=="test" else C[c]}" stroke-width="2"{" stroke-dasharray=%s7 5%s"%(chr(34),chr(34)) if c=="test" else ""}/>')
    yy=y+h/2-(18+18*len(sub))/2+14; txt(x+w/2,yy,t,17,700,fg,"middle")
    for s in sub: yy+=19; txt(x+w/2,yy,s,13.5,400,fg,"middle")
def wire(pts,label="",at=None,a="middle",both=False):
    o.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="none" stroke="#333" stroke-width="2.2" marker-end="url(#a)"/>')
    if label:
        x,y=at or ((pts[0][0]+pts[1][0])/2,pts[0][1]-7); txt(x,y,label,13.5,400,"#222",a,True)
def dot(x,y): o.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#333"/>')
txt(60,48,"What is wired up today",28,700)
txt(60,76,"Two separate designs. The engine is not connected to the chip's pins yet. Numbers in [ ] are how many wires.",16,400,"#555")

# ---- 1: the chip top
txt(60,126,"1. The chip as it stands: a UART transmitter (src/project.v). This is what went through layout.",20,700)
for y,h,t,s in((160,70,"ui_in [8]",["data byte"]),(290,150,"uio_in [3]",["0: send","1: load low byte","2: load high byte"])): box(60,y,190,h,"pin",t,s)
box(420,290,230,150,"reg","Synchroniser",["3 flip-flops per pin","plus rising-edge detect"])
box(830,250,230,110,"reg","Bit-time register",["16 bits, starts at 521","(115,200 baud)"])
box(1220,160,270,280,"real","uart_tx",["10-bit shift register","bit-time counter","bits-left counter"])
box(1610,190,174,70,"pin","uo_out[0]",["serial out"]); box(1610,340,174,70,"pin","uo_out[1]",["busy"])
wire([(250,195),(1214,195)],"data [8]",(1140,188))
wire([(945,195),(945,244)],"byte to load [8]",(957,226),"start"); dot(945,195)
wire([(250,365),(414,365)],"strobes [3]")
wire([(650,330),(824,330)],"load low/high [2]")
wire([(650,410),(1214,410)],"start [1]")
wire([(1060,305),(1214,305)],"div [16]")
wire([(1490,225),(1604,225)],"tx"); wire([(1490,375),(1604,375)],"busy")
txt(60,476,"clk and rst_n go to every flip-flop. Not used: uo_out[7:2] (held at 0), uio[7:3], and all uio outputs (switched off).",15,400,"#555")

# ---- 2: the engine
Y=530
txt(60,Y,"2. The new pin engine (src/pin_sync.v, src/pin_engine.v). Simulated and size-estimated only.",20,700)
txt(60,Y+26,"Solid boxes are real hardware designs. Dashed boxes are stand-ins inside the test program that still have to be built.",15,400,"#555")
ex,ey,ew,eh=760,Y+190,360,470
box(ex,ey,ew,eh,"real","pin_engine",["runs one instruction per clock","","program counter, x and y","send and receive shift registers","deadline timer","CRC and parity","pin drive registers","","373 flip-flops"])
box(ex-300,Y+60,300,80,"test","Program memory",["256 x 16 bits"]); box(ex+ew,Y+60,300,80,"test","Transducer table",["64 entries x 9 bits"])
wire([(ex+60,ey),(ex+60,Y+115),(ex+6,Y+115)],"imem_addr [8]",(ex+72,ey-28),"start")
wire([(ex-150,Y+140),(ex-150,Y+165),(ex+30,Y+165),(ex+30,ey-6)],"ir [16]",(ex-60,Y+159))
wire([(ex+ew-60,ey),(ex+ew-60,Y+115),(ex+ew-6,Y+115)],"xd_index [6]",(ex+ew-72,Y+136),"end")
wire([(ex+ew+150,Y+140),(ex+ew+150,Y+165),(ex+ew-30,Y+165),(ex+ew-30,ey-6)],"xd_entry [9]",(ex+ew+60,Y+159))
# left
box(60,Y+190,200,90,"test","Outside pins",["model of the other","device"])
box(400,Y+190,200,90,"reg","pin_sync",["3 flip-flops per pin","48 in total"])
wire([(260,Y+235),(394,Y+235)],"pins [16]")
wire([(600,Y+218),(ex-6,Y+218)],"sync1 [16]"); wire([(600,Y+258),(ex-6,Y+258)],"sync2 [16]")
box(400,Y+320,200,80,"test","Settings loader",["7 writes at start"]); wire([(600,Y+350),(ex-6,Y+350)],"cfg_addr [3]"); wire([(600,Y+385),(ex-6,Y+385)],"cfg_wdata [32]"); 
wire([(500,Y+400),(500,Y+420),(ex-6,Y+420)],"cfg_we",(ex-80,Y+413))
box(400,Y+450,200,80,"test","Clock counter",["31 bits, plus run"]); wire([(600,Y+475),(ex-6,Y+475)],"ticks [31]"); wire([(600,Y+510),(ex-6,Y+510)],"run")
box(400,Y+570,200,80,"test","Flags between engines",["held at 0 in the replay"]); wire([(600,Y+590),(ex-6,Y+590)],"evt [8]"); wire([(ex,Y+625),(606,Y+625)],"set, clr [8+8]")
# right
rx=1340
box(rx,Y+190,260,90,"test","Pin routing",["which engine drives which pin"]); wire([(ex+ew,Y+218),(rx-6,Y+218)],"pout [16] value"); wire([(ex+ew,Y+258),(rx-6,Y+258)],"poe [16] drive on/off")
box(rx,Y+320,260,115,"test","Send queue (FIFO)",["host to engine"]); wire([(rx,Y+340),(ex+ew+6,Y+340)],"tx_data [32]"); wire([(rx,Y+378),(ex+ew+6,Y+378)],"tx_valid"); wire([(ex+ew,Y+416),(rx-6,Y+416)],"tx_pop")
box(rx,Y+465,260,85,"test","Receive queue (FIFO)",["engine to host"]); wire([(ex+ew,Y+490),(rx-6,Y+490)],"rx_data [32]"); wire([(ex+ew,Y+528),(rx-6,Y+528)],"rx_push")
box(rx,Y+580,260,75,"test","Status checks",["missed deadline, stopped, step done"]); wire([(ex+ew,Y+618),(rx-6,Y+618)],"late, halted, retire")
wire([(rx+260,Y+235),(1700,Y+235),(1700,Y+700),(160,Y+700),(160,Y+286)],"driven pins, back to the other device (live in the simulator; the Verilog replay uses recorded pins)",(880,Y+693))
txt(60,Y+738,"clk and rst_n go to pin_sync and pin_engine. Not started: the RISC-V core, its memory, the host SPI port, and engines 2 and 3.",15,400,"#555")
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1844 1300" font-family="Helvetica,Arial,sans-serif"><defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs><rect width="1844" height="1300" fill="#fff"/>{"".join(o)}</svg>'
pathlib.Path(__file__).with_name("wiring.svg").write_text(svg)
