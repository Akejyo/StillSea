// NASA SVS Deep Star Maps 2020. Rotate the galactic equator up the
 // open left sky. The atlas stores increasing galactic longitude to the left.
 float3 starlight(float3 d,Texture2D atlas,SamplerState atlasSamp,float2 drive,float lift){
   float3 core=normalize(float3(1.,-.55,.45));
   float3 pole=normalize(float3(-.78,-.6,1.));
   float3 side=cross(pole,core);
   float2 uv=.5+float2(atan2(dot(d,side),dot(d,core))/6.2831853,
                         -asin(clamp(dot(d,pole),-1.,1.))/3.14159265);
   float3 rgb=max(0.,atlas.SampleLevel(atlasSamp,uv,0.).rgb);
   float3 soft=max(0.,atlas.SampleLevel(atlasSamp,uv,2.25).rgb);
   float3 weights=float3(.22,.69,.09);
   float dust=dot(soft,weights);
   float peak=max(0.,dot(rgb,weights)-1.32*dust);
   float3 tone=lerp(float3(.46,.67,1.),float3(.94,.88,1.),smoothstep(.045,.24,dust));
   float3 band=tone*.34*dust/(1.+3.7*dust)*(1.+.36*drive.x);
   // Raise the Milky Way only in the open sky. Use the middle mip to
   // resolve lanes of dust without multiplying the sharp stellar peaks.
   float left=1.-smoothstep(-.64,-.29,d.y/max(.1,d.x));
   float high=smoothstep(.19,.43,d.z);
   float latitude=abs(dot(d,pole));
   float arc=1.-smoothstep(.065,.27,latitude);
   float fine=dot(max(0.,atlas.SampleLevel(atlasSamp,uv,1.05).rgb),weights);
   float structure=clamp((fine-dust)/(.018+dust),-.65,.64);
   float boost=left*high*arc*lift*smoothstep(.005,.036,dust);
   band+=band*float3(4.5,5.25,6.2)*boost*(1.+.91*structure);
   float3 points=lerp(float3(.69,.83,1.),min(1.35,rgb/max(.001,dot(rgb,weights))),.40)
                  *(1.35*peak*peak/(.58+peak*peak));
#ifdef DIRECTED
   return (band*tint8(MorphF.w)*RangeCtl.w+points*drive.y)*smoothstep(.055,.29,d.z);
#else
   return (band+points)*drive.y*smoothstep(.055,.29,d.z);
#endif
 }
 // Project a short luminous path on the distant sky. Its direction and
 // speed are constant during one pass. Each point fades from its own time
 // of passage, so the faint train stays behind as the head disappears.
 float3 streak(float3 d,float3 e,float3 axis,float D){
   if(e.y<=0. || e.x<-.46 || e.x>.61 || d.x<=.1)return 0.;
   float2 uv=d.yz/d.x;
   float seed=e.z;
   float h=.23+.17*frac(seed*.618034);
   float m=1.-1./(D*D);
   float aa=m-axis.y*axis.y, b=axis.x*axis.y;
   float limb=(b-sqrt(max(0.,b*b-aa*(m*(1.+h*h)-axis.x*axis.x))))/aa;
   float2 dir=normalize(float2(1.,-.32-.64*frac(seed*.41421)));
   float speed=.68+.28*frac(seed*.73205);
   float crossing=.105+.075*frac(seed*.31784);
   float2 q=uv-float2(limb,h);
   float passage=crossing+dot(q,dir)/speed;
   float elapsed=e.x-passage;
   float lateral=abs(dot(q,float2(dir.y,-dir.x)));
   float burn=smoothstep(-.44,-.075,passage)*(1.-smoothstep(.025,.215,passage));
   float flare=.61+.70*exp(-pow(abs(passage+.006)*21.,2.));
   float age=max(0.,elapsed);
   float width=.00112+.00058*flare;
   float spine=exp(-pow(lateral/width,2.));
   float halo=exp(-pow(lateral/(width*3.15),2.));
   float shutter=smoothstep(-.008,.003,elapsed);
   float hot=exp(-age*26.)*(spine+.089*halo);
   float train=exp(-age*9.)*(.155*spine+.018*halo)*(1.-smoothstep(.16,.44,age));
   float3 head=lerp(float3(.74,.87,1.),float3(1.,.96,.85),smoothstep(-.25,.06,passage));
   return (head*hot+float3(.92,.70,.48)*train)*shutter*burn*flare*e.y*3.85;
 }
