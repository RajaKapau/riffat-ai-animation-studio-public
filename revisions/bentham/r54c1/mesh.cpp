#include <cmath>
#include <algorithm>
struct V{
 float x,y,z;
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V cross(V a)const{return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 void add(V a){x+=a.x;y+=a.y;z+=a.z;}
 void normalize(){float k=1.f/std::max(1.e-10f,sqrtf(x*x+y*y+z*z));x*=k;y*=k;z*=k;}
};
extern "C" void surface(V*x,int nv,int*t,int n,int*id,int count,V*normal,V*out){
 for(int i=0;i<nv;i++)normal[i]={0,0,0};
 for(int i=0;i<n;i++,t+=3){
   V u=(x[t[1]]-x[t[0]]).cross(x[t[2]]-x[t[0]]);
   for(int k=0;k<3;k++)normal[t[k]].add(u);
 }
 for(int i=0;i<nv;i++)normal[i].normalize();
 for(int i=0;i<count;i++){out[2*i]=x[id[i]];out[2*i+1]=normal[id[i]];}
}
