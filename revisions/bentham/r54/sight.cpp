// Sparse z-buffer for projected probes. UV screen coordinates and positive camera depth.
// The first triangle hit is classified by material. All material sides treated as opaque.
#include <algorithm>
extern "C" void sight(const float *v,const int *tri,const int *slot,int n,
                      const float *p,int count,int *ids,float *depth) {
    float x0=p[0],x1=p[0],y0=p[1],y1=p[1];
    for(int j=0;j<count;j++) {
        x0=std::min(x0,p[2*j]);x1=std::max(x1,p[2*j]);
        y0=std::min(y0,p[2*j+1]);y1=std::max(y1,p[2*j+1]);
        ids[j]=-1;depth[j]=1e8f;
    }
    for(int i=0;i<n;i++) {
        const float *a=v+3*tri[3*i], *b=v+3*tri[3*i+1], *c=v+3*tri[3*i+2];
        if(std::max({a[0],b[0],c[0]})<x0||std::min({a[0],b[0],c[0]})>x1||
           std::max({a[1],b[1],c[1]})<y0||std::min({a[1],b[1],c[1]})>y1)continue;
        float dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1];
        float det=dx*ey-dy*ex;
        if(det==0)continue;
        for(int j=0;j<count;j++) {
            float x=p[2*j]-a[0],y=p[2*j+1]-a[1];
            float u=(x*ey-y*ex)/det,w=(dx*y-dy*x)/det;
            if(u<0||w<0||u+w>1)continue;
            float d=1/((1-u-w)/a[2]+u/b[2]+w/c[2]);
            if(d<depth[j]){ids[j]=slot[i];depth[j]=d;}
        }
    }
}
