// SI, local rest frame, no Blender or add-on state. PBD 2.2.2 linked externally.
#include "PositionBasedDynamics/XPBD.h"
#include <vector>
#include <algorithm>
#include <cmath>
using V = Vector3r;
using List = std::vector<V>;
static V vec(const double *p) { return Eigen::Map<const V>(p); }
static V bounded(V a, double cap) {
    return a * std::min(1.,cap/std::max(1.e-12,a.norm()));
}
static V gap(V x, const double *capsule) {
    V a=x-vec(capsule), axis=vec(capsule+3)-vec(capsule);
    return a-std::clamp(a.dot(axis)/std::max(1.e-12,axis.squaredNorm()),0.,1.)*axis;
}

// Linear vector constraint on rest offsets. Supports bending stencils and layer ties.
static void constrain(List& x,const List& r,const std::vector<double>& w,
                      int i,int j,int k,double b,double c,double alpha,V& lambda) {
    V error=x[i]-r[i]+b*(x[j]-r[j])+c*(x[k]-r[k]);
    V dl=-(error+alpha*lambda)/(w[i]+b*b*w[j]+c*c*w[k]+alpha);
    lambda+=dl;
    x[i]+=w[i]*dl;
    x[j]+=b*w[j]*dl;
    x[k]+=c*w[k]*dl;
}

extern "C" void advance(int frames,int groups,int stride,int objects,int loops,double dt,
    const double *rest,const double *props,const double *forces,const double *caps,
    double *result,double *qc) {
    int n=groups*stride;
    List r(n),x(n),v(n,V::Zero());
    std::vector<double> w(n),length(n);
    for(int i=0;i<n;i++) {
        x[i]=r[i]=vec(rest+i*3);
        w[i]=props[i*9];
        if(i%stride) length[i]=(r[i]-r[i-1]).norm();
    }
    for(int f=0; f<frames; ++f) {
        List old=x,mem(n,V::Zero()),bend=mem,tie=mem;
        std::vector<double> dl(n,0.);
        double *q=qc+f*4;
        for(int i=0;i<n;i++) if(w[i]) {
            auto p=props+i*9;
            x[i]+=dt*std::exp(-p[2]*dt)*v[i]+dt*dt*vec(forces+3*(f*n+i));
        }
        for(int iter=0;iter<loops;iter++) {
            for(int i=0;i<n;i++) if(w[i]) {
                auto p=props+i*9;
                constrain(x,r,w,i,i,i,0,0,w[i]/(dt*dt*p[1]*p[1]),mem[i]);
                if(i%stride>=2)
                    constrain(x,r,w,i,i-1,i-2,-2,1,w[i]/(dt*dt*p[3]*p[3]),bend[i]);
                if(p[5]>0)
                    constrain(x,r,w,i,int(p[4]),i,-1,0,w[i]/(dt*dt*p[5]*p[5]),tie[i]);
            }
            // Segment samples and temporal midpoint against moving capsule proxies.
            // Do not expand pre-existing overlaps or force the rest shape apart.
            for(int i=0;i<n;i++) if(w[i] && i%stride) {
                auto p=props+9*i;
                for(double t:{.5,1.}) {
                    V pt=(1-t)*x[i-1]+t*x[i], bind=(1-t)*r[i-1]+t*r[i];
                    for(int k=0;k<objects;k++) {
                        auto a=caps+(f*objects+k)*7;
                        V e=gap(pt,a);
                        double radius=a[6]+p[6];
                        if(e.squaredNorm()>radius*radius && iter!=0) continue;
                        double allowed=std::min(radius,gap(bind,caps+k*7).norm());
                        if(iter==0 && f>0) {
                            V prev=gap((1-t)*old[i-1]+t*old[i],a-objects*7);
                            V ray=e-prev;
                            V swept=prev+std::clamp(-ray.dot(prev)/std::max(1e-12,ray.squaredNorm()),0.,1.)*ray;
                            if(swept.norm()<allowed && ray.norm()>.002) {
                                q[3]+=1;
                                e=swept;
                            }
                        }
                        double depth=allowed-e.norm();
                        if(depth>1e-8 && e.norm()>1e-9) {
                            q[0]=std::max(q[0],depth);
                            double denom=w[i]*t*t+w[i-1]*(1-t)*(1-t);
                            V repair=e.normalized()*std::min(.002,.65*depth)/denom;
                            x[i]+=t*w[i]*repair;
                            x[i-1]+=(1-t)*w[i-1]*repair;
                            q[1]+=1;
                        }
                    }
                }
            }
            // Inter-lock contacts at corresponding material stations only.
            for(int i=0;i<n;i++) if(w[i]) {
                for(int j=i%stride;j<i-stride+1;j+=stride) {
                    if(!w[j]) continue;
                    double rad=props[i*9+6]+props[j*9+6];
                    V e=x[i]-x[j];
                    if(e.squaredNorm()>=rad*rad) continue;
                    double depth=std::min(rad,(r[i]-r[j]).norm())-e.norm();
                    if(depth>1e-9 && e.norm()>1e-9) {
                        V d=std::min(.001,.5*depth)*e.normalized()/(w[i]+w[j]);
                        x[i]+=w[i]*d;
                        x[j]-=w[j]*d;
                        q[2]+=1;
                    }
                }
            }
            for(int j=0;j<n;j++) {
                int i=iter%2?n-1-j:j;
                if(i%stride==0 || !w[i]) continue;
                V a,b;
                PBD::XPBD::solve_DistanceConstraint(x[i-1],w[i-1],x[i],w[i],length[i],
                                                   props[9*i+7],dt,dl[i],a,b);
                x[i-1]+=a;
                x[i]+=b;
            }
        }
        for(int i=0;i<n;i++) {
            v[i]=bounded((x[i]-old[i])/dt,props[i*9+8]);
            Eigen::Map<V>(result+3*(f*n+i))=x[i]-r[i];
        }
    }
}
