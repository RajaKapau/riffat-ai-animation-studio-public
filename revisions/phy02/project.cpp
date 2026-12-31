// Adapter only. Link the upstream PBD implementation, no second integration step.
#include "PositionBasedDynamics/XPBD.h"
#include <vector>
extern "C" void project(double* xyz, const double* w, const int* edges,
                        const double* lengths, int n, int ne, int frames,
                        double dt, double stiffness, int sweeps) {
    for (int f=0; f<frames; ++f) {
        std::vector<Real> lambda(ne,0.);
        auto x=xyz+3*n*f;
        for (int s=0; s<sweeps; ++s) {
            for (int k=0; k<ne; ++k) {
                int e=s%2 ? ne-1-k : k;
                int i=edges[2*e], j=edges[2*e+1];
                Eigen::Map<Vector3r> a(x+3*i), b(x+3*j);
                Vector3r da,db;
                PBD::XPBD::solve_DistanceConstraint(a,w[i],b,w[j],lengths[e],
                                                    stiffness,dt,lambda[e],da,db);
                a+=da;
                b+=db;
            }
        }
    }
}
