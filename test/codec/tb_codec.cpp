// Codec tests. Times in ns; clock 60 MHz. Usage: Vcodec tol|loop|wave ...
#include "Vcodec_bench.h"
#include "verilated.h"
#include "tables.h"
#include <vector>
#include <random>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <string>
using namespace std; typedef vector<int> V; static const double T=1000/60.0;
struct Edge{double t;int v;};
struct D{ Vcodec_bench*m=new Vcodec_bench; unsigned crc=0,poly,init,res; bool crcfix=true;
 void comb(){m->crc_ok=crc==res;m->crc_lsb=crc&1;m->eval();}
 void lo(int pads){m->clk=0;m->pads=pads;comb();}
 void hi(int pads){m->pads=pads;comb();unsigned c=crc;if(m->crc_init)c=init;else if(m->crc_en)c=(crc>>1)^(((crc^m->crc_b)&1)?poly:0);m->clk=1;m->eval();crc=c;comb();}
 void cfg(int a,unsigned d){m->cfg_we=1;m->cfg_a=a;m->cfg_d=d;lo(0);hi(0);m->cfg_we=0;}
 void init_(Pr&p,bool rx,int gain){poly=p.poly;init=p.init;res=p.res;m->rst_n=0;m->tx_valid=0;m->cfg_we=0;m->t_we=0;lo(0);hi(0);lo(0);m->rst_n=1;hi(0);
  for(int i=0;i<64;i++){m->t_we=1;m->t_a=i;m->t_d=(rx?p.rt:p.tt)[i];lo(0);hi(0);}m->t_we=0;cfg(1,p.c1);cfg(2,gain>=0?(p.c2&~(7u<<11))|(gain&7)<<11:p.c2);unsigned c=rx?p.r0:p.t0;cfg(0,c);}
};
// One simulated 10BASE-T receive run. Returns bad frames.
static int tol(int gain,double J,double err,double duty,bool pos,int frames,int len,int kind,unsigned seed){
 mt19937 r(seed);D d;d.init_(PR[0],true,gain);uniform_real_distribution<double>U(-1,1);double t=0,start=1000+fabs(U(r))*50,bit=100/(1+err);vector<Edge>e;vector<V>want;double t0=start;
 for(int f=0;f<frames;f++){V b(len);for(auto&x:b)x=r()&255;if(f%3==1)fill(b.begin(),b.end(),f&1?0:255);if(f%3==2)fill(b.begin(),b.end(),0x55);
  b[0]=f&255;b[1]=f>>8;   // serial number, so a lost frame cannot match a later twin
  unsigned c=~0u;for(int x:b)for(int i=0;i<8;i++)c=(c>>1)^(((c^(x>>i))&1)?0xEDB88320:0);c=~c;V all(7,0x55);all.push_back(0xD5);V body=b;for(int i=0;i<4;i++)body.push_back(c>>8*i&255);for(int x:body)all.push_back(x);want.push_back(body);
  int lv=0;double te=t0;long n=0;auto to=[&](int v,double at){if(v!=lv){double j=kind==0?U(r)*J:(r()&1?J:-J);e.push_back({at+j,v});lv=v;}};
  for(int x:all)for(int i=0;i<8;i++){int q=x>>i&1;to(!q,t0+n*bit);to(q,t0+n*bit+bit/2);n++;}
  te=t0+n*bit;to(1,te);e.push_back({te+300,0});lv=0;t0=te+300+9600+fabs(U(r))*100;}
 size_t k=0;int v=0,hold=0;vector<V>got;V cur;vector<bool>okv;auto at=[&](double x){while(k<e.size()&&e[k].t<=x){v=e[k].v;k++;}return v;};
 for(long c=0;c*T<t0;c++){double tp=c*T+start-900;int a=at(tp+T*0.5+(duty-0.5)*T);d.lo(pos?hold:a);
  // negative edge first, then the positive edge that ends this clock
  int b=at(tp+T);d.hi(b);hold=b;if(d.m->rx_push){int w=d.m->rx_word;if(w>>8&1){got.push_back(cur);okv.push_back(w>>9&1);cur.clear();}else cur.push_back(w&255);}}
 int good=0;size_t g=0;for(auto&w:want)for(size_t i=g;i<got.size();i++)if(okv[i]&&got[i]==w){good++;g=i+1;break;}
 // a frame that passes its check but was never sent would be the worst possible result
 for(size_t i=0;i<got.size();i++)if(okv[i]&&find(want.begin(),want.end(),got[i])==want.end())fprintf(stderr,"ACCEPTED A WRONG FRAME: %zu bytes, starts %02x %02x %02x\n",got[i].size(),got[i][0],got[i].size()>1?got[i][1]:0,got[i].size()>2?got[i][2]:0);
 delete d.m;return frames-good;}
static vector<pair<int,int>> sendall(Pr&p,V words,int*under,int gapEvery){D d;d.init_(p,false,-1);vector<pair<int,int>>w;size_t i=0;int idle=0;
 while(idle<60){d.m->tx_valid=i<words.size()&&!gapEvery;d.m->tx_word=i<words.size()?words[i]:0;d.lo(0);bool pop=d.m->tx_pop;d.hi(0);if(pop)i++;w.push_back({d.m->on,d.m->o});idle=d.m->busy?0:idle+1;if(i==0&&w.size()>200)break;}*under=d.m->err;delete d.m;return w;}
int main(int c,char**v){Verilated::commandArgs(c,v);string m=v[1];
 if(m=="tol"){int gain=atoi(v[2]);double J=atof(v[3]),e=atof(v[4]),du=atof(v[5]);int pos=atoi(v[6]),n=atoi(v[7]),len=atoi(v[8]),kind=atoi(v[9]);printf("%d\n",tol(gain,J,e,du,pos,n,len,kind,atoi(v[10])));}
 if(m=="max"){ // largest value with no bad frames: max gain pos duty err0 kind len  -> jitter
  int gain=atoi(v[2]),pos=atoi(v[3]);double du=atof(v[4]),e=atof(v[5]);int kind=atoi(v[6]),len=atoi(v[7]),n=atoi(v[8]);double J=0;for(double j=0;j<=25;j+=0.5){int b=0;for(int s=1;s<=3&&!b;s++)b=tol(gain,j,e,du,pos,n,len,kind,s);if(b)break;J=j;}printf("%.1f\n",J);}
 if(m=="maxerr"){int gain=atoi(v[2]);double J=atof(v[3]);int len=atoi(v[4]),n=atoi(v[5]);double sg=atof(v[6]);double E=0;for(double e=0;e<=0.12;e+=0.0025){int b=0;for(int s=1;s<=3&&!b;s++)b=tol(gain,J,sg*e,0.5,0,n,len,1,s);if(b)break;E=e;}printf("%.2f\n",E*100);}
 if(m=="wave"){V w;for(int i=2;i<c;i++)w.push_back(strtol(v[i],0,16));int u;for(auto&x:sendall(PR[0],w,&u,0))printf("%d%d%d\n",x.first,x.second&1,x.second>>1);fprintf(stderr,"underrun=%d\n",u);}
 if(m=="loop"){mt19937 r(5);int bad=0;for(int q=0;q<3;q++){Pr&p=PR[q];int ok=0,N=300;for(int f=0;f<N;f++){V b(1+r()%64),w;for(auto&x:b)x=f%4==0?255:f%4==1?0:r()&255;
   if(q==0){for(int i=0;i<7;i++)w.push_back(0x155);w.push_back(0x1D5);}if(q==1){w.push_back(0x180);w.push_back(0x1C3);}for(int x:b)w.push_back(x);w.push_back(0x200);int u;auto s=sendall(p,w,&u,0);
   D d;d.init_(p,true,-1);V g;int oks=-1;int idle=q==1?1:q==2?1:0;for(int i=0;i<40;i++){d.lo(idle);d.hi(idle);}auto put=[&](int x){d.lo(x);d.hi(x);if(d.m->rx_push){int y=d.m->rx_word;if(y>>8&1){if(oks<0)oks=y>>9&1;}else if(oks<0)g.push_back(y&255);}};
   for(auto&x:s)put(x.first?x.second:idle);for(int i=0;i<400;i++)put(idle);
   V want=b;if(q==1)want.insert(want.begin(),0xC3);int cn=(p.c2&31)+1;if(oks==1&&(int)g.size()==(int)want.size()+cn/8&&equal(want.begin(),want.end(),g.begin())&&!u)ok++;else if(ok==f)printf("%s first bad frame %d len %zu got %zu ok %d under %d\n",p.n,f,want.size(),g.size(),oks,u);delete d.m;}
   printf("%s loopback %d/%d\n",p.n,ok,N);bad+=N-ok;}return bad!=0;}
}
