"use strict";
const GLSL = {};
GLSL.head = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return vn(p)*.55+vn(p*2.1+7.)*.29+vn(p*4.3+3.)*.16;}
float bayer(vec2 p){ivec2 i=ivec2(p)&3;int k=i.x+i.y*4;
  int b[16]=int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);return (float(b[k])+.5)/16.;}
uniform vec4 lap;                                         // where a world without an edge begins, and how far until it repeats
vec2 home(vec2 p){return lap.z>0.?lap.xy+mod(p-lap.xy,lap.zw):p;}
`;
GLSL.quad = `#version 300 es
in vec2 q; out vec2 uv; void main(){uv=q;gl_Position=vec4(q*2.-1.,0,1);}`;

// ---- G-buffer: the baked world, with walls dissolving in front of you
GLSL.world = GLSL.head + `
uniform sampler2D A,N,E,fA,fN,fE,el,fog; uniform vec2 cam,me,cells,map; uniform vec3 bloom; uniform float span,time;
layout(location=0) out vec4 oA; layout(location=1) out vec4 oN; layout(location=2) out vec4 oE;
void main(){
  ivec2 p=ivec2(floor(gl_FragCoord.xy+cam)), s=textureSize(A,0), t=ivec2(home(vec2(p)-vec2(0,48))+vec2(.5,48.5));
  if(t.x<0||t.y<0||t.x>=s.x||t.y>=s.y){oA=vec4(0,0,0,1);oN=vec4(.5,.5,0,1);oE=vec4(0);gl_FragDepth=.9999;return;}
  oA=texelFetch(A,t,0);oN=texelFetch(N,t,0);oE=texelFetch(E,t,0);
  float h=oN.b*127.5, gy=float(p.y)+h;
  if(h>1.&&gy>me.y+6.){
    float d=length((vec2(p)-me+vec2(0,10))*vec2(.8,1.));
    if(smoothstep(20.,44.,d)<bayer(gl_FragCoord.xy)){oA=texelFetch(fA,t,0);oN=texelFetch(fN,t,0);oE=texelFetch(fE,t,0);gy=float(p.y);}
  }
  if(oN.b*127.5<1.&&oA.a>.9){                             // what has taken root: it arrives a leaf at a time
    vec2 P=vec2(p)-vec2(0,48); float g=texture(fog,home(P)/map).a;
    if(g>.03){
      float v1=abs(fbm(P/19.)-.5),v2=abs(fbm(P/13.+31.)-.5),th=.055*g;
      if(g>.12&&min(v1,v2)<th){ oA.rgb=mix(vec3(.10,.20,.13),vec3(.26,.38,.18),step(min(v1,v2),th*.45)); oE=vec4(0,0,0,oE.a*.4); }
      for(int k=0;k<2;k++){ vec2 s=vec2(7.,6.),o=P+vec2(3.7,2.9)*float(k); vec2 id=floor(o/s); float r=h21(id+float(k)*17.);
        if(g<.10+.82*r)continue; vec2 c=(id+.25+.5*vec2(h21(id+3.),h21(id+8.)))*s; float an=h21(id+5.)*6.28; vec2 d=o-c; d=vec2(d.x*cos(an)+d.y*sin(an),d.y*cos(an)-d.x*sin(an));
        float grown=clamp((g-.10-.82*r)*6.,.35,1.); float lf=length(d*vec2(1.,1.9))/(3.6*grown); if(lf>1.)continue;
        float up=clamp(.5-d.y*.22+(h21(id+12.)-.5)*.6,0.,1.); vec3 q=up<.3?vec3(.07,.17,.14):up<.6?vec3(.13,.31,.20):up<.85?vec3(.24,.46,.24):vec3(.50,.66,.32); if(abs(d.y)<.5)q*=1.25;
        oA=vec4(q,1);oN=vec4(.5+cos(an)*.22*sign(d.y),.5+sin(an)*.22-.08,oN.b,1);oE=vec4(0);
        if(r>.0&&h21(id+21.)>.93&&g>.55){float f=length(o-c-vec2(0,-1)); if(f<2.1){oA.rgb=bloom;oE.rgb=bloom*(.30+.18*sin(time*1.5+r*40.));}}
      } }
  }
  if(oN.b*127.5<1.&&oA.a>.9){                             // what has been spilled, and is still spreading
    vec2 P=vec2(p)-vec2(0,48); vec4 s=texture(el,(home(P)+8.)/(32.*cells)); float w=(fbm(P/15.)-.5)*.95;
    float ac=s.r+w,wt=s.g+w,ic=s.b+w*.7,ch=s.a+w*.5;
    if(max(ac,wt)>.36){ oA.rgb=mix(oA.rgb*.55,vec3(.42,.43,.33)*(.6+fbm(P/4.)*.7),step(wt,ac)*.7); }
    if(ac>.47){oA=vec4(.1,.27,.17,.5);oN=vec4(.5,.5,0,1);oE=vec4(0);}
    else if(wt>.47){oA=vec4(.08,.16,.24,.25);oN=vec4(.5,.5,0,1);oE.rgb=vec3(0);}
    if(ic>.45){float k=abs(fbm(P/7.+3.)-.5);oA=vec4(mix(vec3(.80,.95,1.),vec3(.34,.55,.68),smoothstep(.0,.10,k)),1);oN.xy=vec2(.5)+(vec2(vn(P/3.),vn(P/3.+9.))-.5)*.5;}
    if(ch>.42){float t=floor(time*9.),a=abs(fbm(P/11.+vec2(t*3.7,t*1.3))-.5);oE.rgb+=vec3(.45,.75,1.)*smoothstep(.03,.0,a)*step(.35,h21(vec2(t,floor(P.x/64.)+floor(P.y/64.)*7.)));}
  }
  gl_FragDepth=1.-(gy-cam.y+200.)/span;
}`;

// ---- G-buffer: sprites, instanced
GLSL.spriteV = `#version 300 es
precision highp float;
in vec2 q; in vec4 a,b,c,d; uniform vec2 cam,res; uniform float span,time;
out vec2 P; flat out vec4 vb,vc,vd; flat out float mode,base,gy,gx; out float sx,sy;
void main(){
  float x=a.x-b.x*.5+q.x*b.x, y=a.y-a.z-b.y+q.y*b.y;
  x+=a.w==8.?(1.-q.y)*d.x:floor((1.-q.y)*d.x*sin(time*1.4+a.x*.045+a.y*.03)+.5);
  P=q*b.xy; vb=b;vc=c;vd=d;mode=a.w;base=a.z;gy=a.y;gx=a.x;
  vec2 s=vec2(floor(x+.5),floor(y+.5))-cam; sx=s.x; sy=s.y;
  gl_Position=vec4(s/res*2.-1.,(1.-(a.y+(a.w==9.||a.w==0.&&d.y>0.?8.:0.)-cam.y+200.)/span)*2.-1.,1);     // a creature is a hair nearer than the furniture of its own row, and so is the number that rises from it
}`;
GLSL.spriteF = GLSL.head + `
in vec2 P; flat in vec4 vb,vc,vd; flat in float mode,base,gy,gx; in float sx,sy;
uniform sampler2D sA,sE,fog; uniform vec2 cam,me,map; uniform float time,span; uniform vec4 F[10],G[10]; uniform int nf;     // F, G: the creatures in view, as left, top, width, height on the screen; place on the sheet, facing, depth
layout(location=0) out vec4 oA; layout(location=1) out vec4 oN; layout(location=2) out vec4 oE;
void main(){
  vec2 p=floor(P); float fl=vd.z, seen=1.;
  gl_FragDepth=gl_FragCoord.z;
  float hgt=base+vb.y-p.y-1.;
  vec3 n=normalize(vec3((p.x+.5)/vb.x*1.5-.75,.55,.75));
  if(mode<1.5||mode==5.||mode==6.||mode==9.){                         // drawn sprites
    vec2 t=p; if(vd.w<0.)t.x=vb.x-1.-t.x;
    vec4 c=texelFetch(sA,ivec2(vb.zw+t),0); if(c.a<.5)discard;
    if(mode==1.){ seen=.72+.26*texture(fog,home(vec2(gx,gy-50.))/map).r;   // a tree is seen whole or not at all; a centerpiece (seed>0) only opens a peephole
      float d=length((vec2(sx,sy)+cam-me+vec2(0,8))*vec2(.85,1.)); if(gy>me.y+2.&&(vd.y>0.?smoothstep(7.,22.,d):smoothstep(26.,60.,d))<bayer(gl_FragCoord.xy))discard; n=normalize(vec3((p.x+.5)/vb.x*1.6-.8,(p.y/vb.y-.45)*1.1,.7)); }
    if(mode<1.5&&distance(vec2(gx,gy),me)>12.) for(int i=0;i<nf;i++){ vec2 k=floor(vec2(sx,sy)-F[i].xy); if(gy<=G[i].w+2.||k.x<0.||k.y<0.||k.x>=F[i].z||k.y>=F[i].w)continue;      // whatever stands in front of a creature is thin where the creature is, so nothing strikes from behind a chimney
      if(G[i].z<0.)k.x=F[i].z-1.-k.x; if(texelFetch(sA,ivec2(G[i].xy+k),0).a>.5&&bayer(gl_FragCoord.xy)<.62)discard; }
    if(mode==9.) seen=.02+.26*texture(fog,home(vec2(gx,gy-50.))/map).r;       // a creature is seen as well as the square it stands on, all of it
    if(mode==5.){ if(vd.y>0.&&vn(p*.33+vb.zw)*.55+h21(p+vb.zw)*.45<vd.y)discard; hgt=0.; n=vec3(0,0,1); gl_FragDepth=1.-(sy+200.)/span; }
    if(mode==6.) seen=.5;                                   // shines through what you have not read
    oA=vec4(c.rgb*vc.rgb,1); oE=vec4(texelFetch(sE,ivec2(vb.zw+t),0).rgb*vc.rgb*vc.a,0);
    if(mode==5.&&dot(c.rgb,vec3(1))<.26)oA.a=.2;            // spilled ink is wet
    if(mode==6.&&vd.y>0.){ if(bayer(p)>vd.y)discard; oE.rgb=vc.rgb*vc.a*(.25+dot(c.rgb,vec3(.33))); }   // a mark, or a ghost, fading
  } else if(mode==2.){                                      // living ink
    vec2 c=vb.xy*vec2(.5,.52), v=(p-c); float s=vd.y, up=(vb.y-p.y)/vb.y;
    float w=vb.x*.30*(1.+.10*sin(time*2.+s));
    float wob=(fbm(vec2(p.x*.16+s*9.,p.y*.12+time*1.3))-.5)*15.;
    float drip=(fbm(vec2(p.x*.35+s,time*.6))-.5)*18.*smoothstep(.55,.0,up);
    float d=length(v*vec2(1.,.66-.25*smoothstep(.3,0.,up)))-w-wob*.55-drip*.6;
    if(d>0.)discard;
    vec3 ink=mix(vec3(.10,.07,.17),vec3(.02,.02,.05),smoothstep(0.,-5.,d));
    vec3 g=vec3(0);
    if(d>-1.4) g=vc.rgb*.55; 
    float blink=step(.04,fract(time*.21+s*3.7));
    int faces=int(vc.a);
    for(int i=0;i<faces;i++){ float fi=float(i);
      vec2 o=faces==1?vec2(0,-4):vec2((fi-1.)*8.,-6.+4.*sin(time*1.7+fi*2.1)+(fi==1.?-5.:2.)); vec2 e=p-floor(c+o);
      if(faces>1){ if(length(e*vec2(1.,.75))<4.3){ink=vec3(.88,.80,.64)*(1.-.10*e.x);g=ink*.10;} 
        if((abs(e.x-2.)<1.||abs(e.x+2.)<1.)&&abs(e.y)<1.5*blink)ink=vec3(.02),g=vec3(0);
        if(length(e-vec2(0,3))<1.+.7*sin(time*5.+fi*2.))ink=vec3(.02),g=vec3(0);
      } else if((abs(e.x-3.)<1.5||abs(e.x+3.)<1.5)&&abs(e.y)<1.5*blink){ink=vc.rgb;g=vc.rgb*1.6;}
    }
    oA=vec4(ink,1); oE=vec4(g,0); n=normalize(vec3(v.x/w,.3,.6));
  } else if(mode==7.){                                      // the way down: a real stair, walked by a ray
    vec2 c=vb.xy*vec2(.5,.5), v=floor(p-c)+.5, R=vec2(26.,17.); float e=length(v/R), an=atan(v.y/R.y,v.x/R.x); if(e>1.24)discard;
    hgt=0.; n=vec3(0,0,1); gl_FragDepth=1.-(sy+200.)/span; oE=vec4(0);
    if(e>1.){ float sg=an*4.774; float jn=step(fract(sg),.09), cut=step(.35,h21(floor(vec2(an*46.,e*22.))))*step(1.07,e)*step(e,1.16);
      oA=vec4(mix(vec3(.60,.58,.53),vec3(.40,.41,.44),h21(vec2(floor(sg),3.)))*(1.-.65*jn)*(1.-.5*cut),1); oE.rgb=vc.rgb*cut*.35*(.7+.3*sin(time*1.4+an*3.)); n=normalize(vec3(-v/R*step(e,1.05)*.8,.8)); }
    else { float D=110.,P=38.; vec3 m=vec3(0); float dep=D; bool hit=false; float ii=0.;
      vec2 look=vec2(0,.36)-clamp((vec2(gx,gy-14.)-me)/110.,-1.,1.)*vec2(.34,.30);   // lean over and you see further in
      for(float d=0.;d<110.;d+=1.){ vec2 q=(v-look*d)*(1.+d*.007); float r=length(q/R), a=atan(q.y/R.y,q.x/R.x);
        if(r>1.){ float row=floor(d/9.),k=floor(a*13.+row*2.7),u=fract(a*13.+row*2.7); m=mod(d,9.)<1.5?vec3(.30,.18,.12):mix(vec3(.42,.16,.17),mix(vec3(.16,.32,.36),vec3(.55,.44,.26),h21(vec2(k,row+2.))),step(.35,h21(vec2(k,row))))*(u<.16?.35:.9-.3*u); if(h21(vec2(k,row+7.))>.88)m*=.2; dep=d;hit=true;break; }
        if(r>.56){ float tn=fract((a-1.5708)/6.28318),st=floor(tn*13.),dd=d<st/13.*P?99.:mod(d-st/13.*P,P);
          if(dd<4.){ float eg=fract(tn*13.); m=dd<1.?mix(vec3(.62,.60,.55),vec3(.44,.45,.48),h21(vec2(st,floor(d/P))))*(eg<.13?1.5:eg>.84?.28:1.-.35*eg)*(r<.64?.45:r>.92?.6:1.):vec3(.17,.18,.23); dep=d;hit=true;ii=dd<1.?1.:0.;break; } } }
      float low=smoothstep(6.,80.,dep), sh=.75+.25*vn(vec2(v.x*.22,dep*.12-time*1.1));
      oA=vec4(m*exp(-dep/12.),.04);
      vec3 gl=vc.rgb*vc.rgb; oE.rgb=hit?m*gl*low*(ii>0.?2.4:1.5)*sh+m*vec3(.07,.07,.09)*exp(-dep/30.):gl*.95*sh;
    }
  } else if(mode==8.){                                      // rain, snow, sparks: a plain stroke
    if(vd.y>0.&&bayer(gl_FragCoord.xy)>vd.y)discard; if(vd.y<0.)seen=.5;
    oA=vec4(0,0,0,1); oE=vec4(vc.rgb*vc.a,0);
  } else if(mode==3.){                                      // a light that breathes
    vec2 v=(p+.5-vb.xy*.5)/(vb.xy*.5); float d=length(v); if(d>1.)discard;
    if(d>.62&&bayer(gl_FragCoord.xy)<.5)discard;
    oA=vec4(0,0,0,1); oE=vec4(mix(vec3(1),vc.rgb,smoothstep(.0,.55,d))*vc.a,0); seen=vd.y>0.?.5:1.;
  } else {                                                  // the soft shadow under a body
    vec2 v=(p+.5-vb.xy*.5)/(vb.xy*.5); if(dot(v,v)>1.||bayer(gl_FragCoord.xy)>.62)discard;
    oA=vec4(.01,.015,.03,1); oE=vec4(0); hgt=0.; n=vec3(0,0,1); gl_FragDepth=1.-(sy+200.)/span;
  }
  if(fl>0.){oA.rgb=mix(oA.rgb,vec3(1),fl);oE.rgb+=vec3(1.,.9,.7)*fl;}
  oN=vec4(n.xy*.5+.5,clamp(hgt,0.,127.)/127.5,seen);
}`;

// ---- light, shadow, memory
GLSL.light = GLSL.head + `
#define NL 32
uniform sampler2D A,N,E,sdf,fog,held; uniform vec2 cam,res,map,me,ptr; uniform float time,mute,flash,paint; uniform vec4 pulse,sky; uniform vec3 air,shaft;
uniform vec4 L[NL]; uniform vec3 C[NL]; uniform vec4 B[10]; uniform int nl,nb; out vec4 o;
const float PAD=48.;
float sd(vec2 p){return texture(sdf,home(p)/map).r*127.5;}
float shade(vec2 p,vec2 q,float k,float lim){
  vec2 v=q-p; float len=length(v); v/=max(len,.01); float r=1.,t=2.; len=min(len,lim);
  for(int i=0;i<26;i++){ if(t>=len)break; float d=sd(p+v*t); if(d<.6)return 0.; r=min(r,k*d/t); t+=clamp(d,2.,26.); }
  return smoothstep(0.,1.,r);
}
float bodies(vec2 p,vec2 q){ float r=1.;
  for(int i=0;i<nb;i++){ vec2 c=B[i].xy; float w=B[i].z; vec2 v=q-p; float l=length(v); if(distance(p,c)<w+1.||distance(q,c)<w+7.)continue;
    float t=clamp(dot(c-p,v)/(l*l),0.,1.); if(t<=0.||t>=1.)continue; float reach=l*t; r=min(r,mix(1.,smoothstep(w*.35,w*1.25,distance(p+v*t,c)),smoothstep(70.,14.,reach))); }
  return r; }
void main(){
  ivec2 ip=ivec2(gl_FragCoord.xy); vec4 a=texelFetch(A,ip,0),nn=texelFetch(N,ip,0),e=texelFetch(E,ip,0);
  vec2 scr=floor(gl_FragCoord.xy)+cam-vec2(0,PAD); float h=nn.b*127.5; vec2 P=scr+vec2(0,h);
  vec3 n; n.xy=nn.xy*2.-1.; n.z=sqrt(max(0.,1.-dot(n.xy,n.xy)));
  vec3 alb=pow(a.rgb,vec3(1.75)); bool acid=a.a<.7&&a.a>.3, water=a.a<=.3&&a.a>.1;
  vec2 f=texture(fog,home(P)/map).rg; float vis=smoothstep(.12,.8,f.r), known=smoothstep(.05,.7,f.g);
  if(nn.a>.7&&nn.a<.99)vis=smoothstep(.12,.8,(nn.a-.72)/.26); bool body=nn.a>.015&&nn.a<.3; if(body)vis=smoothstep(.12,.8,(nn.a-.02)/.26);
  if(acid){ float w=vn(P*.09+vec2(time*.35,-time*.2))+vn(P*.17-vec2(time*.3,time*.24)); float v=abs(w-1.);
    n=normalize(vec3((vn(P*.14+time*.6)-.5)*.7,(vn(P*.14-time*.5+9.)-.5)*.7,1.));
    alb=vec3(.02,.12,.07); e.rgb=vec3(.10,.62,.24)*(.20+smoothstep(.16,.0,v)*.38); }
  if(water){ n=normalize(vec3((vn(P*.12+time*.5)-.5)*.6,(vn(P*.12-time*.4+9.)-.5)*.6,1.)); alb=vec3(.015,.04,.075); acid=true; }
  // weather lies on whatever faces it: x rain, y snow, z haze, w gold
  float hush=texture(fog,home(P)/map).b, open=1.-hush, up=smoothstep(.62,1.02,n.z-n.y*1.1), rain=sky.x*open, cold=sky.y*open, haze=sky.z*open; float shine=0.;
  if(cold>.01&&!acid&&!water){ vec2 Q=h>27.5?scr:P; float lie=smoothstep(.62-.34*cold,.70-.30*cold,fbm(Q/21.+3.)*.62+fbm(Q/5.)*.30+(h>1.?.16:0.))*up*cold; alb=mix(alb,vec3(.23,.29,.39)*(.85+.3*h21(floor(P))),lie*(e.a>.5?.45:.88)); }
  if(rain>.01&&!acid&&!water){ float pud=smoothstep(.50,.60,fbm(P/27.+40.)+rain*.06)*step(h,1.)*rain; alb*=1.-.38*rain*up; shine=(.12+.88*pud)*rain*up;
    if(h<1.){ for(int k=0;k<2;k++){ vec2 g=P/19.+float(k)*.47,id=floor(g); float ph=h21(id+float(k)*9.),t=time*1.3+ph*7.,cy=floor(t); vec2 at=(vec2(h21(id+cy),h21(id+cy+4.))*.6+.2); float dd=length((g-id-at)*vec2(1.,1.35))*19.,rg=fract(t)*7.; float rr=smoothstep(1.1,.2,abs(dd-rg))*(1.-fract(t)); shine+=rr*rain*1.6; n.xy+=normalize(g-id-at+.001)*rr*.4; } n=normalize(n); } }
  // moonlight, from the north west, with long shadows
  vec2 md=normalize(vec2(-.75,-.66)); vec2 sp=P+n.xy*vec2(3.,3.);
  float reach=max(0.,(27.-h))*1.55, moon=h>25.5?1.:shade(sp,P+md*reach,9.,reach);
  float face=moon*max(0.,dot(n,normalize(vec3(md*.7,.95))));
  vec3 c=alb*(vec3(.10,.15,.25)*(.55+.45*n.z)*mix(1.,.55,mute)*air+vec3(.40,.50,.64)*(1.-mute)*face*air+vec3(1.5,1.8,2.6)*flash*(face+.10));
  c+=vec3(.20,.27,.38)*shine*(1.-mute)*moon*.30*air+vec3(1.2,1.5,2.)*flash*shine*.4;
  vec3 halo=vec3(0),lit=vec3(0);
  for(int i=0;i<nl;i++){
    vec4 l=L[i]; vec3 v=vec3(l.xy-P,l.z-h); float d=length(v*vec3(1,1,.8)); float g=length(scr-(l.xy-vec2(0,l.z)));
    halo+=C[i]*(exp(-g*g/(l.w*l.w*.045))*.055+exp(-g*g/(l.w*l.w*.0012))*.12);
    if(d>l.w)continue; float at=1.-d*d/(l.w*l.w); at*=at; at/=1.+d*d*.0007;
    float nd=max(0.,dot(n,v/max(d,.01))*.86+.14); if(nd<=0.)continue;
    float s=h>25.5&&l.z<27.?.25:shade(sp,l.xy,7.,999.); if(s>0.&&h<30.)s*=bodies(P,l.xy);
    vec3 q=C[i]*at*nd*s; lit+=q; c+=alb*q*2.6;
    if(shine>.05){vec3 r=reflect(vec3(0,.6,-.8),n);c+=C[i]*at*s*shine*(pow(max(0.,dot(r,v/max(d,.01))),10.)*.55+.03);}
    if(acid){vec3 r=reflect(vec3(0,.6,-.8),n);c+=C[i]*at*s*pow(max(0.,dot(r,v/max(d,.01))),18.)*.8;}
  }
  c/=1.+max(0.,max(c.r,max(c.g,c.b))-.55)*.8;             // many lamps never add up to white paper
  // a room whose words were taken is cold and nearly mute; one that has them back keeps its own fire
  float hd=texture(held,home(P)/map).r, dusk=smoothstep(.45,.08,hd), dawn=smoothstep(.56,.95,hd);
  c=mix(c,vec3(dot(c,vec3(.3,.5,.2)))*vec3(.50,.58,.82),dusk*.72)*(1.-.45*dusk); c+=alb*vec3(.80,.56,.20)*.46*dawn*(.92+.08*sin(time*1.3+P.x*.02));
  // a painted country already has its light in it. In sight it is itself, warmest where somebody has a lamp; a room nobody has lit is at dusk
  if(paint>.5&&!acid&&!water){ vec3 base=pow(a.rgb,vec3(2.1)); c=base*mix(vec3(.66,.64,.62),vec3(.25,.28,.52),dusk)*(.84+.16*moon)+base*min(lit,vec3(.9))*vec3(.30,.25,.18)+base*dawn*vec3(.12,.08,.02); }
  if(paint>.5&&water){ float w=vn(P*vec2(.07,.16)+vec2(time*.22,-time*.12)),r=smoothstep(.035,.0,abs(w-.5)); c=mix(vec3(.035,.115,.165),vec3(.07,.21,.24),vn(P*.05))*(1.-.35*dusk)+vec3(.30,.44,.42)*r*.45+min(lit,vec3(1.2))*vec3(.05,.06,.05); }
  c+=e.rgb*(paint>.5?1.:1.5);
  // the notes: cut in the floor, legible only by a light somebody carries
  if(e.a>.5){ float dm=distance(P,me), dp=distance(P,ptr), rd=smoothstep(104.,26.,dm)*shade(P,me,8.,999.)+smoothstep(62.,8.,dp)*.8*vis;
    float ring=pulse.w>0.?smoothstep(34.,0.,abs(distance(P,pulse.xy)-pulse.z+20.))*pulse.w*2.2:0.;
    float after=pulse.w>0.&&distance(P,pulse.xy)<pulse.z?pulse.w*.9:0.;
    float w=.75+.25*sin(time*1.6+P.x*.05+P.y*.09); c+=(vec3(1.,.68,.24)*(rd*.95*w+ring+after+.30*dawn*w)+vec3(.05,.045,.03))*(1.-dusk); }
  // low mist, lit by whatever burns inside it
  float thick=haze*.17+rain*.10+cold*.05, m=smoothstep(.46-thick,.86-thick*.6,fbm(P*.011+vec2(time*.035,time*.012))*.75+fbm(P*.035-vec2(time*.06,0.))*.35)*smoothstep(30.,0.,h*(1.-.7*haze));
  c+=m*(vec3(.030,.052,.075)*air+min(lit,vec3(1.4))*(paint>.5?.03:.10));
  if(haze>.01){ float hz=m*haze; c=mix(c,vec3(.070,.088,.018)*(1.+lit*1.9),hz*(.34+.34*fbm(P*.021-vec2(time*.05,time*.03)))); c=mix(c,c*vec3(.98,1.02,.86),haze*.7); }
  if(sky.w>.01){ float q=dot(P-vec2(0.,h*1.2),vec2(.80,-.60)),bm=smoothstep(.54,.80,vn(vec2(q/31.,time*.05))*.72+vn(vec2(q/11.+9.,time*.08))*.34)*open*sky.w; c+=bm*(1.-.8*paint)*(vec3(.17,.125,.05)*(.5+.8*vn(P*.03+time*.1))+alb*vec3(1.25,.95,.45)*(moon*.7+.1)); } c+=halo/(1.+max(halo.r,max(halo.g,halo.b))*16.*paint)*(.65+m*.8)*(1.-.65*paint);      // light may colour a painted thing, never bleach it

  if(shaft.z>0.){ vec2 v=scr-shaft.xy; v.y*=-1.; float w=15.+v.y*.10,b=(1.-pow(abs(v.x+sin(v.y*.05)*1.5)/w,2.)); if(b>0.&&v.y>-16.) c+=vec3(1.,.90,.66)*b*(.45+.55*vn(vec2(v.x*.35+9.,time*.3)))*smoothstep(150.,20.,v.y)*smoothstep(-16.,2.,v.y)*shaft.z; }
  if(body) c=max(c,pow(a.rgb,vec3(1.9))*.72);                 // however dark the room, you can tell what is in it with you
  if(a.a<.1) c=alb*(lit*1.7+vec3(.05,.07,.12))+e.rgb*1.6;     // the well keeps its own dark
  // what you remember is only a drawing of itself
  float g=dot(a.rgb,vec3(.3,.55,.15));
  float hx=texelFetch(N,ip+ivec2(1,0),0).b, hy=texelFetch(N,ip+ivec2(0,1),0).b; float ln=step(.13,abs(hx-nn.b)+abs(hy-nn.b));
  vec3 mem=vec3(.045,.066,.10)*(.25+g*1.3)+vec3(.15,.13,.09)*ln*.55;
  float veil=fbm(P*.02+time*.02); vec3 dark=vec3(.007,.011,.019)*(.5+veil);
  vec3 un=mix(dark+mem*.34+vec3(.07,.055,.03)*ln*.5,mem,known); un+=vec3(.42,.23,.07)*dawn*(.22+g)*(.35+.65*known); vec3 seenC=c; c=mix(un,c,vis);
  if(paint>.5){ vec3 base=pow(a.rgb,vec3(1.9)); un=mix(vec3(.012,.010,.030)+base*.012,base*vec3(.15,.16,.32),known); c=mix(un,seenC,vis); }
  if(nn.a<.7&&nn.a>.3) c=mix(c,max(c,e.rgb*.75),1.-vis);
  o=vec4(c,1);
}`;

GLSL.blur = GLSL.head + `
in vec2 uv; uniform sampler2D A; uniform vec2 d; uniform float cut; out vec4 o;
void main(){ vec3 c=vec3(0); float w=0.;
  for(int i=-6;i<=6;i++){float g=exp(-float(i*i)/14.);vec3 s=texture(A,uv+d*float(i)).rgb; if(cut>0.)s=max(vec3(0),s-cut)*min(1.,2./max(.01,max(s.r,max(s.g,s.b)))); c+=s*g;w+=g;}
  o=vec4(c/w,1);}`;

GLSL.final = GLSL.head + `
in vec2 uv; uniform sampler2D A,B1,B2; uniform vec2 res,off,cam; uniform float px,hurt,time; uniform vec4 pulse; out vec4 o;
void main(){
  vec2 p=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y)/px; vec2 s=vec2(textureSize(A,0));
  vec2 w=p+off;
  if(pulse.w>0.){ vec2 v=w+cam-vec2(0,48)-pulse.xy; float d=length(v); w-=v/max(d,1.)*smoothstep(26.,0.,abs(d-pulse.z))*7.*pulse.w; }
  vec3 c=texelFetch(A,ivec2(clamp(w,vec2(0),s-1.)),0).rgb;
  vec2 t=w/s; vec3 b=texture(B1,t).rgb*.34+texture(B2,t).rgb*.42; float bm=max(b.r,max(b.g,b.b)); b*=min(1.,.22/max(.001,bm))*.5+.5*min(1.,.10/max(.001,bm)); c+=b;      // a glow is a rim round a bright thing: however many go off, it never becomes a fog
  vec2 q=gl_FragCoord.xy/res-.5; c*=1.-dot(q,q)*.95;
  c+=vec3(.55,.03,.02)*hurt*smoothstep(.18,.6,length(q));
  c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);              // filmic
  c=pow(clamp(c,0.,1.),vec3(1./1.9)); 
  float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,1.14);
  c+=(h21(gl_FragCoord.xy+fract(time)*91.)-.5)*.014;
  o=vec4(c,1);
}`;
