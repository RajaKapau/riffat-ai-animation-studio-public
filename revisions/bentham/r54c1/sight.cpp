// For each projected sample, retain the closest external triangle between camera and landmark.
#include <algorithm>
#include <cmath>
#include <vector>
struct P{float x,y,z;};
extern "C" void sight(P* p,int*tri,int*labels,int n,int*ids,int m,int*out){
 std::vector<float> z(m);
 float left=1e9,right=-left,bot=left,top=right;
 for(int i=0;i<m;i++){
  P a=p[ids[i]];z[i]=1.f/(a.z-.001f);
  left=std::min(left,a.x);right=std::max(right,a.x);
  bot=std::min(bot,a.y);top=std::max(top,a.y);
 }
 for(int i=0;i<n;i++,tri+=3){
  if(!labels[i])continue;
  P a=p[tri[0]],b=p[tri[1]],c=p[tri[2]];
  if(std::min({a.x,b.x,c.x})>right||std::max({a.x,b.x,c.x})<left||
     std::min({a.y,b.y,c.y})>top||std::max({a.y,b.y,c.y})<bot)continue;
  float u=b.x-a.x,v=b.y-a.y,h=c.x-a.x,k=c.y-a.y,det=u*k-v*h;
  if(fabs(det)<1e-12)continue;
  for(int j=0;j<m;j++){
   P t=p[ids[j]];float x=t.x-a.x,y=t.y-a.y;
   float f=(x*k-y*h)/det,g=(y*u-x*v)/det;
   if(f>=0&&g>=0&&f+g<=1){
    float inv=(1-f-g)/a.z+f/b.z+g/c.z;
    if(inv>z[j]){out[j]=labels[i];z[j]=inv;}
   }
  }
 }
}
