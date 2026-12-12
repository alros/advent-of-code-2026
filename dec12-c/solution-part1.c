                                                            /*\|/*/
                                                           /*-(*)-*/
                                                            /*/|\*/
                                                           int printf
                                                         (const  char*,
                                                       ...),getchar(void)
                                                     ,atoi(const    char*);
                                                   void*malloc(unsigned long)
                                                 ,*calloc(unsigned long, /*~~*/
                                               unsigned  long) ,* realloc( void*,
                                             unsigned long ),free (void* ) ;typedef
                                           long long G;int n,m,L,K,O,I[256],*a[140],*
                                         b[140],*Z[140],*U[140],N[140],E[140],P[140],C[
                                       140],D[140],*H,*J,B[64][64],M,*X;G*w[140],*W[140],
                                     S[140],*Y;char F[64 ][64][64],Q[64][64][64];void e(int
                                   g,int u,int v,G x){if (E[g]==C [g]){C[ g]=C[g] *2+16;a[g]=
                                 realloc(a[g],4L*C[g]);b[g]=realloc(b[g],4L*C[g]);w[g]=realloc(
                                                    w[g],8L*C[g]);}a[g][E[g]
                                                  ]=u;b[g][E[g]]=v;w[g][E[g]++
                                                ]=x;}void f(int g,int s,G o, int
                                              v){if(P[g]==D[g]){D[g]=D[g]*2+16;Z[g
                                            ]=realloc(Z[g],4L*D[g]);U[g]=realloc(U[g
                                          ],4L*D[g]);W[g]=realloc(W[g],8L*D[g]);}Z[g][
                                        P[g]]=s;W[g][P[g]]=o; U[g][P[g]++]=v;}void c(int
                                      g){int x,i;H=calloc(N[g]+2,4); J=malloc(8L*E [g]+4);
                                    for(i=0;i<E[g];i++)H[a[g][i]+2]++,H[b[g][i]+2]++;for(x=0
                                  ;x<=N[g];x++)H[x+1]+=H[x];for (i=0;i<E[g];i++)J[H[a[g][i]+1]
                                ++]=i,J[H[b[g][i]+1]++]=i;} void z(int g){free(a[g]);free(b[g]);
                              free(w[g]);free(Z[g]);free(U[g]);free(W[g]);a[g]=b[g]=Z[g]=U[g]=0;w[
                            g]=W[g]=0;N[g]=E[g]=P[g]=C[g]=D[g]=0;}int R(int*p,int x){while(p[x]-x)x=
                          p[x]=p[p[x]];return x;}void k(int g,int r){int x,y,i,t,j,*o,*q,*d,*h,l=0,*p;
                        G v;char*s;c(g);o=calloc(N[g],4);q=malloc(4L*N[g]);d=malloc(4L*N[g]);h=malloc(4L
                      *N[g]);s=calloc(E[g]+1,1);for(i=0;i<P[g];i++)o[U[g][i]]=1;for(x=0;x<N[g];x++)if((d[x
                                             ] =H[x+1] -H[x])== 1&&!o[x] )h[l++]=x;
                                           while(l)for(x=h[--l],i=H[x];i<H[x+1];i++ )
                                         if(!s[t=J[i]]){s[t]=1;d[x]--;if(--d[y=a[g][t]^
                                       b[g][t]^x]==1&&!o[y])h[l++]=y;}for(x=0;x<N[g];x++)
                                     q[x]=o[x]||d[x]>2?N[139]++:-1;for(x=0;x<N[g];x++)if(q[
                                   x]>=0)for(i=H[x];i<H[x+1];i++)if(!s[t=J[i]]){y=a[g][t]^b[g
                                 ][t]^x;v=w[g][t];while(q[y]<0){for(j=H[y];s[J[j]]||J[j]==t;j++
                               );t=J[j];v+=w[g][t];y^=a[g][t]^b[g][t];}if(x<y)e(139,q[x],q[y],v);
                             }free(d);free(h);free(H);free(J);p=malloc(4L*N[139]+4);d=calloc(N[139]
                           +1,4);h=malloc(4L*N[139]+4);for(x=0;x<N[139];x++)p[x]=x;for(i=0;i<E[139];i
                         ++)p[R(p,a[139][i])]=R(p,b[139][i]);for(i=0;i<P[ g];i++)d [R(p,q[U[g][i]])]++;
                       for(x=0;x<N[139];x++)h[x]=d[R(p,x)]>1?N[r]++:-1;for(i=0;i<E[139];i++)if(h[a[139][i
                     ]]>=0)e(r,h[a[139][i]],h[b[139][i]],w[139][i]);for(i=0;i<P[g];i++)if(h[q[U[g][i]]]>=0)
                   f(r,Z[g][i],W[g][i],h[q[U[g][i]]]);S[r]=S[g];free(o);free(q);free(d);free(h);free(p);free(
                 s);z(139);z(g);}void t(int l,int g){int x,y,i,r;S[g]=m;N[g]= m*m;for(y=0;y<m;y++)for(x=0;x<m;x
               ++)if(Q[l][y][x]==46){if(x+1<m&&Q[l][y][x+1]==46)e(g,y*m+x,y*m+x+1,1);if(y+1<m&&Q[l][y+1][x]==46)e
             (g,y*m+x,y*m+x+m,1);}for(i=0;i<4*m;i++){x=i%m;y=i/m;r=y==2?m-1:y%2?x:0;y=y==1?m-1:y==3?0:x;if(Q[l][r][
           y]==46)f(g,i/m,x,r*m+y);}}void T(int g,int s,int*l,int*h){int i=0;while(i<P[g]&&Z[g][i]<s)i++;*l=i;while(i
                                      <P[g]&&Z[g][i]==s)i++;*h=i;}void _(int g,int p,int s
                                    ,int x,int q,int r,int y){int i,l,j,h;T(p,s,&i,&l);T(q,r
                                  ,&j,&h);while(i<l&&j<h)W[p][i]<W[q][j]?i++:W[p][i]>W[q][j]?j
                                ++:(e(g,U[p][i++]+x,U[q][j++]+y,1),0);}int u(int l,int i,int j){
                              return O+I[F[l][i][j]];}void h(int l,int g){int i,j,o,q,r,x,y;G s=S[
                            O];S[g]=s*n;for(i=0;i<n;i++)for(j=0;j<n;j++){q=u(l,i,j);B[i][j]=N[g];for
                          (o=0;o<E[q];o++)e(g,a[q][o]+N[g],b[q][o]+N[g],w[q][o]);N[g]+=N[q];}for(i=0;i
                        <n;i++)for(j=0;j<n;j++){if(j+1<n)_(g,u(l,i,j),1,B[i][j],u(l,i,j+1),3,B[i][j+1]);
                      if(i+1<n)_(g,u(l,i,j),2,B[i][j],u(l,i+1,j),0,B[i+1][j]);}for(r=0;r<4;r++)for(o=0;o<n
                    ;o++){y=r==0?0:r==2?n-1:o;x=r==1?n-1:r==3?0:o;q=u(l,y,x);T(q,r,&i,&j);for(;i<j;i++)f(g,r
                  ,W[q][i]+o*s,U[q][i]+B[y][x]);}}void V(G k,int v){int q=M++;while(q&&Y[(q-1)/2]>k)Y[q]=Y[(q-
                1)/2],X[q]=X[(q-1)/2],q=(q-1)/2;Y[q]=k;X[q]=v;}G d(int g){int x,i,q ,r,o;G k,j;char*s,*t;c(g);Y=
              malloc(8L*(2*E[g]+P[g]+1));X=malloc(4L*(2*E[g]+P[g]+1));s=calloc(N[g],1);t=calloc(N[g],1);for(i=0;i<
            P[g];i++){if(Z[g][i]==3)V(0,U[g][i]);if(Z[g][i]==1)t[U[g][i]]=1;}while(M){k=Y[0];x=X[0];j=Y[--M];o=X[M];
          for(q=0;(r=2*q+1)<M;q=r){if(r+1<M&&Y[r+1]<Y[r])r++;if(Y[r]>=j)break;Y[q]=Y[r];X[q]=X[r];}Y[q]=j;X[q]=o;if(!s
        [x]){s[x]=1;if(t[x])return k;for(i=H[x];i<H[x+1];i++)if(!s[r=a[g][J[i]]^b[g][J[i]]^x])V(k+w[g][J[i]],r);}}return
      -1;}int main(int x,char**y){int c,i=0,r=-1,v=0,s=0,q=0,j,o;char l[4096];K=x>1?atoi(y[1]):9;while((c=getchar())!=-1||
    i){if(c==10||c==-1){for(j=0;j<i&&l[j]-34;j++);if(j<i)I[l[j+1]]=r=L++,v=s=0;else if(i){if(!s)s=1,q=0,v++;for(j=0;j<i;j++)
  (v<2?F:Q)[r][q][j]=l[j];v<2?(n=i):(m=i);q++;}else s=0;i=0;if(c==-1)break;}else if(c -13&&c-32)l[i++]=c;}for(c=0;c<L;c++)t(c,
130),k(130,c);for(j=1;j<K;j++){O=(j-1)%2*64;o=64-O;for(c=0;c<L;c++)h(c,130),k(130,o+ c);for(c= 0;c<L;c ++)z(O+c );}O=(K+1)%2*64;
                                                        printf("%lld\n",
                                                        K?(h (0,131),d (
                                                        131) ): d( 0) );
                                                        return 0;} /*~*/
                                                   /*======================*/
                                                     /*\  MERRY  XMAS  /*/
                                                      /*________________*/
