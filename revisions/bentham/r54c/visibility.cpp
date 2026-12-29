// Perspective triangle-ID raster for geometric visibility at the hip.
#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
struct P{float x,y,z;};
extern "C" void visible(P* x,int nv,int* tri,int n,int* label,float degrees,int size,int* result){
 float a=degrees*.01745329252f,c=cos(a),s=sin(a),scale=size*2.6f/.703f;
 vector<P> pts(nv);vector<float> zbuf(size*size);
 for(int i=0;i<nv;i++){
  float u=x[i].x-.114f,v=x[i].y-.108f,w=x[i].z-1.035f;
  float q=1.f/(2.6f-u*s-v*c);
  pts[i]={size*.5f+(-c*u+s*v)*scale*q,size*.5f-w*scale*q,q};
 }
 for(int i=0;i<n;i++){
  P p=pts[tri[3*i]],b=pts[tri[3*i+1]],d=pts[tri[3*i+2]];
  int l=max(0,int(ceil(min({p.x,b.x,d.x})))),r=min(size-1,int(max({p.x,b.x,d.x})));
  if(l>r)continue;
  int top=max(0,int(ceil(min({p.y,b.y,d.y})))),bot=min(size-1,int(max({p.y,b.y,d.y})));
  if(top>bot)continue;
  float u=b.x-p.x,v=b.y-p.y,w=d.x-p.x,y=d.y-p.y,det=u*y-v*w;
  if(abs(det)<1e-9)continue;
  for(int j=top;j<=bot;j++)for(int k=l;k<=r;k++){
   float f=((k-p.x)*y-(j-p.y)*w)/det,g=((j-p.y)*u-(k-p.x)*v)/det;
   if(f<0||g<0||f+g>1)continue;
   float z=p.z+f*(b.z-p.z)+g*(d.z-p.z);int m=j*size+k;
   if(z>zbuf[m]){zbuf[m]=z;result[m]=label[i];}
  }
 }
}
