// Loads the firmware, writes frames into the shared memory at 10 Mbit/s with sending traffic at the same time, saves the replies.
#include "Vserv_mem.h"
#include <vector>
#include <cstdio>
#include <cstdlib>
using namespace std; int main(int c,char**v){Vserv_mem*m=new Vserv_mem;long t=0;auto clk=[&]{m->clk=0;m->eval();m->clk=1;m->eval();t++;};
 m->rst_n=0;m->run=0;clk();clk();m->rst_n=1;m->h_stb=0;m->in_valid=0;m->commit=0;m->rewind=0;m->sent_set=0;m->out_room=1;
 vector<unsigned>fw;FILE*f=fopen(v[1],"r");unsigned x;while(fscanf(f,"%x",&x)==1)fw.push_back(x);fclose(f);
 for(size_t i=0;i<fw.size();i++){m->h_stb=1;m->h_a=i;m->h_d=fw[i];do{m->clk=0;m->eval();m->clk=1;m->eval();}while(!m->h_ack);m->h_stb=0;clk();}
 m->run=1;for(int i=0;i<2000;i++)clk();
 bool busy=atoi(v[3]);f=fopen(v[2],"r");int n;long maxin=0,maxout=0,rf=0,fe=0;
 // busy: a second, unrelated frame keeps being written while SERV works (dropped at the end by never committing)
 auto step=[&](){static int ph=0;static long w=0,o=0;if(busy){if(ph==0)m->in_valid=1,m->in_data=0xEEEEEEEE;ph=(ph+1)%192;}
  m->clk=0;m->eval();bool pop=m->in_pop;if(m->in_valid&&!pop){w++;if(w>maxin)maxin=w;}else w=0;if(m->sending&&m->out_room&&!m->out_push){o++;if(o>maxout)maxout=o;}else o=0;rf+=m->rf_busy;fe+=m->fetch;m->clk=1;m->eval();if(pop)m->in_valid=0;t++;};
 while(fscanf(f,"%d",&n)==1){bool b=busy;busy=false;for(int i=0;i<200;i++)step();
  bool keep=n>0;n=abs(n);for(int i=0;i<n;i++){if(fscanf(f,"%x",&x)!=1)return 1;m->in_valid=1;m->in_data=x;while(m->in_valid)step();}
  if(!keep){m->rewind=1;clk();m->rewind=0;for(int i=0;i<20;i++)clk();busy=b;continue;}   // CRC was wrong: written but never handed over
  m->commit=1;clk();m->commit=0;busy=b;long t0=t,first=-1;vector<unsigned>out;int room=4;long done=0;int gap=0;
  while(t-t0<60000){m->out_room=gap==0;step();if(m->out_push){if(first<0)first=t-t0;out.push_back(m->out_data);gap=192;}if(gap)gap--;
   if(first>=0&&!m->sending&&!done){done=t;m->sent_set=1;clk();m->sent_set=0;}if(done&&t-done>3000)break;if(first<0&&t-t0>30000)break;}
  // the unrelated traffic went into the other slot; start that slot again
  busy=false;while(m->in_valid)step();printf("%ld",first);for(unsigned y:out)printf(" %08x",y);puts("");busy=b;
  if(b){/* model limitation: rewind is not wired in this bench, so reset for the next frame */m->run=0;m->rst_n=0;clk();clk();m->rst_n=1;m->run=1;for(int i=0;i<2000;i++)clk();}}
 fprintf(stderr,"clocks %ld, longest wait: packet write %ld, packet read %ld; register clash %d; register use %.1f%%\n",t,maxin,maxout,m->clash,100.0*rf/t);}
