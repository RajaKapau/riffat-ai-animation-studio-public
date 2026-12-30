// Optional Bullet 3.24 backend. Compiled locally, never shipped with assets.
// PMX points remain in author units (Y-up). Delta transforms use row-major 3x4.
#include <btBulletDynamicsCommon.h>
#include <memory>
#include <vector>
#include <cmath>

namespace {
btVector3 xyz(const double *p) { return btVector3(p[0],p[1],p[2]); }

btTransform frame(const double *p) {
    const btQuaternion q = btQuaternion(btVector3(0,1,0),p[4])
                         * btQuaternion(btVector3(1,0,0),p[3])
                         * btQuaternion(btVector3(0,0,1),p[5]);
    return btTransform(q, xyz(p));
}

btTransform delta(const double *m) {
    return btTransform(btMatrix3x3(m[0],m[1],m[2],m[4],m[5],m[6],m[8],m[9],m[10]),
                       btVector3(m[3],m[7],m[11]));
}

void write(const btTransform &tr, double *m) {
    for (int i=0;i<3;++i) {
        for (int j=0;j<3;++j) m[i*4+j]=tr.getBasis()[i][j];
        m[i*4+3]=tr.getOrigin()[i];
    }
}
}

// Input arrays are validated by pmx_physics.py. data initially contains every bone
// delta relative to bind, sampled at video frames. Only dynamic entries change.
extern "C" void bake(int count, int nj, int nf, int substeps, int settle,
                     double dt, double gravity, const double *body,
                     const double *joint, double *data, double *contacts) {
    btDefaultCollisionConfiguration config;
    btCollisionDispatcher dispatcher(&config);
    btDbvtBroadphase broad;
    btSequentialImpulseConstraintSolver solver;
    std::vector<std::unique_ptr<btCollisionShape>> shapes;
    std::vector<std::unique_ptr<btDefaultMotionState>> states;
    std::vector<std::unique_ptr<btRigidBody>> objects;
    std::vector<std::unique_ptr<btGeneric6DofSpringConstraint>> links;
    std::vector<btTransform> bind;
    std::vector<int> anchors, mobile;
    btDiscreteDynamicsWorld world(&dispatcher,&broad,&solver,&config);
    world.setGravity(btVector3(0,-gravity,0));
    world.getSolverInfo().m_numIterations=24;
    for (int i=0; i<count; ++i) {
        const double *p = body+19*i;
        bind.push_back(frame(p+7));
        switch(int(p[3])) {
          case 0: shapes.emplace_back(new btSphereShape(p[4])); break;
          case 1: shapes.emplace_back(new btBoxShape(xyz(p+4))); break;
          case 2: shapes.emplace_back(new btCapsuleShape(p[4],p[5])); break;
        }
        auto *shape=shapes.back().get();
        const double mass=p[18]==0 ? 0 : p[13];
        btVector3 inertia(0,0,0);
        if (mass) shape->calculateLocalInertia(mass,inertia);
        states.emplace_back(new btDefaultMotionState(delta(data+12*i)*bind[i]));
        objects.emplace_back(new btRigidBody(mass,states.back().get(),shape,inertia));
        auto &b=*objects.back();
        b.setUserIndex(i);
        b.setDamping(p[14],p[15]);
        b.setRestitution(p[16]);
        b.setFriction(p[17]);
        b.setActivationState(DISABLE_DEACTIVATION);
        if (!mass) {
            b.setCollisionFlags(b.getCollisionFlags()|btCollisionObject::CF_KINEMATIC_OBJECT);
            anchors.push_back(i);
        } else mobile.push_back(i);
        world.addRigidBody(&b,1<<int(p[1]),int(p[2]));
    }
    for(int i=0;i<nj;++i) {
        const double *j=joint+27*i;
        const int a=int(j[1]), b=int(j[2]);
        if (!body[19*a+18] && !body[19*b+18]) continue;
        const auto f=frame(j+3);
        links.emplace_back(new btGeneric6DofSpringConstraint(
            *objects[a],*objects[b],bind[a].inverse()*f,bind[b].inverse()*f,true));
        auto &c=*links.back();
        c.setLinearLowerLimit(xyz(j+9)); c.setLinearUpperLimit(xyz(j+12));
        c.setAngularLowerLimit(xyz(j+15)); c.setAngularUpperLimit(xyz(j+18));
        for(int k=0;k<6;++k) if (j[21+k]>0) {
            c.enableSpring(k,true);
            c.setStiffness(k,j[21+k]);
            c.setEquilibriumPoint(k,0.);
        }
        world.addConstraint(&c,true);
    }
    // Pre-roll only at the first input pose. Never shift the time of the clip.
    for(int f=0; f<nf; ++f) {
        double *current=data+12*count*f;
        double *previous=f ? current-12*count : current;
        const int steps=f ? substeps : settle;
        for(int s=1;s<=steps;++s) {
            btScalar t=btScalar(s)/steps;
            for(int i:anchors) {
                auto a=delta(previous+12*i), b=delta(current+12*i);
                btTransform tr(a.getRotation().slerp(b.getRotation(),t),
                               a.getOrigin().lerp(b.getOrigin(),t));
                states[i]->setWorldTransform(tr*bind[i]);
            }
            world.stepSimulation(dt,0);
        }
        for(int i:mobile) write(objects[i]->getWorldTransform()*bind[i].inverse(),current+12*i);
        // Count only contacts at the output sample. Distances are proxy depths.
        for(int j=0;j<dispatcher.getNumManifolds();++j) {
            auto *m=dispatcher.getManifoldByIndexInternal(j);
            int a=body[19*m->getBody0()->getUserIndex()+1];
            int b=body[19*m->getBody1()->getUserIndex()+1];
            if (a>b) std::swap(a,b);
            double *bucket=contacts+2*((f*16+a)*16+b);
            for(int h=0;h<m->getNumContacts();++h) {
                double depth=-m->getContactPoint(h).getDistance();
                if (depth>0.) {
                    bucket[0]+=1.;
                    bucket[1]=std::max(bucket[1],depth);
                }
            }
        }
    }
    for(auto &c:links) world.removeConstraint(c.get());
    for(auto &o:objects) world.removeRigidBody(o.get());
}
