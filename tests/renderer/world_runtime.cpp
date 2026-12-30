// SPDX-License-Identifier: LGPL-2.1-or-later
// Reuse the live driver stubs, GL setup and stock sentinel used for the flyables.
#include "hull_context.h"
namespace canopy { void leaveView() {} }
#include "driver_effects.cpp"

static void effects() {
    TVertexStruct v[]={{200,120,.2f,1,440,120,.2f,1,200,360,.2f,1},
                       {200,360,.2f,1,440,120,.2f,1,440,360,.2f,1}};
    TTextureStruct uv[]={{0,0,0,1,1,0,0,1,0,1,0,1},{0,1,0,1,1,0,0,1,1,1,0,1}};
    TColorStruct white{1,1,1,.75f,1,1,1,.75f,1,1,1,.75f}, c[]={white,white};
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    glDisable(GL_DEPTH_TEST);
    unsigned seen=0;
    for (const auto& s:driver_effects::signatures) {
        if (seen&(1u<<s.effect)) continue;
        materials::Key key{s.tag,123,s.width,s.height,5};
        glClear(GL_COLOR_BUFFER_BIT);
        assert(driver_effects::begin(key,v,c,uv,2));
        glBegin(GL_QUADS);
        const bool portal=s.effect==gate_effects::Vortex || s.effect==gate_effects::Flare;
        glColor4f(1,portal ? 0.f : 1.f,1,.75f);
        glTexCoord2f(0,0); glVertex2f(200,120);
        glTexCoord2f(1,0); glVertex2f(440,120);
        glTexCoord2f(1,1); glVertex2f(440,360);
        glTexCoord2f(0,1); glVertex2f(200,360);
        glEnd();
        driver_effects::end();
        unsigned char line[1080*4];
        glReadPixels(900,1080,1080,1,GL_RGBA,GL_UNSIGNED_BYTE,line);
        unsigned lit=0;
        for (int i=0;i<1080;++i) if (line[4*i] || line[4*i+1] || line[4*i+2]) ++lit;
        printf("VFX %u lit=%u\n",s.effect,lit);
        assert(lit && glGetError()==GL_NO_ERROR);
        if (portal) {
            // Force magenta gl_Color. Both gate layers must retain a blue
            // hue across the entire scanline, even in the small HUD pass.
            for (int pass=0;pass<2;++pass) {
                const int size=pass ? 216 : 1080;
                if (pass) {
                    glClear(GL_COLOR_BUFFER_BIT);
                    assert(driver_effects::begin(key,v,c,uv,2));
                    glBegin(GL_QUADS);
                    glTexCoord2f(0,0); glVertex2f(26,382);
                    glTexCoord2f(1,0); glVertex2f(74,382);
                    glTexCoord2f(1,1); glVertex2f(74,430);
                    glTexCoord2f(0,1); glVertex2f(26,430);
                    glEnd();
                    driver_effects::end();
                    glReadPixels(117,333,size,1,GL_RGBA,GL_UNSIGNED_BYTE,line);
                }
                unsigned cyan=0;
                for (int i=0;i<size;++i) {
                    auto p=line+4*i;
                    assert(p[2]>=p[1] && p[1]>=p[0]);
                    if (p[1]>p[0]+24 && p[2]>80) ++cyan;
                }
                assert(cyan>size/12 && line[2*size]>95 && line[2*size+1]>150);
            }
            v[0].ax=1;
            assert(driver_effects::begin(key,v,c,uv,1));
            driver_effects::end();
            v[0].ax=200;
            glColor4f(1,1,1,.75f);
        }
        seen|=1u<<s.effect;
        driver_effects::release();
        assert(SetEnvironmentVariableA("TACHYON_VFX","0"));
        assert(!driver_effects::begin(key,v,c,uv,2));
        assert(SetEnvironmentVariableA("TACHYON_VFX",nullptr));
        driver_effects::release();
    }
    assert(seen==31);
    seen=0;
    unsigned dispatched=0;
    for (const auto& s:combat_vfx::keys) {
        materials::Key key{s.tag,123,unsigned(s.width),unsigned(s.height),5};
        assert(driver_effects::begin(key,v,c,uv,2));
        ++dispatched;
        const bool beacon=s.effect==combat_vfx::Beacon;
        const bool mesh=beacon || s.effect==combat_vfx::Tractor || s.effect==combat_vfx::ShieldHit;
        if (!(seen&(1u<<s.effect)) && (beacon || (!s.layer && s.u>.2f && s.u<.8f))) {
            glClear(GL_COLOR_BUFFER_BIT);
            glBegin(GL_QUADS);
            glTexCoord2f(0,0); glVertex2f(200,120);
            glTexCoord2f(1,0); glVertex2f(440,120);
            glTexCoord2f(1,1); glVertex2f(440,360);
            glTexCoord2f(0,1); glVertex2f(200,360);
            glEnd();
            std::vector<unsigned char> rgb(1080*1080*3);
            glReadPixels(900,540,1080,1080,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
            unsigned lit=0;
            for (auto value:rgb) if (value) ++lit;
            printf("Combat %d lit channels=%u\n",s.effect,lit);
            assert(lit);
            seen|=1u<<s.effect;
        }
        driver_effects::end();
        assert(glGetError()==GL_NO_ERROR);
        if (mesh) {
            // A clipped shell or light can arrive as one triangle.
            assert(driver_effects::begin(key,v,c,uv,1));
            driver_effects::end();
            assert(!driver_effects::begin(key,v,c,uv,0));
        } else {
            v[0].ax=1;
            assert(!driver_effects::begin(key,v,c,uv,2));
            v[0].ax=200;
            assert(!driver_effects::begin(key,v,c,uv,1));
        }
    }
    assert(seen==1023 && dispatched==sizeof(combat_vfx::keys)/sizeof(combat_vfx::Key));
    driver_effects::release();
    assert(SetEnvironmentVariableA("TACHYON_VFX","0"));
    const auto& s=combat_vfx::keys[0];
    assert(!driver_effects::begin({s.tag,123,unsigned(s.width),unsigned(s.height),5},v,c,uv,2));
    assert(SetEnvironmentVariableA("TACHYON_VFX",nullptr));
    driver_effects::release();
    glDisable(GL_BLEND);
    glEnable(GL_DEPTH_TEST);
}

static void world(unsigned index,unsigned n,bool fallback) {
    const auto& profile=world_hulls::profiles[index];
    const bool claw=profile.source<0;
    if (profile.source!=int(index)) assert(SetEnvironmentVariableA("TACHYON_WORLD_VARIANT",profile.label));
    std::vector<Batch> batches(n);
    for (auto& b:batches) {
        unsigned size;
        assert(fread(&b.key.tag,8,1,stdin)==1 && fread(&b.key.width,4,1,stdin)==1 &&
               fread(&b.key.height,4,1,stdin)==1 && fread(&size,4,1,stdin)==1 && size<=4096);
        b.key.palette=claw ? 0x4d118319 : 123;
        b.key.format=5;
        b.triangles.resize(size);
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),size,stdin)==size);
    }
    const bool passthrough=!strcmp(profile.label,"asteroid_mover");
    if (passthrough) {
        assert(batches.size()==1 && !world_hulls::identify(batches.front().key));
        return;
    }
    // Texture alone cannot select a shard or the mover. Reject incomplete
    // pairs and unrelated triangles with a valid upload key.
    if (!claw && world_hulls::geometry[profile.source].faces<=2 &&
        world_hulls::geometry[profile.source].count) {
        assert(batches.size()==1);
        const auto& b=batches.front();
        const auto* surface=world_hulls::identify(b.key);
        assert(surface && b.triangles.size()==world_hulls::geometry[profile.source].faces);
        Frame pose{};
        world_hulls::Group wrong{};
        auto altered=b.triangles;
        altered.front().ax+=10;
        assert(wrong.add(*surface,altered.data(),long(altered.size())) && !wrong.fit(pose));
        if (b.triangles.size()==2) {
            world_hulls::Group partial{};
            assert(partial.add(*surface,b.triangles.data(),1) && !partial.fit(pose));
        }
    }
    auto run=[&](bool expected) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::replaced;
        for (const auto& b:batches) {
            placement::batch(b.key,b.triangles.data(),long(b.triangles.size()),true);
            glColor3ub(255,0,0);
            glRecti(0,0,640,480);
            placement::end();
        }
        auto& group=placement::scenery;
        Frame pose{};
        printf("%s batches=%u faces=%u marks=%u selected=%d\n",profile.label,n,group.triangles,
               group.matched,group.resolve());
        fflush(stdout);
        if (claw) assert(placement::exterior.fit(pose) && pose.hull==Hull::Poseidon);
        else assert(group.fit(pose) && pose.worldIndex==index && pose.scale==profile.unit);
        placement::flush();
        assert(placement::replaced==before+expected);
        unsigned char pixel[4];
        glReadPixels(30,30,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        assert(pixel[0]==(expected ? 0 : 255));
        if (expected) {
            assert(worldStudies[index].ready && worldRecent[0]==&worldStudies[index] && worldResidents<=worldCapacity);
            std::vector<float> z(1024*1024);
            glReadPixels(928,568,1024,1024,GL_DEPTH_COMPONENT,GL_FLOAT,z.data());
            unsigned pixels=0;
            for (float d:z) if (d<1) ++pixels;
            assert(pixels>20);
        }
        assert(glGetError()==GL_NO_ERROR);
        placement::present();
    };
    if (fallback) {
        assert(!rename(profile.path,"saved.pack"));
        run(false);
        airframe::release();
        FILE* file=fopen(profile.path,"wb");
        assert(file && fwrite("SHP1\004\0\0\0\0\0\0\0oops",16,1,file)==1 && !fclose(file));
        run(false);
        airframe::release();
        assert(!remove(profile.path) && !rename("saved.pack",profile.path));
    }
    run(true);
    if (profile.source!=int(index)) assert(SetEnvironmentVariableA("TACHYON_WORLD_VARIANT",nullptr));
}

static void sector() {
    struct Object { unsigned index; std::vector<Batch> batches; };
    Object objects[12];
    for (auto& obj:objects) {
        unsigned n;
        assert(fread(&obj.index,4,1,stdin)==1 && fread(&n,4,1,stdin)==1 && n && n<1000);
        obj.batches.resize(n);
        for (auto& b:obj.batches) {
            unsigned size;
            assert(fread(&b.key.tag,8,1,stdin)==1 && fread(&b.key.width,4,1,stdin)==1 &&
                   fread(&b.key.height,4,1,stdin)==1 && fread(&size,4,1,stdin)==1 && size<=4096);
            b.key.palette=0x4d118319;
            b.key.format=5;
            b.triangles.resize(size);
            assert(fread(b.triangles.data(),sizeof(TVertexStruct),size,stdin)==size);
        }
    }
    airframe::release();
    const unsigned before=placement::replaced, original=placement::restored;
    for (unsigned frame=0;frame<6;++frame) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        for (auto& obj:objects) {
            const bool fighter=obj.index>=world_hulls::count;
            for (auto& b:obj.batches) {
                placement::batch(b.key,b.triangles.data(),long(b.triangles.size()),true);
                assert(placement::staged);
                glColor3ub(255,0,0);
                glRecti(0,0,640,480);
                placement::end();
                // Interleave a live, depth-tested detail every other frame.
                if (!fighter && frame%2 && &b==&obj.batches.front()) {
                    TVertexStruct detail{20,20,.01f,1,30,20,.01f,1,20,30,.01f,1};
                    OpenGL.Texture=false;
                    placement::batch({},&detail,1,false);
                    placement::end();
                    OpenGL.Texture=true;
                    assert(placement::scenery.triangles==b.triangles.size());
                }
            }
        }
        placement::present();
        assert(placement::replaced==before+12*(frame+1) && placement::restored==original);
        assert(worldResidents==10 && residents==2);
        for (const auto& obj:objects) {
            const auto& study=obj.index<world_hulls::count ? worldStudies[obj.index] :
                              airframe::fleet[obj.index-world_hulls::count];
            // Retiring a model resets its samples, even if the same GL name is reused.
            assert(study.ready && study.samples[0]+study.samples[1]==frame+1);
        }
        unsigned char pixel[4];
        glReadPixels(30,30,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        assert(!pixel[0] && glGetError()==GL_NO_ERROR);
    }
    printf("Sector: 72 replacements, zero restores or reloads\n");
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    _setmode(_fileno(stdin),_O_BINARY);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,2880,2160,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA;
    fmt.cColorBits=32;
    fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context);
    assert(wglMakeCurrent(dc,context));
    assert(scene::api.load());
    printf("x86 WGL %s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    Glide.WindowWidth=640;
    Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    OpenGL.WindowWidth=2880;
    OpenGL.WindowHeight=2160;
    glViewport(0,0,2880,2160);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    effects();
    unsigned sockets=0;
    for (unsigned i=0;i<unsigned(Hull::World);++i) {
        Frame pose{{0,0,-44},{1,0,0},{0,1,0},{0,0,-1},1,0,0};
        pose.hull=Hull(i);
        const auto engines=drive::cluster(pose);
        assert(engines.count==drive::enginesFor(pose.hull)->count);
        sockets+=engines.count;
        for (auto pass:{drive::Halo,drive::Jet}) {
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            assert(drive::draw(pose,pass,.55));
            for (unsigned j=0;j<engines.count;++j) {
                const auto p=engines.nozzles[j].mouth;
                unsigned char rgb[4];
                glReadPixels(int(4.5*(centerX-focal*p.x/p.z)),int(4.5*(centerY-focal*p.y/p.z)),
                             1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
                assert((rgb[0] || rgb[1] || rgb[2]) && glGetError()==GL_NO_ERROR);
            }
        }
        printf("Drive %s sockets=%u\n",drive::enginesFor(pose.hull)->name,engines.count);
    }
    assert(sockets==39);
    unsigned index,n,total=0,first=0;
    while (total<=world_hulls::count && fread(&index,4,1,stdin)==1) {
        assert(fread(&n,4,1,stdin)==1 && n && index<world_hulls::count);
        if (!total) first=index;
        if (total==worldCapacity+1) assert(!worldStudies[first].ready && worldResidents==worldCapacity);
        world(index,n,!total++);
    }
    assert(total==world_hulls::count+1 && index==first && worldStudies[first].ready);
    sector();
    placement::release();
    assert(!worldResidents && glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
