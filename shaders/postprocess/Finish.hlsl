// Input is the unmodified filmic output from Boreal before its sRGB8 store.
Texture2D<float4> scene : register(t0);
Texture2D<float4> ink : register(t1);
Texture2D<uint> groups : register(t2);
RWTexture2D<uint> encoded : register(u0);
cbuffer Params : register(b0){
 float4 world; // EV, black fade, absolute frame, plate ID
 float4 opacity[3];
 uint4 rect;
 uint4 dims; // width, height, 10/8
}
float3 display(float3 v) {
 float3 high=1.055*pow(max(v,0.),1./2.4)-.055;
 return lerp(v*12.92,high,step(.0031308,v));
}
float3 compose(uint2 xy) {
 float3 col=0;
 if(world.y>0)col=display(saturate(scene.Load(int3(xy,0)).rgb*exp2(world.x)))*world.y;
 uint2 p=xy-rect.xy;
 if(all(p<rect.zw)){
    float4 fg=ink.Load(int3(p,0));
    uint id=groups.Load(int3(p,0));
    col=lerp(col,fg.rgb,fg.a*opacity[id/4][id%4]);
 }
 return col;
}
float dither(uint2 p) {
 uint s=(p.x*0x9e3779b9u)^(p.y*0x85ebca6bu)^(uint(world.z)*0xc2b2ae35u);
 s^=s>>16;s*=0x7feb352du;s^=s>>15;s*=0x846ca68bu;s^=s>>16;
 return (s&65535)/65536.-.5;
}
uint code(float x,float jitter){
 float a=dims.z==10?4.:1.;
 return uint(floor(x*a+.5+jitter))<<(dims.z==10?6:0);
}
[numthreads(8,8,1)]
void cs(uint3 id:SV_DispatchThreadID){
 uint2 p=id.xy*2;
 if(any(p>=dims.xy))return;
 float3 avg=0;
 [unroll]for(uint k=0;k<4;k++){
   uint2 b=p+uint2(k&1,k>>1);
   float3 rgb=compose(b);
   avg+=rgb*.25;
   float y=dot(rgb,float3(.2126,.7152,.0722));
   encoded[b]=code(16.+219.*y,dither(b));
 }
 float l=dot(avg,float3(.2126,.7152,.0722));
 uint2 uv=uint2(p.x,dims.y+id.y);
 encoded[uv]=code(128.+112.*(avg.b-l)/.9278,dither(uv));
 uv.x++;
 encoded[uv]=code(128.+112.*(avg.r-l)/.7874,dither(uv));
}
