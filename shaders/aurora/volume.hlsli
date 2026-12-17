float4 sheet(float3 P,float h,float sec,float2 music,out float structure){
     float k=ma.x;
     structure=1.;
     // Shift each fold in depth; a local eddy twists the arc without rotating the sky.
     if(k>0.){
        P.xy/=lerp(1.,mb.z,k);
        float2 pivot=float2(2.70,.38);
        float2 q=P.xy-pivot;
        float twist=k*me.y*exp(-dot(q,q)*.71);
        float sn,cs; sincos(twist,sn,cs);
        P.xy=pivot+float2(cs*q.x-sn*q.y,sn*q.x+cs*q.y);
     }
     float x=P.x-.09*(h-1.);
     float y=P.y-.225*(h-1.);
     float2 C=float2(x-3.62-.13*sin(.23*sec),y-.14+.16*cos(.18*sec));
     float rot=(1.78+.26*sin(.22*sec)+.28*(music.y-.5)+.18*(music.x-.5))*exp(-dot(C,C)*1.05);
     x+=C.x*(cos(rot)-1.)-C.y*sin(rot);
     y+=C.x*sin(rot)+C.y*(cos(rot)-1.);
     // Material coordinates shared by the three folded families.
     float along=(x-.83*y)*.769;
     float spine=along-2.10;
     float travel=along+.063*sec;
     if(k>0.)travel+=k*(mc.y-1.)*spine;
     float swell=sin(1.67*along+.21*sec+.55*sin(2.56*travel));
     float fold=.061*music.x*sin(1.43*along+.35*sec+music.y)+.155*swell+.044*sin(4.2*travel+.75*swell)+.012*sin(9.*travel+.63*swell);
     float crossArc=(y+.83*x-2.78)*.769+fold;
     float spread=1.+.10*(music.x-.5)+.073*sin(1.12*travel+.4)+.045*swell;
     if(k>0.){
         float bend=mb.x*spine*spine/(1.+.12*spine*spine);
         crossArc+=k*(bend+sin(ma.z)*spine-ma.y+(mc.z-1.)*fold);
         spread*=lerp(1.,mc.x,k);
     }
     float layer=crossArc/spread;
     float index=clamp(floor(layer/1.22+.5),-1.,1.);
     float weight=index<-.5?.35:(index>.5?.48:1.);
     float u=along+.052*sec+index*4.71+.034*swell;
     float wave=sin(2.15*u+.43*sin(3.5*u));
     // Only the large fold is shared. Each plume travels inside that fold.
     float offset=noise2(float2(1.83*u,3.+sec*.044))-.5;
     float width=.18+.096*music.x+.046*wave+.031*swell+.126*offset;
     if(k>0.){
        float branch=abs(index);
        // The ionization front breaks according to height and location, not one alpha.
        float trace=noise2(float2(.81*along+.23*index+mf.z,.59*index+mf.y));
        float matter=noise2(float2(along*1.42+mf.y,.81*h+index*.72));
        float region=.68*trace+.32*matter;
        float tear=smoothstep(.0,.29,region+.25-md.y*.73);
        float depth=1.-smoothstep(.12,.79,abs(layer)*.23+.067*abs(spine));
        float parent=lerp(1.,md.x+.28*(trace-.5),branch);
        float breakup=lerp(1.,tear,saturate(md.y*1.5));
        float aperture=saturate(md.z+.41*(depth-.62));
        float focus=lerp(1.,aperture,saturate(1.3-md.z));
        structure=lerp(1.,max(0.,parent)*breakup*focus,k);
        // An enabled score reaches an empty sky in the final chapter at either preset.
        float localLife=.58*region+.22*saturate((h-.95)*1.85)+.20*(1.-branch);
        float faded=smoothstep(.0,.37,localLife+.37-1.40*me.z);
        // Independently taper the two shoulders of the luminous arc.
        float reach=abs(spine-.30+index*.52+.46*(matter-.5));
        float support=1.-smoothstep(.38,1.54,reach);
        float shrink=smoothstep(.03,.40,1.-md.z)*smoothstep(0.,.78,k);
        structure*=lerp(1.,.09+.91*support,shrink);
        float tearPos=spine-.31+.51*index+.51*mf.z+.68*(trace-.5)+.21*(h-1.);
        float split=1.-smoothstep(.06,.66,abs(tearPos));
        float split2=1.-smoothstep(.1,.89,abs(tearPos-2.21-.58*index));
        structure*=1.-smoothstep(.29,.87,md.y)*smoothstep(0.,.74,k)*max(split,.88*split2);
        structure*=lerp(1.,faded,smoothstep(0.,.35,k));
        // Wider folds must go transparent before the nearest branch changes.
        structure*=1.-smoothstep(.39,.61,abs(layer-index*1.22))*smoothstep(.0,.34,k);

        width*=lerp(1.,mb.y,k);
        offset*=lerp(1.,me.x,k);
     }
     float delta=layer-index*1.22;
     float v=(delta-(.14*offset+.023*sin(6.1*u+wave))*(1.-smoothstep(.23,.59,abs(delta))))/width;
     return float4(v,u,weight,swell);
 }
 float4 vault(float3 d,float sec,bool detail,float2 music){
   if(ma.x>=.35 && me.z>=1.)return 0.;
   sec+=ma.x*mf.x;
   const float R=63.71;
   float b=d.z*R;
   float start=sqrt(b*b+.83*(2.*R+.83))-b;
   float endDist=min(11.5,sqrt(b*b+2.48*(2.*R+2.48))-b);
   if(start>=endDist || d.x<.1) return 0.;
   #ifdef FILM
   int steps=detail?64:19;
   #else
   int steps=detail?84:24;
   #endif
   
   float3 sum=0.;
   float optical=0.;
   float theta=atan2(d.y-.225*d.z,d.x-.09*d.z);
   float3 bright=0.;
   [unroll] for(int k=0;k<3;k++){
     float ph=theta+.018*sin(5.*theta-.24*sec+k)+k*3.1;
     float s=noise2(float2(ph*45.,2.))+ .46*noise2(float2(ph*111.,4.))+.28*noise2(float2(ph*232.,1.));
     bright[k]=.27+.97*s*s;
   }
   float knee=min(endDist,sqrt(b*b+1.23*(2.*R+1.23))-b);
   [loop] for(int i=0;i<steps;i++){
     float f=(float(i)+.5+.57*(hash(floor(d.yz*3200.))-.5))/float(steps);
     // Allocate half of the samples to the narrow emitting base.
     
     float g=max(0.,2.*f-1.);
     float r=f<.5?lerp(start,knee,f*2.):lerp(knee,endDist,g*(.34+.66*g));
     float dr=(f<.5?knee-start:(endDist-knee)*(.34+1.32*g))*2./float(steps);
     float3 P=d*r;
     float h=length(P+float3(0.,0.,R))-R;
     float structure;
     float4 coords=sheet(P,h,sec,music,structure);
     float v=coords.x,u=coords.y,weight=coords.z;
     float wave=sin(2.15*u+.43*sin(3.5*u));
     float swell=coords.w;
     // Eddies stretched along each individual fold. Local ribbons fade into a diffuse body.
     float2 gas=float2(2.32*u+.18*swell,.65*v-.085*sec);
     float cloud=noise2(gas);
     float shear=noise2(gas*float2(2.41,2.87)+cloud*1.4+3.)-.5;
     float wisps=noise2(float2(2.7*u+.21*shear,2.85*v+1.02*cloud+.32*shear));
     float core=v+.44*(cloud-.5)+.24*shear;
     float env=exp(-core*core*1.54);
     float pocket=smoothstep(.22,.81,cloud+.31*shear);
     float filaments=smoothstep(.27,.84,wisps);
     float z=h-(1.+.021*wave+.018*swell+.015*core+.046*(cloud-.5)+.021*shear);
     float plume=noise2(float2(2.74*u,4.2));
     float bundle=noise2(float2(u*10.,1.4))+.45*noise2(float2(u*24.,3.));
     float strands=.34+1.06*bundle*bundle;
     float intensity=(.49+.95*music.x)*weight*(.34+1.13*noise2(float2(u*1.33,7.)))*(.33+1.13*pocket)*(1.-smoothstep(7.,11.,r));
     intensity*=structure;
     float profile=smoothstep(-.048,.055,z)*exp(-max(0.,z)*(2.94+1.48*plume));
     float sparkle=.53+.71*pow(abs(noise2(float2(u*18.,5.1))+.48*noise2(float2(u*35.,7.))),2.);
     float shine=weight>.9?bright.y:(weight>.4?bright.z:bright.x);
     float dens=profile*(env*(.41+.96*filaments)+.24*exp(-v*v*.63))*intensity*strands*dr*lerp(.86,sparkle*shine,smoothstep(-.015,.086,z));
     float3 col=lerp(float3(.061,.91,.72),float3(.24,.48,.69),smoothstep(.01,.76,z+.18*(music.y-.5)));
     float rim=exp(-pow(abs(z-.022)*(16.+8.*plume),2.))*env*(.21+1.36*filaments)*(.44+.63*shine);
     float3 edge=rim*float3(.76,3.41,1.52)*intensity*dr*(.67+.31*strands)*smoothstep(.014,.115,d.z);
     sum+=exp(-optical)*(dens*col*.84+edge);
     optical+=.24*dens;
   }
   return float4(sum*.85,1.-exp(-optical));
 }
