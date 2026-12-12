                                                        /*\|/*/
                                                       /*-(*)-*/
                                                        /*/|\*/
                                                   int  printf (const
                                                 char*   ,...),getchar(
                                               void ), atoi(const char*);
                                             void*malloc ( unsigned long),*
                                           calloc(unsigned long,unsigned long
                                         ),*realloc(void *,unsigned long),free(
                                       void*);int n,m,L,K,O,I[256],*a[140],*b[140
                                     ],*w[140],*p[140],N[140],E[140],C[140],s[140],
                                   *H,*J,B[32][32],M,*X;char F[64][32][32],Q[64][32][
                                 32];long long*Y;void e(int g,int u,int v,int x){if(E[g
                                            ]==C[g]){C[g ]=C[g]* 2+16;a[g ]=
                                          realloc(a[g],4L*C[g]);b[g]=realloc(b
                                        [g],4L*C[g]);w[g]=realloc(w[g],4L*C[g]);
                                      }a[g][E[g]]=u; b[g][E[g]]=v;w[g][E[g]++]=x;}
                                    void c (int g){int x ,i;H=calloc ( N[g]+2 ,4);J=
                                  malloc(8L*E[g]+4);for(i=0;i<E[g];i++)H[a[g][i]+2]++,
                                H[b[g][i]+2]++;for(x=0;x<=N[g];x++)H[x+1]+=H[x];for(i=0;
                              i<E[g];i++)J[H[a[g] [i]+1]++]=i,J[H[b[g][i]+1]++]=i;}void z(
                            int g){free(a[g]);free(b[g]);free(w[g]);free(p[g]);a[g]=b[g]=w[g
                          ]=p[g]=0;N[g]=E[g]=C[g]=0;}void k(int g,int r){int x,y,i,t,d,*o,*q;c
                        (g);o=calloc(N[g],4);q=malloc(4L*N[g]);for(i=0;i<4*s[g];i++)if(p[g][i]>=
                      0)o[p[g][i]]=1;for(x=0;x<N[g];x++)q[x]=o[x]||H[x+1]-H[x]>2?N[r]++:-1;for(x=0
                                     ;x<N[g];x++)if(q[x]>=0)for(i=H[x];i<H[x+1];i++
                                   ){t=J[i];y=a[g][t]^b[g][t]^x;d=w[g][t];while(q[y]<
                                 0&&H[y+1]-H[y]==2){t=J[H[y]]==t?J[H[y]+1]:J[H[y]];d+=w
                               [g][t];y^=a[g][t]^b[g][t];}if(q[y]>=0&&x<y)e(r,q[x],q[y],d
                             );}s[r]=s[g];p[r]=malloc(16L*s[g]);for(i=0;i<4*s[g];i++)p[r][i
                           ]=p[g][i]<0?-1:q[p[g][i]];free( H);free(J) ;free(o);free(q);z(g);}
                         void t(int l,int g){int x,y,i;s[g]=m;N[g]=m*m;for(y=0;y<m;y++)for(x=0;
                       x<m;x++)if(Q[l][y][x]==46){if(x+1<m&&Q[l][y][x+1]==46)e(g,y*m+x,y*m+x+1,1)
                     ;if(y+1<m&&Q[l][y+1][x]==46)e(g,y*m+x,y*m+x+m,1);}p[g]=malloc(16*m);for(i=0;i<
                   m;i++)p[g][i]=Q[l][0][i]-46?-1:i,p[g][m+i]=Q[l][i][m-1]-46?-1:i*m+m-1,p[g][2*m+i]=
                 Q[l][m-1][i]-46?-1:m*m-m+i,p[g][3*m+i]=Q[l][i][0]-46?-1:i*m;}int u(int l,int i,int j){
               return O+I[F[l][i][j]];}void h(int l,int g){int i,j,o,S=s[O],q,v,r,x,y;for(i=0;i<n;i++)for
             (j=0;j<n;j++){q=u(l,i,j);B[i][j]=N[g];for(o=0;o<E[q];o++)e(g,a[q][o]+N[g],b[q][o]+N[g],w[q][o]
           );N[g]+=N[q];}for(i=0;i<n;i++)for(j=0;j<n;j++)for(q=u(l,i,j),o=0;o<S;o++){if(j+1<n&&p[q][S+o]>=0&&
                              p[v=u(l,i,j+1)][3*S+o]>=0)e(g,p[q][S+o]+B[i][j],p[v][3*S+o]+
                            B[i][j+1],1);if(i+1<n&&p[q][2*S+o]>=0&&p[v=u(l,i+1,j)][o]>=0)e(g
                          ,p[q][2*S+o]+B[i][j],p[v][o]+B[i+1][j],1);}s[g]=S*n;p[g]=malloc(16L*
                        S*n);for(i=0;i<n;i++)for(o=0;o<S;o++)for(r=0;r<4;r++){y=r==0?0:r==2?n-1:
                      i;x=r==1?n-1:r==3?0:i;q=u(l,y,x);v=p[q][r*S+o];p[g][r*S*n+i*S+o]=v<0?-1:v+B[
                    y][x];}}void P(long long k,int v){int q=M++;while(q&&Y[(q-1)/2]>k)Y[q]=Y[(q-1)/2
                  ],X[q]=X[(q-1)/2],q=(q-1)/2;Y[q]=k;X[q]=v;} long long d(int g){int x,i,q,r,o,S=s[g];
                long long k,_;char*D,*T;c(g);Y=malloc(8L*(2*E[g]+N[g]+1));X=malloc(4L*(2*E[g]+N[g]+1));D
              =calloc(N[g],1);T=calloc(N[g],1);for(i=0;i<S;i++){if(p[g][3*S+i]>=0)P(0,p[g][3*S+i]);if(p[g]
            [S+i]>=0)T[p[g][S+i]]=1;}while(M){k=Y[0];x=X[0];_=Y[--M];o=X[M];for(q=0;(r=2*q+1)<M;q=r){if(r+1<
          M&&Y[r+1]<Y[r])r++;if(Y[r]>=_)break;Y[q]=Y[r];X[q]=X[r] ;}Y[q]= _;X[q]= o;if(!D[ x]){D[x]=1;if(T[x])
        return k;for(i=H[x];i<H[x+1];i++)if(!D[r=a[g][J[i]]^b[g][J[i]]^x])P(k+w[g][J[i]],r);}}return-1;}int main
      (int A,char**V){int c,i=0,r=-1,v=0,_=0,q=0,j,o;char l[4096];K=A>1 ?atoi(V[1]):9;while((c=getchar())!=-1||i){
    if(c==10||c==-1){for(j=0;j<i&&l[j]-34;j++);if(j<i)I[l[j+1]]=r=L++,v=_=0;else if(i){if(!_)_=1,q=0,v++;for(j=0;j<i
  ;j++)(v<2?F:Q)[r][q][j]=l[j];v<2?(n=i):(m=i);q++;}else _=0;i=0;if(c==-1)break;}else if(c-13&&c-32)l[i++]=c;}for(c=0;
c<L;c++)t(c,130),k(130,c);for(j=1;j<K;j++){O=(j-1)%2*64;o=64-O;for(c=0;c<L;c++)h(c,130),k(130,o+c);for(c=0;c<L;c++)z(O+c
                                                );}O= (K+1)%2*64;printf(
                                                "%lld\n", K?(h(0,131),d(
                                                131)) :d(0)); return 0;}
                                               /*======================*/
                                                 /*\  MERRY  XMAS  /*/
                                                  /*________________*/
