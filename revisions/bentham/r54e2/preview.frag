#version 330
in vec3 normal,uv;
out vec4 color;
uniform sampler2DArray maps, masks;
uniform vec3 sky;
uniform vec4 hair,cloth,eye;
uniform vec2 skin;
uniform float edge;
void main(){
 int id=int(uv.z+.5);
 vec4 al=texture(maps,uv);
 if(((id>=2 && id<=5)||id==9||id==12) && al.a<.38)discard;
 vec3 n=normalize(normal);
 if(n.z<0.)n=-n;
 vec3 key=normalize(vec3(.62,.8,.68));
 float a=smoothstep(-.48,.92,dot(n,key));
 float rim=pow(1.-clamp(n.z,0.,1.),2.55);
 float nh=max(0.,dot(n,normalize(key+vec3(0,0,1))));
 vec3 c=al.rgb;
 if(id==0||id==6){
   c*=mix(vec3(.85,.72,.78),vec3(1.10,1.01,.99),.33+.67*a);
   c*=mix(vec3(1.),vec3(1.25,.78,.83),skin.x*(1.-a));
   c+=skin.y*.10*pow(nh,19.);
 } else if(id==1||id==3){
   float r=dot(uv.xy-.5,uv.xy-.5);
   c=mix(vec3(dot(c,vec3(.28,.54,.18))),c,eye.x);
   c*=1.-vec3(.82,.91,.59)*(eye.y*smoothstep(.31,.73,uv.y)+eye.z*smoothstep(.145,.23,r)+.24*(1.-smoothstep(.004,.026,r)));
   c+=eye.w*vec3(.78,.33,.96)*(1.-smoothstep(.25,.54,uv.y))*smoothstep(.018,.067,r)*(1.-smoothstep(.135,.201,r));
   vec2 k=(uv.xy-vec2(.30,.521))/vec2(.049,.054);
   c+=.88*vec3(1.,.97,.92)*exp(-dot(k,k));
 } else if(id==11||id==12){
   vec3 strand=texture(masks,vec3(uv.xy,0)).rgb;
   c*=mix(vec3(.66,.60,.72),vec3(1.04,.998,1.),a);
   c*=mix(vec3(1.),vec3(.24,.16,.37),hair.x*(1.-strand.g));
   float band=exp(-46.*pow(abs(n.y-.32),2.))*strand.r;
   c+=vec3(1.,.82,.72)*(hair.z*band+hair.y*.55*pow(nh,24.));
   c+=hair.w*rim*sky*1.7;
 } else {
   c*=mix(vec3(.63,.63,.78),vec3(1.12,1.10,1.08),a);
   if(id>=7 && id<=10){
     vec3 mra=texture(masks,vec3(uv.xy,id==7?2.:(id==10?4.:3.))).rgb;
     float metal=smoothstep(.39,.93,mra.r);
     float satin=id==7?texture(masks,vec3(uv.xy,1)).g:0.;
     c*=mix(vec3(1.),vec3(.65,.48,.81),cloth.w*(1.-metal));
     c*=mix(vec3(.98),vec3(.87,.80,.97),satin);
     c*=.81+.19*mra.b;
     c+=satin*vec3(.97,.54,.82)*(.15+cloth.x)*pow(nh,14.)*(1.-mra.g*.6);
     c+=metal*(sky*.11+vec3(1.,.86,.66)*(.52*pow(nh,40.)+rim*.28));
     c+=rim*cloth.z*vec3(.85,.77,1.);
     if(id==9)c*=.80;
   }
 }
 float back=smoothstep(.05,.9,-n.x+.4*n.y);
 c+=sky*edge*.067*rim*back;
 color=vec4(c,1.);
}
