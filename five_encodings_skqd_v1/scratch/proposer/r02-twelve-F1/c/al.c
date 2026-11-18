#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define NP 13
typedef struct {int type,a,pa,b,pb,t,cost;} G;
G gs[600]; int ng=0;
int TC=4, LIMIT; long nodes=0, nsol=0, maxsol=20;
int seq[40];
static int rankv(const int *c,const int *b){
  int cols[8]; int n=0; int ONE=(1<<NP)-1;
  for(int t=0;t<7;t++){int m=0; for(int i=0;i<NP;i++) if(((c[i]^b[i])>>t)&1) m|=1<<i; if(m&1) m^=ONE; cols[n++]=m;}
  int basis[8],nb=0;
  for(int k=0;k<n;k++){int x=cols[k]; for(int j=0;j<nb;j++){ if((x^basis[j])<x) x^=basis[j];} if(x){ basis[nb++]=x; /* keep sorted desc for proper reduction */ for(int j=nb-1;j>0&&basis[j]>basis[j-1];j--){int tmp=basis[j];basis[j]=basis[j-1];basis[j-1]=tmp;} } }
  return nb;
}
static inline int apply(int x, const G*g){
  if(g->type==0){ if((x>>g->a)&1) x^=1<<g->t; }
  else { if((((x>>g->a)&1)^g->pa) && (((x>>g->b)&1)^g->pb)) x^=1<<g->t; }
  return x;
}
static int commute(const G*g1,const G*g2){
  int c1=(1<<g1->a)|(g1->type?1<<g1->b:0), c2=(1<<g2->a)|(g2->type?1<<g2->b:0);
  return !((c2>>g1->t)&1) && !((c1>>g2->t)&1);
}
void dfs(int *c,int *b,int depth,int cost,int last){
  nodes++;
  int r=rankv(c,b);
  int d=c[0]^b[0];
  if(r==0){
    int lin=__builtin_popcount(d)-1;
    if(cost+lin<=LIMIT){ nsol++; if(nsol<=maxsol){ printf("SOL cost %d (+%d lin) d=%d:",cost,lin,d); for(int k=0;k<depth;k++){G*g=&gs[seq[k]]; if(g->type==0) printf(" cx(%d,%d)",g->a,g->t); else printf(" T(%s%d,%s%d,%d)",g->pa?"!":"",g->a,g->pb?"!":"",g->b,g->t);} printf(" | c:"); for(int i=0;i<NP;i++) printf(" %d",c[i]); printf("\n"); fflush(stdout);} }
    return;
  }
  if(cost + r*TC > LIMIT) return;
  int nc[NP],nb2[NP];
  for(int k=0;k<ng;k++){
    G*g=&gs[k];
    if(cost+g->cost>LIMIT) continue;
    if(last>=0){ if(k==last) continue; if(commute(&gs[last],g) && k<last) continue; }
    for(int i=0;i<NP;i++){nc[i]=apply(c[i],g); nb2[i]=apply(b[i],g);}
    seq[depth]=k;
    dfs(nc,nb2,depth+1,cost+g->cost,k);
    if(nsol>=maxsol) return;
  }
}
int main(int argc,char**argv){
  LIMIT=atoi(argv[1]); TC=atoi(argv[2]);
  for(int a=0;a<7;a++)for(int t=0;t<7;t++) if(a!=t){G g={0,a,0,0,0,t,1}; gs[ng++]=g;}
  for(int a=0;a<7;a++)for(int b=a+1;b<7;b++)for(int pa=0;pa<2;pa++)for(int pb=0;pb<2;pb++)for(int t=0;t<7;t++) if(t!=a&&t!=b){G g={1,a,pa,b,pb,t,TC}; gs[ng++]=g;}
  char tg[8]; int c[NP],b[NP];
  while(scanf("%7s",tg)==1){
    for(int i=0;i<NP;i++) scanf("%d",&c[i]);
    for(int i=0;i<NP;i++) scanf("%d",&b[i]);
    nodes=0; nsol=0;
    printf("toggle %s\n",tg); fflush(stdout);
    dfs(c,b,0,0,-1);
    printf("  nodes %ld sols %ld\n",nodes,nsol); fflush(stdout);
  }
}
