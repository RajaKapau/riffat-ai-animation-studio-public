#version 330
uniform int style;
uniform float phase,pulse,turn,wipe,side,shot,drift;
out vec4 color;
const vec3 milk=vec3(1.,.978,.946), pearl=vec3(.995,.973,1.), blush=vec3(1.,.74,.83),
 gold=vec3(.92,.714,.472), lilac=vec3(.715,.665,.928), ink=vec3(.355,.272,.645);
float line(float x,float w){return 1.-smoothstep(w-.7,w+.7,abs(x));}
float edge(float d){return 1.-smoothstep(-.86,.86,d);}
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float dotfield(vec2 p,float size,float r){
 return edge(length(mod(p+size*.5,size)-size*.5)-r);
}
float heart(vec2 p){
 p.x=abs(p.x);
 // Mirrored tangent lobes and straight lower edges.
 p.y=.5-.50*p.y;
 p.x*=.50;
 if(p.x+p.y>1.)return 2.*(length(p-vec2(.25,.75))-.35355339);
 return 2.*min(length(p-vec2(0.,1.)),length(p-.5*max(p.x+p.y,0.)))*sign(p.x-p.y);
}
void main(){
 vec2 p=vec2(gl_FragCoord.x,960.-gl_FragCoord.y);
 float s=sin(phase),c=cos(phase),s2=sin(phase*2.);
 vec2 q=p-vec2(270.,480.);
 float u=p.y/960.;
 vec3 bg=mix(vec3(.69,.656,.90),vec3(.929,.84,.934),u);
 float spread=length(q/vec2(430,640));
 bg+=vec3(.10,.09,.08)*(1.-spread);
 vec2 carrier=vec2(12.*s+6.*drift,15.*c+11.*shot);
 if(style==0){
   // Recessed porcelain oculus. Fine champagne inlay and suspended pearls.
   vec2 v=q-carrier-vec2(0.,-141.);
   float d=length(v)-310.-12.*s-14.*shot-5.*pulse;
   bg=mix(bg,vec3(.91,.88,.977),.66*edge(d-52.));
   bg=mix(bg,gold,.80*line(d-38.,.8));
   bg=mix(bg,pearl,.97*line(d-34.,1.6));
   bg=mix(bg,milk,edge(d-21.));
   bg=mix(bg,vec3(.68,.62,.86),.6*line(d-14.,1.));
   bg=mix(bg,mix(vec3(.625,.60,.855),vec3(.862,.785,.93),u+.15),edge(d));
   bg+=vec3(.112,.09,.07)*exp(-abs(d)*.035);
   bg=mix(bg,pearl,line(d+12.,.8)*.7);
   float angle=atan(v.y,v.x);
   bg=mix(bg,pearl,edge(length(vec2(d-27.,sin(22.*angle+.45*s)*15.))-2.1));
   float x=abs(q.x)-239.;
   float y=mod(p.y+42.*s,210.)-105.;
   bg=mix(bg,milk,.74*max(line(x,.7),edge(length(vec2(x,y))-4.)));
   bg=mix(bg,gold,.9*line(abs(x)+.52*abs(y)-9.,.85));
   float wind=p.y-960.*(1.-wipe)+.46*q.x;
   bg=mix(bg,milk,.4*exp(-abs(wind)*.012)*turn);
 } else if(style==1){
   // Curved satin folds with a second, counter-moving ellipse.
   vec2 v=q-1.55*carrier;
   float angle=-.44+.112*s2+.04*drift+.32*turn*side;
   vec2 a=rot(angle)*v;
   float ribbon=a.y-.00068*a.x*a.x+142.+100.*s+145.*shot;
   bg=mix(vec3(.55,.514,.823),vec3(.852,.765,.943),u+.08);
   bg+=vec3(.16,.115,.08)*exp(-length(q-vec2(-170,-320))*.0024);
   bg=mix(bg,milk,.29*dotfield(a,10.,1.05)*smoothstep(215.,455.,length(q)));
   float d=abs(ribbon)-202.-22.*pulse;
   bg=mix(bg,ink,.48*edge(d-78.));
   bg=mix(bg,gold,.9*line(d-69.,1.25));
   bg=mix(bg,lilac,edge(d-53.));
   bg=mix(bg,blush,.82*edge(d-23.));
   bg=mix(bg,mix(milk,vec3(.913,.86,.996),.42+.36*sin(a.x*.012+phase)),edge(d));
   bg=mix(bg,pearl,line(d+6.,1.6));
   vec2 b=rot(.47+.146*c)*(v+vec2(0.,88.+62.*c));
   float orbit=length(b*vec2(1.,.626))-242.-23.*shot-12.*pulse;
   bg=mix(bg,vec3(.745,.70,.93),edge(orbit)*.84);
   bg=mix(bg,milk,max(line(orbit,3.),line(orbit-23.,.84)));
   bg=mix(bg,gold,line(orbit+8.,1.16));
   bg+=vec3(.09,.07,.06)*exp(-abs(orbit)*.024);
   float ray=side>0.?q.y+.35*q.x:-(q.x-.29*q.y);
   float slide=ray+1450.*(wipe-.5);
   bg=mix(bg,pearl,turn*.89*edge(abs(slide)-103.));
   bg=mix(bg,gold,turn*line(slide-121.,2.));
   bg=mix(bg,blush,turn*line(slide+136.,14.));
 } else {
   // Offset screen-print, large heart-shaped aperture and angled candy bars.
   vec2 v=rot(-.21+.14*s+.12*turn*side)*(q-2.*carrier);
   bg=mix(vec3(.52,.442,.837),vec3(.825,.696,.934),u);
   bg=mix(bg,lilac,.55*edge(mod(v.x+v.y*.17+140.*c,161.)-62.));
   bg=mix(bg,pearl,.39*dotfield(v,12.,2.05)*smoothstep(165.,415.,length(q)));
   vec2 j=v-vec2(20.*drift,4.-88.*shot);
   float size=317.+28.*pulse+15.*s2;
   float h=heart(j/size)*size;
   bg=mix(bg,ink,edge(h-50.));
   bg=mix(bg,milk,edge(h-40.));
   bg=mix(bg,blush,edge(h-18.));
   bg=mix(bg,vec3(.955,.897,1.),edge(h));
   bg=mix(bg,lilac,edge(h+40.));
   bg=mix(bg,pearl,.46*line(h+49.,2.));
   vec2 a=rot(.62)*(q+carrier*2.);
   float d=abs(a.y)-378.+29.*s+16.*pulse;
   bg=mix(bg,milk,edge(-d));
   bg=mix(bg,blush,line(d+13.,6.));
   bg=mix(bg,ink,line(d+34.,2.));
   bg=mix(bg,lilac,.65*dotfield(a+vec2(32.*s,0),14.,1.7)*smoothstep(9.,66.,d));
   float split=abs(side>0.?v.y:v.x)-670.*wipe;
   bg=mix(bg,milk,turn*edge(abs(split)-112.));
   bg=mix(bg,blush,turn*edge(abs(split)-78.));
   bg=mix(bg,lilac,turn*edge(abs(split)-42.));
 }
 bg+=.039*pulse*vec3(1.,.87,.82);
 bg+=.055*vec3(1.,.62,.28)*exp(-length(q+vec2(225,392))*.006);
 color=vec4(bg,1.);
}
