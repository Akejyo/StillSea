#define FILM 1
Texture2D Luna:register(t0);
Texture2D StarMap:register(t1);
SamplerState LunaSampler:register(s0);
SamplerState StarMapSampler:register(s1);
cbuffer Frame:register(b0){
 float4 Song,WaveA,Galaxy,Meteor,WaveB,SkyTint,Air,Light,Veil,SeaTint,Surface,Mist,RangeCtl,Optics,Scatter,Warm,SunCtl,Glint,MorphA,MorphB,MorphC,MorphD,MorphE,MorphF;
 float4 viewport;
};
#ifdef DIRECTED
#include "common/direction.hlsli"
#endif
float4 vs(uint i:SV_VertexID):SV_Position{
 return float4(i==1?3.:-1.,i==2?-3.:1.,0.,1.);
}
float3 night(float3 ToEye,float SeaLayer){
#include "Night.hlsl"
}
float4 ps(float4 pixel:SV_Position):SV_Target{
 float2 p=(pixel.xy-.5*viewport.xy)*float2(2.,-2.)/viewport.x;
#ifdef DIRECTED
 float angle=radians(Galaxy.w);
 p*=tan(radians(pair12(Glint.w).y*.05)*.5);
 float3 d=float3(cos(angle)-p.y*sin(angle),p.x,sin(angle)+cos(angle)*p.y);
#else
 float3 d=float3(.99026807-p.y*.1391731,p.x,.1391731+.99026807*p.y);
#endif
 float3 v=max(0.,night(-d,d.z<0.?1.:0.));
 v*=.73;
 float3 mapped=saturate((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14));
#ifdef DIRECTED
 mapped*=1.+MorphE.w*float3(.22,.02,-.21);
 mapped=lerp(dot(mapped,float3(.2126,.7152,.0722)).xxx,mapped,MorphC.w);
 mapped=pow(max(mapped,0.),MorphB.w);
 mapped*=lerp(1.,MorphD.w,smoothstep(.12,.9,max(mapped.r,max(mapped.g,mapped.b))));
 mapped=saturate(mapped);
#endif
 return float4(mapped,1.);
}
