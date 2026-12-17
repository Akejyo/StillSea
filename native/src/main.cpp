#include <d3d11.h>
#include <d3dcompiler.h>
#include <dxgi.h>
#include <cstdio>
#include <filesystem>
#include <cstddef>
namespace fs=std::filesystem;
fs::path cacheDir;
bool allowCompile=false;
struct alignas(16) Packet {float scene[24][4];float post[4][4];};
static_assert(sizeof(Packet)==448 && offsetof(Packet,post)==384);
#include <vector>
#include <chrono>
#include <fcntl.h>
#include <io.h>
#include <cstring>
#define OK(x) do{HRESULT hr=(x);if(FAILED(hr)){fprintf(stderr,"D3D11 line %d: %08lx\n",__LINE__,hr);exit(1);}}while(0)
ID3DBlob* compile(const char* entry,const char* target){
 ID3DBlob *code=nullptr,*msg=nullptr;
 auto path=cacheDir/(std::string(entry)+".cso");auto cache=path.c_str();
 if(SUCCEEDED(D3DReadFileToBlob(cache,&code)))return code;
 if(!allowCompile){fprintf(stderr,"Missing shader %s.cso. Restore the package or rebuild from source.\n",entry);exit(2);}
 D3D_SHADER_MACRO flags[]={{"DIRECTED","1"},{nullptr,nullptr}};
 bool directed=strcmp(entry,"directed")==0;
 HRESULT result=D3DCompileFromFile(entry[0]=='c'?L"postprocess/Finish.hlsl":L"Film.hlsl",directed?flags:nullptr,D3D_COMPILE_STANDARD_FILE_INCLUDE,directed?"ps":entry,target,D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&msg);
 if(msg&&FAILED(result))fprintf(stderr,"%s\n",(const char*)msg->GetBufferPointer());
 OK(result);OK(D3DWriteBlobToFile(code,cache,TRUE));return code;
}
int wmain(int argc,wchar_t** argv){
 if(argc==2 && wcscmp(argv[1],L"--version")==0){puts("StillSea Renderer v" STILLSEA_VERSION);return 0;}
 if(argc==2 && wcscmp(argv[1],L"--layout")==0){
   printf("%zu %zu %zu\n",sizeof(Packet),offsetof(Packet,post),sizeof(float[4]));return 0;
 }
 bool probe=argc==2 && wcscmp(argv[1],L"--probe")==0;
 bool build=argc==3 && wcscmp(argv[1],L"--compile")==0;
 if(!probe && !build && argc!=8){fprintf(stderr,"Expected width height frames plates bits cache textures\n");return 2;}
 IDXGIFactory *factory; OK(CreateDXGIFactory(__uuidof(IDXGIFactory),(void**)&factory));
 IDXGIAdapter* gpu=nullptr; DXGI_ADAPTER_DESC info={};
 for(UINT i=0;factory->EnumAdapters(i,&gpu)==S_OK;i++){
   gpu->GetDesc(&info);if(info.VendorId==0x10de)break;
   gpu->Release();gpu=nullptr;
 }
 if(!gpu){fprintf(stderr,"NVIDIA DXGI adapter required\n");return 14;}
 ID3D11Device* dev; ID3D11DeviceContext* ctx;
 OK(D3D11CreateDevice(gpu,gpu?D3D_DRIVER_TYPE_UNKNOWN:D3D_DRIVER_TYPE_HARDWARE,0,0,0,0,D3D11_SDK_VERSION,&dev,0,&ctx));
 if(dev->GetFeatureLevel()<D3D_FEATURE_LEVEL_11_0)return 15;
 for(auto fmt:{DXGI_FORMAT_R16G16B16A16_FLOAT,DXGI_FORMAT_R8G8B8A8_UNORM_SRGB,DXGI_FORMAT_R8G8B8A8_UNORM,DXGI_FORMAT_R8_UINT,DXGI_FORMAT_R16_UINT}){
    UINT flags=0;OK(dev->CheckFormatSupport(fmt,&flags));
    UINT req=D3D11_FORMAT_SUPPORT_TEXTURE2D;
    if(fmt==DXGI_FORMAT_R8_UINT||fmt==DXGI_FORMAT_R16_UINT)req|=D3D11_FORMAT_SUPPORT_TYPED_UNORDERED_ACCESS_VIEW;
    if(fmt==DXGI_FORMAT_R16G16B16A16_FLOAT||fmt==DXGI_FORMAT_R8G8B8A8_UNORM_SRGB)
      req|=D3D11_FORMAT_SUPPORT_RENDER_TARGET|D3D11_FORMAT_SUPPORT_SHADER_SAMPLE|D3D11_FORMAT_SUPPORT_MIP_AUTOGEN;
    if((flags&req)!=req){fprintf(stderr,"Required DXGI format %d unavailable\n",fmt);return 16;}
 }
 if(probe){printf("DXGI NVIDIA %04x D3D feature %x, FP16, R8/R16 UAV OK\n",info.DeviceId,dev->GetFeatureLevel());return 0;}
 cacheDir=argv[build?2:6];
 if(build){allowCompile=true;compile("vs","vs_5_0");compile("ps","ps_5_0");compile("cs","cs_5_0");compile("directed","ps_5_0");return 0;}
 UINT w=_wtoi(argv[1]),h=_wtoi(argv[2]);
 if(w<32||w>8192||h*16!=w*9||w%32||(_wtoi(argv[5])!=8&&_wtoi(argv[5])!=10))return 3;
 FILE *frames=_wfopen(argv[3],L"rb");
 if(!frames||fs::file_size(argv[3])%sizeof(Packet))return 3;
 _setmode(_fileno(stdout),_O_BINARY);
 Packet first{};
 if(fread(&first,sizeof(first),1,frames)!=1)return 3;
 rewind(frames);
 auto vs=compile("vs","vs_5_0"),ps=compile(first.scene[0][3]==2.f?"directed":"ps","ps_5_0");
 ID3D11VertexShader* v; ID3D11PixelShader* p;
 OK(dev->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),0,&v));
 OK(dev->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),0,&p));
 ctx->VSSetShader(v,0,0);ctx->PSSetShader(p,0,0);
 D3D11_TEXTURE2D_DESC desc={4096,2048,0,1,DXGI_FORMAT_R8G8B8A8_UNORM_SRGB,{1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET,0,D3D11_RESOURCE_MISC_GENERATE_MIPS};
 for(int j=0;j<2;j++){
   if(j)desc.Format=DXGI_FORMAT_R16G16B16A16_FLOAT;
   size_t stride=4096*(j?8:4);
   std::vector<unsigned char> buf(stride*2048);
   FILE* f=_wfopen((fs::path(argv[7])/(j?L"stars.bin":L"moon.bin")).c_str(),L"rb");
   if(!f||fread(buf.data(),1,buf.size(),f)!=buf.size())return 4;
   fclose(f);
   ID3D11Texture2D *tex; ID3D11ShaderResourceView* srv;
   OK(dev->CreateTexture2D(&desc,0,&tex));
   ctx->UpdateSubresource(tex,0,nullptr,buf.data(),(UINT)stride,0);
   OK(dev->CreateShaderResourceView(tex,0,&srv));ctx->GenerateMips(srv);ctx->PSSetShaderResources(j,1,&srv);
 }
 D3D11_SAMPLER_DESC sd={};sd.Filter=D3D11_FILTER_MIN_MAG_MIP_LINEAR;
 sd.AddressU=sd.AddressV=sd.AddressW=D3D11_TEXTURE_ADDRESS_WRAP;
 sd.ComparisonFunc=D3D11_COMPARISON_NEVER;sd.MaxLOD=12;
 ID3D11SamplerState* ss;OK(dev->CreateSamplerState(&sd,&ss));ctx->PSSetSamplers(0,1,&ss);ctx->PSSetSamplers(1,1,&ss);
#include "RendererTail.inc"
