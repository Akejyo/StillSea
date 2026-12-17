desc={w,h,1,1,DXGI_FORMAT_R16G16B16A16_FLOAT,{1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET,0,0};
 ID3D11Texture2D *scene,*out,*staging[5];ID3D11RenderTargetView* rtv;ID3D11ShaderResourceView* sceneView;
 OK(dev->CreateTexture2D(&desc,0,&scene)); OK(dev->CreateRenderTargetView(scene,0,&rtv));
 OK(dev->CreateShaderResourceView(scene,nullptr,&sceneView));
 D3D11_VIEWPORT vp={0,0,(float)w,(float)h,0,1}; ctx->RSSetViewports(1,&vp);
 ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
 auto code=compile("cs","cs_5_0");ID3D11ComputeShader *cs;
 OK(dev->CreateComputeShader(code->GetBufferPointer(),code->GetBufferSize(),0,&cs));
 ctx->CSSetShader(cs,0,0);
 const UINT bits=_wtoi(argv[5]),stride=w*(bits==10?2:1),rows=h*3/2;
 desc={w,rows,1,1,bits==10?DXGI_FORMAT_R16_UINT:DXGI_FORMAT_R8_UINT,{1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_UNORDERED_ACCESS,0,0};
 ID3D11UnorderedAccessView* uav;
 OK(dev->CreateTexture2D(&desc,0,&out));OK(dev->CreateUnorderedAccessView(out,nullptr,&uav));
 ctx->CSSetUnorderedAccessViews(0,1,&uav,nullptr);
 desc.BindFlags=0;desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
 for(auto& st:staging)OK(dev->CreateTexture2D(&desc,0,&st));
 struct Plate{UINT box[4];__int64 pos;};
 std::vector<Plate> plates;
 FILE *pack=_wfopen(argv[4],L"rb");if(!pack)return 11;
 Plate pl={};
 while(fread(pl.box,16,1,pack)){
   if(!pl.box[2]||!pl.box[3]||pl.box[2]>w||pl.box[3]>h)return 12;
   pl.pos=_ftelli64(pack);
   if(_fseeki64(pack,5LL*pl.box[2]*pl.box[3],SEEK_CUR))return 12;
   plates.push_back(pl);
 }
 // Only the current cropped plate and opacity mask occupy GPU memory.
 ID3D11ShaderResourceView *rgba=nullptr,*idx=nullptr;
 size_t active=plates.size();
 float frame[100]={};frame[96]=(float)w;frame[97]=(float)h;
 struct Post{float v[16];UINT box[4],dims[4];}post={{},{},{w,h,bits,0}};
 ID3D11Buffer *cb,*params;D3D11_BUFFER_DESC bd={sizeof(frame),D3D11_USAGE_DEFAULT,D3D11_BIND_CONSTANT_BUFFER,0,0,0};
 OK(dev->CreateBuffer(&bd,0,&cb));ctx->PSSetConstantBuffers(0,1,&cb);
 bd.ByteWidth=sizeof(Post);OK(dev->CreateBuffer(&bd,0,&params));ctx->CSSetConstantBuffers(0,1,&params);
 ID3D11Query *disjoint,*ticks[5][3];D3D11_QUERY_DESC dsc={D3D11_QUERY_TIMESTAMP_DISJOINT,0};
 OK(dev->CreateQuery(&dsc,&disjoint));dsc.Query=D3D11_QUERY_TIMESTAMP;
 for(auto& qs:ticks)for(auto& q:qs)OK(dev->CreateQuery(&dsc,&q));
 ctx->Begin(disjoint);
 int done=0;UINT64 draw=0,finish=0;
 std::vector<unsigned char> packed(stride*rows);
 auto drain=[&](){
   auto st=staging[done%5];D3D11_MAPPED_SUBRESOURCE m;
   OK(ctx->Map(st,0,D3D11_MAP_READ,0,&m));
   if(m.RowPitch==stride)memcpy(packed.data(),m.pData,packed.size());
   else for(UINT y=0;y<rows;y++)memcpy(packed.data()+y*stride,(BYTE*)m.pData+y*m.RowPitch,stride);
   ctx->Unmap(st,0);
   UINT64 tt[3]={};
   for(int k=0;k<3;k++){HRESULT hr;while((hr=ctx->GetData(ticks[done%5][k],&tt[k],sizeof(UINT64),0))==S_FALSE)Sleep(0);if(FAILED(hr))exit(19);}
   draw+=tt[1]-tt[0];finish+=tt[2]-tt[1];
   if(fwrite(packed.data(),1,packed.size(),stdout)!=packed.size())exit(5);
   done++;
   if(done%4==0){fprintf(stderr,"%d frames\n",done);fflush(stderr);}
 };
 auto ready=std::chrono::steady_clock::now();
 // Test-only readback of both actual D3D constant buffers after UpdateSubresource.
 const bool audit=_wgetenv(L"STILLSEA_VERIFY_CONSTANTS")!=nullptr;
 auto checkBuffer=[&](ID3D11Buffer *buffer, const void *expected){
    D3D11_BUFFER_DESC spec={};
    buffer->GetDesc(&spec);
    spec.Usage=D3D11_USAGE_STAGING;spec.BindFlags=0;spec.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    ID3D11Buffer *copy=nullptr;
    OK(dev->CreateBuffer(&spec,nullptr,&copy));
    ctx->CopyResource(copy,buffer);
    D3D11_MAPPED_SUBRESOURCE data={};
    OK(ctx->Map(copy,0,D3D11_MAP_READ,0,&data));
    if(memcmp(data.pData,expected,spec.ByteWidth)!=0){fprintf(stderr,"Constant buffer mismatch\n");exit(21);}
    ctx->Unmap(copy,0);copy->Release();
 };
 int n=0;
 static_assert(sizeof(Post)==96 && sizeof(frame)==400);
 Packet packet;
 while(fread(&packet,sizeof(packet),1,frames)==1){
   memcpy(frame,packet.scene,sizeof(packet.scene));memcpy(post.v,packet.post,sizeof(packet.post));
   if(!(post.v[3]>=0 && post.v[3]<plates.size()))return 13;
   if(n>=5)drain();
   auto& p=plates.at(size_t(post.v[3])); memcpy(post.box,p.box,sizeof(p.box));
   if(active!=size_t(post.v[3])){
     if(_fseeki64(pack,p.pos,SEEK_SET))return 12;
     for(int k=0;k<2;k++){
       auto& view=k?idx:rgba;
       if(view){view->Release();view=nullptr;}
       UINT row=p.box[2]*(k?1:4);
       std::vector<unsigned char> data(size_t(row)*p.box[3]);
       if(fread(data.data(),1,data.size(),pack)!=data.size())return 12;
       D3D11_TEXTURE2D_DESC d={p.box[2],p.box[3],1,1,k?DXGI_FORMAT_R8_UINT:DXGI_FORMAT_R8G8B8A8_UNORM,{1,0},D3D11_USAGE_IMMUTABLE,D3D11_BIND_SHADER_RESOURCE,0,0};
       D3D11_SUBRESOURCE_DATA init={data.data(),row,0};ID3D11Texture2D *t;
       OK(dev->CreateTexture2D(&d,&init,&t));OK(dev->CreateShaderResourceView(t,nullptr,&view));t->Release();
     }
     active=size_t(post.v[3]);
   }
   ctx->UpdateSubresource(cb,0,0,frame,0,0);ctx->UpdateSubresource(params,0,0,&post,0,0);
   if(audit){checkBuffer(cb,frame);checkBuffer(params,&post);}
   auto &qq=ticks[n%5];ctx->End(qq[0]);
   ctx->OMSetRenderTargets(1,&rtv,0);ctx->Draw(3,0);ctx->OMSetRenderTargets(0,nullptr,0);
   ctx->End(qq[1]);
   ID3D11ShaderResourceView *sources[]={sceneView,rgba,idx};
   ctx->CSSetShaderResources(0,3,sources);ctx->Dispatch((w+15)/16,(h+15)/16,1);ID3D11ShaderResourceView *clearViews[3]={};ctx->CSSetShaderResources(0,3,clearViews);
   ctx->End(qq[2]);ctx->CopyResource(staging[n%5],out);n++;
 }
 if(audit)fprintf(stderr,"D3D constants verified %d\n",n);
 fclose(pack); if(rgba)rgba->Release(); if(idx)idx->Release();
 ctx->End(disjoint);
 while(done<n)drain();
 D3D11_QUERY_DATA_TIMESTAMP_DISJOINT times={};HRESULT hr;
 while((hr=ctx->GetData(disjoint,&times,sizeof(times),0))==S_FALSE)Sleep(0);if(FAILED(hr))exit(19);
 double secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-ready).count();
 fprintf(stderr,"{\"frames\":%d,\"seconds\":%.6f,\"draw_s\":%.6f,\"post_s\":%.6f,\"disjoint\":%d}\n",done,secs,draw/double(times.Frequency),finish/double(times.Frequency),int(times.Disjoint));
 return ferror(frames)||fflush(stdout)!=0;
}
