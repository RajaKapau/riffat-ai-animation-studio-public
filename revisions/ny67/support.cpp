// Translation along +Z to seat a moving triangulated surface on a support.
// Project both onto XY. Over each overlap polygon the height difference
// is affine, so checking contained corners and edge crossings is sufficient.
// Exclude overhangs unrelated to the contact before passing the meshes.
#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>

namespace {
struct Point {
    double x, y, z;
    Point operator-(Point q) const { return {x-q.x,y-q.y,z-q.z}; }
    double cross(Point q) const { return x*q.y-y*q.x; }
};
struct Triangle {
    Point p[3];
    double left, right, bottom, top;
    explicit Triangle(const Point* v) {
        std::copy(v, v+3, p);
        left = std::min({p[0].x,p[1].x,p[2].x});
        right = std::max({p[0].x,p[1].x,p[2].x});
        bottom = std::min({p[0].y,p[1].y,p[2].y});
        top = std::max({p[0].y,p[1].y,p[2].y});
    }
    void corner(Point q, double sign, double& best) const {
        Point u=p[1]-p[0], v=p[2]-p[0], d=q-p[0];
        double det=u.cross(v);
        if (std::abs(det)<1e-14) return;
        double a=d.cross(v)/det, b=u.cross(d)/det;
        if (a>=0 && b>=0 && a+b<=1)
            best=std::max(best, sign*(u.z*a+v.z*b-d.z));
    }
    void compare(const Triangle& b, double& best) const {
        if (left>b.right || right<b.left || top<b.bottom || bottom>b.top) return;
        for (int i=0;i<3;++i) {
            corner(b.p[i],1,best);
            b.corner(p[i],-1,best);
            Point u=p[(i+1)%3]-p[i];
            for (int j=0;j<3;++j) {
                Point v=b.p[(j+1)%3]-b.p[j], d=b.p[j]-p[i];
                double det=u.cross(v);
                if (std::abs(det)<1e-14) continue;
                double l=d.cross(v)/det, r=d.cross(u)/det;
                if (l>=0 && l<=1 && r>=0 && r<=1)
                    best=std::max(best,u.z*l-v.z*r-d.z);
            }
        }
    }
};
}
extern "C" double seat(const Point* base, int count, const Point* moving, int n) {
    std::vector<Triangle> a;
    double best=-std::numeric_limits<double>::infinity();
    for (int i=0;i<count;++i) a.emplace_back(base+3*i);
    for (int j=0;j<n;++j) {
        Triangle b(moving+3*j);
        for (const auto& t:a)
            if (t.right>=b.left && t.left<=b.right) t.compare(b,best);
    }
    return best;
}
