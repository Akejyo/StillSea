float3 space(float3 d,Texture2D tex,SamplerState smp,bool detail,float sec,float2 music,float3 galaxy,Texture2D skyMap,SamplerState skySampler,float3 meteor,float3 tint,float3 airCtl,float3 lightCtl,float3 veil,float dawn,float3 beam,float3 warmth,float power){
   float2 p=float2(atan2(d.y,d.x),asin(clamp(d.z,-1.,1.)));
   // Match B's horizontal tangent rays. Unit radius, origin at the eye.
#ifdef DIRECTED
   float D=1.82501167/Air.w;
   float2 angles=radians(pair12(Light.w)*.05-float2(90.,60.));
   float3 axis=float3(cos(angles.x)*cos(angles.y),sin(angles.x)*cos(angles.y),sin(angles.y));
   float3 east=float3(-sin(angles.x),cos(angles.x),0.);
   float2 reflectGains=pair12(Warm.w)*.001;
   float2 phaseEdge=pair12(SeaTint.w);
   float2 atmosphere=pair12(Surface.w)*.001;
   float2 lightGains=pair12(Mist.w)*.001;
   airCtl.x*=lerp(1.,reflectGains.x,reflected);
   veil*=lerp(1.,reflectGains.y,reflected);
   tint*=lerp(tint8(SkyTint.w),tint8(MorphA.w),smoothstep(.0,.6,abs(d.z)));
#else
   const float D=1.82501167;
   float3 axis=float3(cos(.20198419),sin(.20198419),0.);
   float3 east=float3(-axis.y,axis.x,0.);
#endif
   float3 center=axis*D;
   float projection=dot(d,center);
   float disc=1.-(D*D-projection*projection);
   float a=projection>0.?sqrt(max(0.,1.-disc)):2.;
   float3 c=float3(.002,.004,.007)+float3(.014,.019,.026)*exp(-6.*abs(d.z));
   float4 ribbon=vault(d,sec,detail,music);
   // Thin the outer folds first. The same per-ray mask is used in reflection.
   float coverage=smoothstep(.0,.28,lightCtl.z-.35*abs(d.y-.08)-.13*d.z);
   ribbon.rgb*=veil*lightCtl.y*coverage;
   ribbon.a*=saturate(lightCtl.y)*coverage;
   c*=tint*lightCtl.x;
   // A ray that hits the sphere cannot see any part of the distant sky,
   // including the entire width of the meteor, its halo and its afterglow.
#ifdef DIRECTED
   if(detail){
     float gap=lerp(1.,a-1.,saturate(airCtl.x));
#else
   if(detail && a>1.){
     float gap=a-1.;
#endif
     float clearSky=1.-smoothstep(.003,.085,max(ribbon.g,ribbon.b));
     float lift=galaxy.z*smoothstep(.10,.29,gap)*(1.-smoothstep(.002,.032,max(ribbon.g,ribbon.b)));
     float3 sky=starlight(d,skyMap,skySampler,galaxy.xy,lift);
     c+=sky*clearSky*smoothstep(.0,.095,gap);
     c+=streak(d,meteor,axis,D)*smoothstep(0.,.003,gap)*(.32+.68*clearSky);
   }
   // Optical depth increases towards the sea, with a high-altitude floor.
   float el=abs(d.z);
   float drift=fb(float2(p.x*3.8,el*27.+.6*noise2(p*8.)))-.5;
   float low=exp(-el*7.);
   float bank=exp(-el*25.);
#ifdef DIRECTED
   float transmit=exp((-.87*atmosphere.y-(1.56*low+1.55*bank)*atmosphere.x-.47*drift*(.25+low))*airCtl.z);
#else
   float transmit=exp((- .87-1.56*low-1.55*bank-.47*drift*(.25+low))*airCtl.z);
 #endif
   float outside=max(0.,a-1.);
   c+=airCtl.x*float3(.78,.9,1.)*(.004*exp(-outside*4.)+.021*exp(-outside*25.));
   float soft=.009+.019*low;
#ifdef DIRECTED
   soft*=phaseEdge.y*.001;
#endif
   float disk=1.-smoothstep(1.-soft,1.+soft,a);
   if(a<1.+soft && projection>0.){
     float t=projection-sqrt(max(0.,disc));
     float3 surface=normalize(t*d-center);
     float3 n=float3(dot(surface,east),surface.z,-dot(surface,axis));
#ifdef DIRECTED
     n.y=dot(surface,cross(axis,east));
#endif
     float2 st=float2(.5+atan2(n.x,n.z)/6.2831853,.5-asin(clamp(n.y,-1.,1.))/3.14159265);
     float3 lunar=tex.SampleLevel(smp,st,detail?.2:2.5).rgb;
     // Small disk footprint on the lunar data only. Keep the foreground clear.
     if(detail){
       float2 stepUV=(2.35+4.*low)/float2(4096.,2048.);
       float3 blur=0.;
       [unroll] for(int j=0;j<12;j++){
          float angle=j*2.39996323;
          float2 delta=float2(cos(angle),sin(angle))*sqrt((j+.5)/12.);
          blur+=tex.SampleLevel(smp,st+stepUV*delta,0.).rgb;
       }
       lunar=lerp(lunar,blur/12.,.72);
     }
     float lum=lunar.r;
     float3 longitude=normalize(float3(n.z,0.,-n.x));
     float3 latitude=cross(n,longitude);
     float3 terrain=normalize(n-longitude*(lunar.g-.5)-latitude*(lunar.b-.5));
     float3 sun=normalize(float3(-.95,.24,-.26));
#ifdef DIRECTED
     sun=normalize(float3(-.95,.24,phaseEdge.x*.001-1.5));
     lum=pow(max(.00001,lum),airCtl.y);
#endif
     float light=saturate(dot(terrain,sun))*smoothstep(-.033,.027,dot(n,sun));
     float relief=.065+.96*smoothstep(.135,.64,lum);
     float brightness=relief*(.009+2.35*light);
     float3 rock=brightness*float3(.907,.939,.987);

#ifdef DIRECTED
     c=lerp(c,rock*lightGains.x*tint8(Veil.w),disk*saturate(airCtl.x));
#else
     c=lerp(c,rock*airCtl.y,disk*saturate(airCtl.x));
#endif
   }
   // Scatter pale light from the sunlit limb into the adjacent sky and shadow.
   float3 air=float3(.002,.0035,.007)+float3(.008,.013,.021)*low*(1.+.59*drift);
   float silver=exp(-abs(a-1.)*7.)*smoothstep(.08,.39,axis.y-d.y);
   air*=tint*lightCtl.x;
#ifdef DIRECTED
   air*=lightGains.y;
#endif
   air+=airCtl.x*float3(.094,.113,.126)*silver*.32*(1.-.93*bank);
   c=lerp(air+airCtl.x*disk*float3(.005,.007,.009)*(1.-bank),c,transmit);

   // Distant warm haze below a blue zenith, evaluated before the foreground curtain.
   float glow=exp(-el*5.3)*(.43+.57*exp(-2.6*(d.y-.29)*(d.y-.29)));
   c+=lerp(float3(.45,.74,1.35),float3(1.37,1.27,.93),smoothstep(.15,.46,dawn))*dawn*(float3(.036,.064,.143)+glow*float3(.56,.225,.12));
   // Twilight light is a finite lobe on the sky hemisphere, with its
   // maximum below the horizon. There is no disk or screen-space glow.
   float2 az=normalize(d.xy+float2(1e-7,0.));
   float azChord=2.*max(0.,1.-dot(az,float2(cos(beam.x),sin(beam.x))));
   float angular=exp(-.5*azChord/max(.00001,beam.y*beam.y));
   float altitude=asin(saturate(el));
   float vertical=exp(-altitude/max(.001,beam.z));
   c+=warmth*power*angular*vertical;
   float3 polar=ribbon.rgb*(.86-.66*low);
   c=c*(1.-ribbon.a)+polar;
   
   return c;
 }
};
