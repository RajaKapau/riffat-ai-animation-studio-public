// Orthographic crossing audit, reusing the historical rest-partitioned BVH.
// Camera space in metres, looking along +Z. All enabled faces are opaque.
// This is a geometric visibility screen, not an alpha-aware pixel test.
#include "../bentham/r54c1/contact.cpp"

struct Screen : Tree {
    vector<int> flags;
    const int* category;
    const int* enabled;
    double width, height;
    int sample;
    const int* test_self;

    int mark(int i) {
        const auto& n=nodes[i];
        return flags[i]=n.face>=0 ? category[n.face] : (mark(n.l)|mark(n.r));
    }
    bool hidden(int i, Vec m) {
        const auto& n=nodes[i];
        const auto& box=n.box;
        if (m.x<box.a.x || m.x>box.b.x || m.y<box.a.y || m.y>box.b.y ||
            m.z<=box.a.z+.0002f) return false;
        if (n.face<0) return hidden(n.l,m)||hidden(n.r,m);
        int k=n.face;
        if (!enabled[t[k].group]) return false;
        Vec a=point(k,0), u=point(k,1)-a, v=point(k,2)-a, w=m-a;
        float det=u.x*v.y-u.y*v.x;
        if (fabs(det)<1.e-14) return false;
        float s=(w.x*v.y-w.y*v.x)/det, l=(u.x*w.y-u.y*w.x)/det;
        return s>=0 && l>=0 && s+l<=1 && s*u.z+l*v.z<w.z-.0002f;
    }
    void check(int i, int j) {
        int g=t[i].group, k=t[j].group;
        if (!enabled[g] || !enabled[k]) return;
        for (int a:t[i].v) for (int b:t[j].v) if (weld[a]==weld[b]) return;
        Vec u=normal(i), v=normal(j);
        float s[3], r[3], p=plane(j,i,u,s), q=plane(i,j,v,r);
        if (p<=0 || q<=0) return;
        Vec z=u.cross(v);
        int axis=longest({fabs(z.x),fabs(z.y),fabs(z.z)});
        float a,b,c,d;
        if (!interval(j,s,axis,a,b) || !interval(i,r,axis,c,d)
            || min(b,d)-max(a,c)<1e-7) return;
        float h=1000*min(p/sqrt(u.dot(u)),q/sqrt(v.dot(v)));
        if (g>k) swap(g,k);
        auto dst=result+7*(ng*g+k);
        dst[0]++; dst[1]=max(dst[1],double(h));
        if (h<1) return;
        dst[2]++;
        if (g==k && !test_self[g]) return;
        // Reconstruct the midpoint of the shared segment on triangle j.
        Vec e[2]; int count=0;
        for (int l=0;l<3;l++) {
            int next=(l+1)%3;
            if ((s[l]<0)==(s[next]<0)) continue;
            Vec x0=point(j,l), diff=point(j,next)-x0;
            float f=s[l]/(s[l]-s[next]);
            e[count++]={x0.x+f*diff.x,x0.y+f*diff.y,x0.z+f*diff.z};
        }
        if (count!=2 || e[0][axis]==e[1][axis]) return;
        double t0=(min(b,d)+max(a,c))*.5;
        float f=(t0-e[0][axis])/(e[1][axis]-e[0][axis]);
        Vec y=e[1]-e[0], m={e[0].x+f*y.x,e[0].y+f*y.y,e[0].z+f*y.z};
        if (fabs(m.x)>width/2 || fabs(m.y)>height/2) return;
        dst[3]++;
        if (hidden(0,m)) return;
        dst[4]++;
        if (h>dst[5]) {dst[5]=h; dst[6]=sample;}
    }
    void visit(int i, int j) {
        if (!(flags[i]&1) && !(flags[j]&1)) return; // omit prop vs prop
        const auto& a=nodes[i]; const auto& b=nodes[j];
        if (i==j) {
            if (a.face<0) {visit(a.l,a.l);visit(a.r,a.r);visit(a.l,a.r);}
            return;
        }
        if (!a.box.near(b.box)) return;
        if (a.face>=0 && b.face>=0) {check(a.face,b.face);return;}
        if (a.n>=b.n) {visit(a.l,j);visit(a.r,j);}
        else {visit(i,b.l);visit(i,b.r);}
    }
};

extern "C" void screen(const Vec* base, const Face* t, int n, const int* weld,
                       const int* category, const Vec* xyz, int count, int nv,
                       int ng, const int* visible, const int* test_self, double w, double h, double* output) {
    Screen a;
    a.nodes.reserve(2*n); a.x=base; a.t=t; a.weld=weld; a.moving=category;
    a.test_self=test_self; a.category=category; a.ng=ng; a.width=w; a.height=h;
    a.ids.resize(n); iota(a.ids.begin(),a.ids.end(),0); a.build(0,n);
    a.flags.resize(a.nodes.size()); a.mark(0);
    for (int f=0;f<count;f++) {
        a.sample=f; a.enabled=visible+f*ng; a.x=xyz+f*nv;
        a.result=output+f*ng*ng*7; a.fit(); a.visit(0,0);
    }
}
