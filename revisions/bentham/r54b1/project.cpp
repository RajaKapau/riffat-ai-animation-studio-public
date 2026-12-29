// Frame-independent position projections on the welded guide surface.
// Edge order is fixed, alternating direction to reduce sequential bias.
#include <cmath>
#include <algorithm>
extern "C" void relax(int frames,int n,int m,int iterations,float* vertices,
                     const int* edges,const float* lengths,const float* mobility,
                     const float* barrier,const float* eye) {
 #pragma omp parallel for schedule(static)
 for (int f=0;f<frames;++f) {
  float* q=vertices+3*n*f;
  for (int it=0;it<iterations;++it) {
   for (int k=0;k<m;++k) {
    int e=(it%2==0)?k:m-1-k;
    int i=edges[2*e],j=edges[2*e+1];
    float wi=mobility[i],wj=mobility[j];
    if (wi+wj<.00001f) continue;
    float* a=q+3*i;
    float* b=q+3*j;
    float x=b[0]-a[0],y=b[1]-a[1],z=b[2]-a[2];
    float r=std::sqrt(x*x+y*y+z*z);
    if(r<1.e-6f) continue;
    float dl=.87f*(1.f-lengths[e]/r)/(wi+wj+.02f);
    a[0]+=x*dl*wi;a[1]+=y*dl*wi;a[2]+=z*dl*wi;
    b[0]-=x*dl*wj;b[1]-=y*dl*wj;b[2]-=z*dl*wj;
   }
   // Soft parabolic support ahead of each eye, limited to exposed bangs.
   if(it%3==2 || it==iterations-1) for(int i=0;i<n;++i) {
    if(barrier[i]<=0)continue;
    float* p=q+3*i;
    float u=(std::abs(p[0])-eye[3])/eye[0],v=(p[2]-eye[4])/eye[2];
    float d=u*u+v*v;
    if(d>1.95f) continue;
    float h=p[1]+eye[1]-eye[5]*d;
    if(h>0)p[1]-=std::min(1.f,1.95f-d)*barrier[i]*h*.62f;
   }
  }
 }
}
