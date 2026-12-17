// Integer encodings fit exactly into the 24-bit significand of float32.
float2 pair12(float code){
 uint n=uint(code);return float2(n&4095u,n>>12);
}
float3 tint8(float code){
 uint n=uint(code);return float3(n&255u,(n>>8)&255u,n>>16)/127.;
}
#define EYE_HEIGHT (pair12(Glint.w).x*.001)
