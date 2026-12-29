// Rest-partitioned AABB tree refitted at each evaluated pose.
// Only proper crossings. Adjacent seam vertices and coplanar contacts are excluded.
#include <algorithm>
#include <cmath>
#include <vector>
#include <numeric>
using namespace std;
struct Vec{float x,y,z;
 Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
 float dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
 Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 float operator[](int i)const{return i==0?x:i==1?y:z;}
};
struct Face{int v[3];int group;};
struct Box{Vec a,b;
 void add(Vec v){a={min(a.x,v.x),min(a.y,v.y),min(a.z,v.z)};b={max(b.x,v.x),max(b.y,v.y),max(b.z,v.z)};}
 bool near(const Box& k)const{return a.x<=k.b.x&&b.x>=k.a.x&&a.y<=k.b.y&&b.y>=k.a.y&&a.z<=k.b.z&&b.z>=k.a.z;}
};
struct Node{Box box;int l=-1,r=-1,face=-1,n=0;bool changed=false;};
struct Tree{
 vector<Node> nodes;vector<int> ids;const Vec* x;const Face* t;const int *weld,*moving;
 double* result;int ng;
 Vec point(int i,int k){return x[t[i].v[k]];}
 int longest(Vec r){return r.x>r.y?(r.x>r.z?0:2):(r.y>r.z?1:2);}
 int build(int a,int b){
  int i=nodes.size();nodes.push_back(Node{});auto& n=nodes[i];n.n=b-a;
  if(b==a+1){n.face=ids[a];n.changed=moving[n.face];return i;}
  Box extent{point(ids[a],0),point(ids[a],0)};
  for(int k=a;k<b;k++)extent.add(point(ids[k],0));
  int axis=longest(extent.b-extent.a),m=(a+b)/2;
  auto mid=[&](int j){return point(j,0)[axis]+point(j,1)[axis]+point(j,2)[axis];};
  nth_element(ids.begin()+a,ids.begin()+m,ids.begin()+b,[&](int j,int k){return mid(j)<mid(k);});
  n.l=build(a,m);n.r=build(m,b);n.changed=nodes[n.l].changed||nodes[n.r].changed;return i;
 }
 void fit(){
  for(int k=int(nodes.size())-1;k>=0;k--){
   Node& n=nodes[k];int j=n.face;
   if(j>=0){n.box={point(j,0),point(j,0)};n.box.add(point(j,1));n.box.add(point(j,2));}
   else{n.box=nodes[n.l].box;n.box.add(nodes[n.r].box.a);n.box.add(nodes[n.r].box.b);}
  }
 }
 Vec normal(int i){return (point(i,1)-point(i,0)).cross(point(i,2)-point(i,0));}
 float plane(int i,int j,Vec n,float* s){
  for(int k=0;k<3;k++)s[k]=(point(i,k)-point(j,0)).dot(n);
  return min(-min(s[0],min(s[1],s[2])),max(s[0],max(s[1],s[2])));
 }
 bool interval(int i,float* s,int axis,float& lo,float& hi){
  lo=1e9;hi=-1e9;
  for(int k=0;k<3;k++){
   int j=(k+1)%3;
   if((s[k]<0)!=(s[j]<0)){
    float u=point(i,k)[axis],v=point(i,j)[axis];
    float p=u+(v-u)*s[k]/(s[k]-s[j]);lo=min(p,lo);hi=max(p,hi);
   }
  }
  return hi>lo;
 }
 void cut(int i,int j){
  for(int a:t[i].v)for(int b:t[j].v)if(weld[a]==weld[b])return;
  Vec u=normal(i);float s[3],r[3];float p=plane(j,i,u,s);if(p<=0)return;
  Vec v=normal(j);float q=plane(i,j,v,r);if(q<=0)return;
  Vec z=u.cross(v);int axis=longest({fabs(z.x),fabs(z.y),fabs(z.z)});
  float a,b,c,d;
  if(!interval(j,s,axis,a,b)||!interval(i,r,axis,c,d)||min(b,d)-max(a,c)<1e-7)return;
  float h=1000*min(p/sqrt(u.dot(u)),q/sqrt(v.dot(v)));
  int g=t[i].group,k=t[j].group;if(g>k)swap(g,k);
  double* dest=result+4*(ng*g+k);dest[0]++;dest[1]=max(dest[1],double(h));dest[2]+=h;dest[3]+=(h>1);
 }
 void test(int i,int j,bool only){
  Node& a=nodes[i];Node& b=nodes[j];
  if(only&&!a.changed&&!b.changed)return;
  if(i==j){if(a.face<0){test(a.l,a.l,only);test(a.r,a.r,only);test(a.l,a.r,only);}return;}
  if(!a.box.near(b.box))return;
  if(a.face>=0&&b.face>=0){cut(a.face,b.face);return;}
  if(a.n>=b.n){test(a.l,j,only);test(a.r,j,only);}else{test(i,b.l,only);test(i,b.r,only);}
 }
};
extern "C" void audit(const Vec* base,const Face* t,int n,const int* weld,const int* moving,const Vec* xyz,int count,int nv,int ng,int only,double* output){
 Tree a;a.nodes.reserve(2*n);a.x=base;a.t=t;a.weld=weld;a.moving=moving;a.ng=ng;
 a.ids.resize(n);iota(a.ids.begin(),a.ids.end(),0);a.build(0,n);
 for(int f=0;f<count;f++){
  a.x=xyz+f*nv;a.result=output+f*ng*ng*4;a.fit();a.test(0,0,only);
 }
}
