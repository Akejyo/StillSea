float clock=FlowSeconds;
#ifdef DIRECTED
clock=WaveA.w;
#endif
float2 baseXY=xy;
float2 slope=0.;
// Find the first intersection with the long waves, including at grazing
// angles where a single projected height lookup would fold over itself.
float2 largeSlope=0.;
float baseZ=0.;
float3 wa=WaveA.xyz;float3 wb=WaveB.xyz;
if(baseXY.x<24. && (WaveA.y>0. || WaveB.y>0.)){
 float nearZ=.235;
 float farZ=-.235;
 [loop] for(int j=1;j<=16;j++){
   float z=.235-.47*(float(j)/16.);
   float2 p=baseXY*(1.-z/EYE_HEIGHT);
   if(z<=Surface.z*lf.surfaceZ(p,wa,wb)){
     farZ=z;
     break;
   }
   nearZ=z;
 }
 [unroll] for(int refine=0;refine<6;refine++){
   float z=.5*(nearZ+farZ);
   float2 p=baseXY*(1.-z/EYE_HEIGHT);
   if(z>Surface.z*lf.surfaceZ(p,wa,wb))nearZ=z;
   else farZ=z;
 }
 baseZ=.5*(nearZ+farZ);
 xy=baseXY*(1.-baseZ/EYE_HEIGHT);
 float2 dx=float2(.012,0.);
 largeSlope=-Surface.z*float2(
   lf.surfaceZ(xy+dx,WaveA.xyz,WaveB.xyz)-lf.surfaceZ(xy-dx,WaveA.xyz,WaveB.xyz),
   lf.surfaceZ(xy+dx.yx,WaveA.xyz,WaveB.xyz)-lf.surfaceZ(xy-dx.yx,WaveA.xyz,WaveB.xyz)
 )/(2.*dx.x);
}
// Wind waves travel continuously, independently of the transport envelopes.
[unroll] for(int iteration=0;iteration<2;iteration++){
 float height=0.;
 slope=largeSlope;
 float2 axis=float2(.87,.49);
 float k=1.58;
 [unroll] for(int i=0;i<11;i++){
   float omega=sqrt(9.81*k+.000074*k*k);
   float phase=k*dot(xy,axis)-clock*omega*.59+3.72*i+.39*sin(dot(xy,axis.yx)*k*.51-clock*.48+i);
   float visible=1.-smoothstep(.6,3.25,footprint*k*Glint.z);
   float strength=(.024+.008*cos(2.7*i))*visible*lerp(1.,.40,smoothstep(10.,55.,k));
#ifdef DIRECTED
   strength*=WaveB.w;
#endif
   height+=strength*sin(phase)/k;
   slope-=strength*cos(phase)*axis;
   axis=float2(.41*axis.x+.912*axis.y,.41*axis.y-.912*axis.x);
   k*=1.63;
 }
 if(iteration==0)xy=baseXY*(1.-(baseZ+height*(1.-smoothstep(.12,.6,footprint)))/EYE_HEIGHT);
}
// The distance is slant range in metres, independent of resolution and pitch.
float mu=saturate(-ray.z);
float rangeM=EYE_HEIGHT/max(mu,.00001);
float filtered=smoothstep(RangeCtl.y,RangeCtl.z,rangeM);
float3 n=normalize(float3(slope*Surface.x*(1.-filtered),1.));
#ifdef DIRECTED
float3 r=reflect(ray,normalize(float3(n.xy*Scatter.w,n.z)));
#else
float3 r=reflect(ray,n);
#endif
r.z=abs(r.z);
float incidence=saturate(dot(-ray,n));
float f=Optics.x+(1.-Optics.x)*pow(1.-incidence,5.);
float grazing=1.-smoothstep(0.,Optics.y,mu);
// Keep the distant reflected ray on the same sky hemisphere, converge
// to the actual radiance at tangency. The water tint affects near water only.
float3 lobe=Scatter.xyz;
lobe.y*=lerp(Glint.x,1.,grazing);
#ifdef DIRECTED
lf.reflected=1.-grazing;
clock=FlowSeconds;
#endif
float3 env=lf.space(r,Luna,LunaSampler,false,clock,audioCurve,Galaxy.xyz,StarMap,StarMapSampler,Meteor.xyz,SkyTint.xyz,Air.xyz,Light.xyz,Veil.xyz,Surface.y,lobe,Warm.xyz,SunCtl.x*SunCtl.y*lerp(Glint.y,1.,grazing));
#ifdef DIRECTED
lf.reflected=0.;
env*=lerp(Optics.w,1.,grazing)*lerp(1.,SunCtl.w,(1.-grazing)*smoothstep(.018,.26,max(env.r,max(env.g,env.b))));
#endif
float3 colorBody=SeaTint.xyz*float3(.0015,.0045,.008);
float3 response=SeaTint.xyz*(.32+.46*exp(-abs(ray.y+.287)*6.));
float3 water=(1.-grazing)*colorBody+env*f*lerp(response,float3(1.,1.,1.),grazing);
// Single-scattering approximation. Sample the same atmospheric, lunar and
// twilight terms seen along the observer's bearing, before exposure.
float3 horizonRay=normalize(float3(normalize(ray.xy),SunCtl.z*(1.-grazing)));
float3 fog=lf.space(horizonRay,Luna,LunaSampler,false,clock,audioCurve,Galaxy.xyz,StarMap,StarMapSampler,Meteor.xyz,SkyTint.xyz,Air.xyz,Light.xyz,Veil.xyz,Surface.y,Scatter.xyz,Warm.xyz,SunCtl.x*SunCtl.y);
float sigma=lerp(Mist.y,Mist.z,saturate(max(Surface.y,SunCtl.y)));
float path=max(0.,rangeM-Mist.x)*(1.-smoothstep(0.,RangeCtl.x,mu));
float trans=exp(-path*sigma*Air.z);
result=lerp(fog,water,trans);
}
return result;
