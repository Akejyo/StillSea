LunarField lf;
#ifdef DIRECTED
lf.reflected=0.;
#else
#define EYE_HEIGHT 1.10
#endif
lf.ma=MorphA.xyz;lf.mb=MorphB.xyz;lf.mc=MorphC.xyz;
lf.md=MorphD.xyz;lf.me=MorphE.xyz;lf.mf=MorphF.xyz;
float FlowSeconds=Song.x;
float2 audioCurve=Song.yz;
float3 ray=-normalize(ToEye);
float2 xy=ray.xy*EYE_HEIGHT/max(.0001,-ray.z);
float footprint=max(length(ddx(xy)),length(ddy(xy)))*lerp(1.,Optics.z,smoothstep(RangeCtl.y,RangeCtl.z,length(xy)));

float3 result=float3(0.,0.,0.);
if(SeaLayer<.5){result=lf.space(ray,Luna,LunaSampler,true,FlowSeconds,audioCurve,Galaxy.xyz,StarMap,StarMapSampler,Meteor.xyz,SkyTint.xyz,Air.xyz,Light.xyz,Veil.xyz,Surface.y,Scatter.xyz,Warm.xyz,SunCtl.x*SunCtl.y);
}else{
