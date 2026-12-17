// Drifting aurora study. Coordinates in the camera's world-space +X direction.
struct LunarField {
#ifdef DIRECTED
 float reflected;
#endif
 // Frame constants in shell coordinates. The same field is queried by reflected rays.
 float3 ma,mb,mc,md,me,mf;
 // Local sea coordinates in metres: +X away from the eye, +Y to the right.
 // As X falls, Y/X increases: the dominant crest sweeps down and to the
 // right in perspective. Its left shoulder spreads into the reflection.
 float swell(float2 p, float3 eventData) {
   float age=eventData.x, level=eventData.y, seed=eventData.z;
   if(level<=0. || age>=5.4) return 0.;
   float life=smoothstep(0.,.72,age)*(1.-smoothstep(4.25,5.4,age));
   float range=11.8-2.50*age;
   float lateral=p.y-(.44*range+.61);
   float span=1.05+4.15*smoothstep(.15,2.65,age);
   float spread=exp(-.79*lateral*lateral/(span*span));
   float bend=.17*sin(1.36*p.y+.51*age+seed)+.056*sin(2.87*p.y-.81*age+seed);
   float s=p.x-range+(.20+.06*sin(seed))*lateral+.019*lateral*lateral+bend;
   float k=1.78+.12*cos(seed);
   float phase=k*s;
   float primary=(cos(phase)+.14*cos(2.*phase))*exp(-.29*s*s);
   float tail=s-3.10-.18*sin(p.y+seed);
   float wake=.32*cos(2.42*tail+.34*age)*exp(-.54*tail*tail);
   float uneven=.94+.12*sin(.89*p.y-.5*age+seed)+.06*cos(2.31*p.y+seed);
   return (.055+.088*level)*life*spread*uneven*(primary+wake);
 }
 float surfaceZ(float2 p,float3 a,float3 b){
   return swell(p,a)+swell(p,b);
 }
 float hash(float2 p){
   float3 a=frac(p.xyx*float3(.1031,.1030,.0973));
   a+=dot(a,a.yzx+33.33);
   return frac((a.x+a.y)*a.z);
 }
 float noise2(float2 p){
   float2 i=floor(p),f=frac(p); f=f*f*(3.-2.*f);
   return lerp(lerp(hash(i),hash(i+float2(1,0)),f.x),lerp(hash(i+float2(0,1)),hash(i+1.),f.x),f.y);
 }
 float fb(float2 p){
   float v=0.,w=.52;
   [unroll] for(int i=0;i<6;i++){
     v+=w*noise2(p);p=float2(1.68*p.x+1.21*p.y,1.68*p.y-1.21*p.x)+4.2;w*=.51;
   }
   return v;
 }
 // Integrate emission between curved atmospheric shells. One unit is 100 km.
