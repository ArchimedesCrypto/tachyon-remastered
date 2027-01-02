"""Build-time integration for the pinned, LGPL-licensed OpenGLide source only."""

from hashlib import sha256
from pathlib import Path
import shutil
from textwrap import indent

HERE = Path(__file__).resolve().parent
SOURCES = (
    "layout.h",
    "sampling.h",
    "materials.h",
    "materials.cpp",
    "streamed_plates.h",
    "combat_vfx.h",
    "combat_vfx_keys.h",
    "fleet_drives.h",
    "shipyard_views_keys.h",
    "ui_widgets_keys.h",
    "icon_keys.h",
    "wire_keys.h",
    "wingmen_keys.h",
    "cargo_keys.h",
    "equip_extra_keys.h",
    "misc_2d_keys.h",
    "ui_icons.h",
    "ui_icons.cpp",
    "encyclopedia_keys.h",
    "encyclopedia_plates.h",
    "encyclopedia_plates.cpp",
    "briefing_story_keys.h",
    "briefing_bora_keys.h",
    "briefing_galspan_keys.h",
    "tns_news_keys.h",
    "briefing_arena_keys.h",
    "briefing_large_keys.h",
    "briefing_small_a_keys.h",
    "briefing_small_b_keys.h",
    "briefing_large_a_keys.h",
    "briefing_large_b_keys.h",
    "briefing_large_c_keys.h",
    "tns_news_charts_keys.h",
    "tns_news_fleet_keys.h",
    "tns_news_extra_a_keys.h",
    "tns_news_extra_b_keys.h",
    "tns_news_bulletins_keys.h",
    "tns_news_story_keys.h",
    "jake_strip_keys.h",
    "media_plates.h",
    "media_plates.cpp",
    "portrait_keys.h",
    "comm_portraits.h",
    "comm_portraits.cpp",
    "cadence.h",
    "cadence.cpp",
    "instruments.h",
    "keychart.h",
    "courier_dials.h",
    "bora_dials.h",
    "pillars.h",
    "dials.h",
    "dials.cpp",
    "glyphs.h",
    "lettering.h",
    "lettering.cpp",
    "canopy.h",
    "courier.h",
    "canopy.cpp",
    "orbit.h",
    "atmosphere.h",
    "worlds.h",
    "worlds.cpp",
    "rgb.h",
    "rgb_packet.h",
    "rooms.h",
    "deck.h",
    "display.h",
    "station.h",
    "map_keys.h",
    "map_ui.h",
    "map_ui.cpp",
    "terminal.h",
    "terminal_keys.h",
    "terminal_screens.h",
    "terminal_screens.cpp",
    "frontend_keys.h",
    "frontend_screens.h",
    "frontend_screens.cpp",
    "sky_keys.h",
    "sky_shader.h",
    "gate_effects.h",
    "driver_effects.h",
    "driver_effects.cpp",
    "job_board.h",
    "job_board.cpp",
    "rooms.cpp",
    "plates.h",
    "plates.cpp",
    "registration.h",
    "chaseview.h",
    "orion.h",
    "launchmask.h",
    "tunnelview.h",
    "formation.h",
    "sable.h",
    "sable_zoom.h",
    "sable_pass.h",
    "sable_trace.h",
    "glazing.h",
    "depth_grid.h",
    "drive.h",
    "drive.cpp",
    "light.h",
    "bolts.h",
    "bolts.cpp",
    "aperture.h",
    "aperture.cpp",
    "architecture.h",
    "architecture.cpp",
    "foundry.h",
    "yard.h",
    "yard_shader.h",
    "course.h",
    "course_shader.h",
    "aurora.h",
    "plasma.h",
    "engine_bridge.h",
    "target_mfd_bridge.h",
    "gate_rig.h",
    "npc_drives.h",
    "engine_bridge.cpp",
    "engine_render.h",
    "engine_catalog.h",
    "placement.h",
    "placement.cpp",
    "scene.h",
    "scene.cpp",
    "checksum.h",
    "shape.h",
    "contact.h",
    "airframe.cpp",
    "airframe.h",
    "fleet_hulls.h",
    "world_hulls.h",
    "station_trace.h",
    "world_keys.h",
    "effect_keys.h",
    "shading.h",
)
INPUTS = ("presentation.h", "extension.py", "typeface.py", *SOURCES)


def revision():
    return {name: sha256((HERE / name).read_bytes()).hexdigest() for name in INPUTS}


def substitute(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected OpenGLide source near {anchor[:45]}")
    return source.replace(anchor, replacement)


def verify_triangle_order(source):
    """Check the active driver's state update precedes every placement decision."""
    _, found, triangles = source.partition("void RenderDrawTriangles( void )")
    order = [
        "if ( OpenGL.Blend )",
        "glEnable( GL_BLEND );",
        "glDisable( GL_BLEND );",
        "placement::collectLight(",
        "placement::batch(",
        "// Alpha Fix",
    ]
    if not found:
        raise ValueError("Missing OpenGLide triangle renderer")
    if any(triangles.count(call) != 1 for call in ("placement::collectLight(", "placement::batch(")):
        raise ValueError("Unexpected OpenGLide blend order or duplicate submission")
    for stage in order:
        _, seen, triangles = triangles.partition(stage)
        if not seen:
            raise ValueError("Unexpected OpenGLide blend order before " + stage)


def cache_sampling(directory):
    """Keep sampler state with the texture pair. Find has one caller in this revision."""
    path = directory / "TexDB.h"
    source = '#include "sampling.h"\n' + path.read_text("latin1")
    source = substitute(source, "Record *next;", "Record *next;\n        TextureSampling sampling;")
    source = substitute(source, "GrTexInfo * Find(", "Record * Find(")
    path.write_text(source, encoding="latin1", newline="\n")

    path = directory / "TexDB.cpp"
    source = substitute(path.read_text("latin1"), "GrTexInfo * TexDB::Find(", "TexDB::Record * TexDB::Find(")
    source = substitute(source, "return &r->info;", "return r;")
    anchor = "glDeleteTextures( 1, &texNum );"
    source = '#include "materials.h"\n' + substitute(source, anchor, "materials::forget(texNum);\n   " + anchor)
    path.write_text(source, encoding="latin1", newline="\n")


def sampler_updates(body):
    # Misses already set both samplers before uploading. On a hit retain
    # binding and palette work even when no texture parameters changed.
    body = substitute(body, "if ( m_db->Find(", "TexDB::Record* record = m_db->Find(")
    body = substitute(body, "pal_change_ptr ) )", "pal_change_ptr );\n    if (record)")
    start = "\n    glTexParameteri( GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, OpenGL.SClampMode );"
    end = "    return use_two_textures;"
    if body.count(start) != 1 or body.count(end) != 1:
        raise ValueError("Unexpected OpenGLide sampler updates")
    first = body.index(start) + 1
    last = body.index(end)
    return (
        body[:first]
        + """    if (record && (!texNum || (use_two_textures && !tex2Num) ||
        record->sampling.update(OpenGL.SClampMode, OpenGL.TClampMode,
                                OpenGL.MinFilterMode, OpenGL.MagFilterMode)))
    {
"""
        + indent(body[first:last], "    ")
        + "    }\n"
        + body[last:]
    )


def integrate(directory):
    shutil.copyfile(HERE / "presentation.h", directory / "platform/windows/presentation.h")
    path = directory / "platform/windows/window.cpp"
    source = path.read_text("latin1")
    anchor = "static HDC   hDC;"
    source = substitute(source, anchor, '#include "presentation.h"\n' + anchor)
    source = substitute(
        source,
        "if ( UserConfig.InitFullScreen )",
        """if (UserConfig.InitFullScreen && width == presentation::Layout{}.safeWidth() && height == presentation::Layout{}.height)
    {
        SetWindowLong(hwnd, GWL_STYLE, WS_POPUP | WS_VISIBLE | WS_CLIPCHILDREN | WS_CLIPSIBLINGS);
        MoveWindow(hwnd, 0, 0, 640, 480, false);
        if (presentation::tryWide(hwnd,hWND,hDC,hRC)) goto contextReady;
        if (!presentation::tryContext(hwnd,width,hWND,hDC,hRC)) return false;
        goto contextReady;
    }
    else if ( UserConfig.InitFullScreen )""",
    )
    anchor = "    wglMakeCurrent( hDC, hRC );"
    source = substitute(
        source,
        "    hRC = wglCreateContext( hDC );",
        "    presentation::guardDriverStack();\n    hRC = wglCreateContext( hDC );\n    presentation::guardDriverStack();",
    )
    source = substitute(source, anchor, anchor + "\ncontextReady:")
    source = substitute(source, "    SwapBuffers(hDC);", "    presentation::swap(hDC);")
    anchor = "    wglMakeCurrent( NULL, NULL );"
    source = substitute(source, anchor, "    presentation::releaseTargets();\n" + anchor)
    anchor = "ReleaseDC( hWND, hDC );"
    source = substitute(source, anchor, anchor + "\n    presentation::close();")
    path.write_text(source, encoding="latin1", newline="\n")

    for name in SOURCES:
        shutil.copyfile(HERE / name, directory / name)
    cache_sampling(directory)
    for name in (
        "Glide.cpp",
        "PGTexture.cpp",
        "GLRender.cpp",
        "grguBuffer.cpp",
        "grguSstGlide.cpp",
        "grguLfb.cpp",
        "grguMisc.cpp",
        "grguDepth.cpp",
    ):
        path = directory / name
        source = '#include "engine_bridge.h"\n#include "materials.h"\n#include "placement.h"\n' + path.read_text("latin1")
        # Offset raster operations only. Clip extents, projection and LFB stride stay safe.
        source = '#include "layout.h"\n' + source
        for call in ("glViewport", "glScissor", "glReadPixels"):
            source = source.replace(f"{call}( ", f"{call}( presentation::offset() + ")
        if name in ("grguBuffer.cpp", "grguLfb.cpp"):
            # FRONT/BACK are invalid selectors on an FBO. Keep the original
            # Glide state and redirect only the GL read/draw operations.
            source = '#include "scene.h"\n' + source
            source = substitute(
                source, "glDrawBuffer( OpenGL.RenderBuffer );",
                "glDrawBuffer( presentation::defaultFbo() ? GL_COLOR_ATTACHMENT0 : OpenGL.RenderBuffer );",
            )
            if name == "grguLfb.cpp":
                for call, arg in (("glReadBuffer", "dwBuffer"), ("glDrawBuffer", "Glide.DstBuffer.Buffer")):
                    anchor = f"{call}( {arg} == GR_BUFFER_BACKBUFFER"
                    source = substitute(source, anchor,
                        f"{call}( presentation::defaultFbo() ? GL_COLOR_ATTACHMENT0 : {arg} == GR_BUFFER_BACKBUFFER")
        if name == "PGTexture.cpp":
            anchor = "glBindTexture( GL_TEXTURE_2D, texNum );\n        glTexParameteri( GL_TEXTURE_2D, GL_TEXTURE_WRAP_S,"
            head, sep, body = source.partition("bool PGTexture::MakeReady( void )")
            if not sep:
                raise ValueError("Missing OpenGLide texture cache")
            source = (
                head
                + sep
                + substitute(
                    sampler_updates(body),
                    anchor,
                    """if (m_startAddress < m_tex_memory_size)
            materials::upload(texNum, texVals.width, texVals.height, m_info.format,
                test_hash, data, m_tex_memory_size - m_startAddress);
        """
                    + anchor,
                )
            )
            source = substitute(
                source,
                "return use_two_textures;",
                "materials::select(texNum);\n    return use_two_textures;",
            )
        elif name == "GLRender.cpp":
            source = (
                '#include "orbit.h"\n#include "atmosphere.h"\n#include "sky_keys.h"\nnamespace terminal_screens { bool textScreen(); bool debriefReject(const materials::Key&,const char*); }\n'
                'struct TColorStruct; namespace presentation { bool worldBatch(const materials::Key&, const TVertexStruct*, long, '
                'bool, bool, bool&, const TColorStruct*, unsigned, bool*); }\n'
                '#include "rooms.h"\n#include "map_ui.h"\n#include "job_board.h"\n'
                '#include "terminal_screens.h"\n#include "driver_effects.h"\n'
                'namespace comm_portraits { bool draw(const materials::Key&,const TVertexStruct*,long,'
                'const TColorStruct*,const TTextureStruct*,bool); }\n'
                '#include "comm_portraits.h"\n#include "ui_icons.h"\n'
                '#include "encyclopedia_plates.h"\n#include "media_plates.h"\n'
                '#include "plates.h"\n#include "dials.h"\n#include "canopy.h"\n#include "worlds.h"\n'
                'namespace worlds { bool draw(const materials::Key&,const TVertexStruct*,'
                'const TTextureStruct*,long,const TColorStruct*); }\n'
                '#include "bolts.h"\n#include "aperture.h"\n#include "architecture.h"\n'
                'static unsigned batchSprite = 0;\n' + source
            )
            # A depth decision must see the new draw's blend state. In a
            # formation, a plume can immediately precede an opaque surface.
            # Retain the driver's update for every path including early exits.
            anchor = "// Alpha Fix\n    if ( Glide.State.AlphaOther != GR_COMBINE_OTHER_TEXTURE )"
            # Instrument triangle batches separately from map lines and individual points.
            head, sep, tail = source.partition("void RenderAddTriangle(")
            if not sep:
                raise ValueError("Missing OpenGLide triangle boundary")
            # The next sprite can be selected before Glide flushes this pair.
            # Snapshot the descriptor at submission only on a verified host.
            first = "    pC = &OGLRender.TColor[ OGLRender.NumberOfTriangles ];"
            tail = substitute(tail, first, """    if (!OGLRender.NumberOfTriangles)
        batchSprite = OpenGL.Texture && OpenGL.Blend && presentation::wideView() && engine_bridge::active()
            ? *reinterpret_cast<const unsigned*>(0x5a64c8) : 0;
""" + first)
            source = (
                substitute(
                    head,
                    anchor,
                    """materials::batch(OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture, OGLRender.NumberOfTriangles,
        OpenGL.Texture, Glide.State.DepthBufferMode, Glide.State.DepthBufferWritting, OpenGL.Blend);
    const auto& material = materials::selected();
    const bool remaster = presentation::remastered();
    const bool art = remaster && plates::enabled();
    const bool roomArt = art || (presentation::wideView() && !plates::requested());
    const auto overlay = !remaster ? frontend::Screen::Count : frontend_screens::submit(material, OGLRender.TVertex, OGLRender.TColor,
        OGLRender.NumberOfTriangles, art && OpenGL.Texture && !use_two_tex && OpenGL.Blend &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER && Glide.State.DepthBufferWritting &&
        OpenGL.SrcBlend == GL_SRC_ALPHA && OpenGL.DstBlend == GL_ONE_MINUS_SRC_ALPHA);
    if (engine_bridge::active()) {
        if (const char* hull = engine_bridge::playerShipPak()) canopy::hintPlayerShip(hull);
        else canopy::clearPlayerHint();
    }
    if (overlay != frontend::Screen::Count) canopy::leaveView();
    const canopy::Result cabin = engine_bridge::ownsMfd() || overlay != frontend::Screen::Count
        ? canopy::Original : canopy::submit(material, OGLRender.TVertex,
        OGLRender.NumberOfTriangles, OpenGL.Texture && !use_two_tex,
        !OpenGL.Texture && !use_two_tex && presentation::fullFlight() && placement::sableExterior());
    if (cabin == canopy::Displayed)
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (overlay != frontend::Screen::Count || cabin == canopy::Staging)
        presentation::camera()={};
    // GNAV backgrounds use additive blending and may disable depth writes.
    if (roomArt && presentation::camera().hangar && cabin == canopy::Original &&
        OpenGL.Texture && !use_two_tex && OpenGL.Blend && OpenGL.SrcBlend == GL_SRC_ALPHA &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        rooms::draw(material, OGLRender.TVertex, OGLRender.TColor,
                    OGLRender.TTexture, OGLRender.NumberOfTriangles))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    bool backdrop = false, sheet = false;
    // Classify the original W-buffer vertices before placement can defer
    // a hull. The camera projection also applies to the eventual flush.
    const bool spatial = cabin == canopy::Original &&
        presentation::worldBatch(material, OGLRender.TVertex, OGLRender.NumberOfTriangles,
                                 use_two_tex, canopy::wideCockpit(), backdrop, OGLRender.TColor, batchSprite, &sheet);
    presentation::WorldView world(backdrop, spatial, true);
    // Scope depth outside any nested plate/effect state saves.
    engine_bridge::CloudDepth clouds(sheet);
    // A benign intervening batch draws normally, but placement can flush
    // the shared scene target. Explicit state and swap boundaries still flush.
    const bool place = remaster && cabin == canopy::Original && !canopy::stagingActive();
    if (place && OpenGL.Texture && !use_two_tex && OpenGL.Blend &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        placement::collectLight(material, OGLRender.TVertex, OGLRender.TColor,
                       OGLRender.TTexture, OGLRender.NumberOfTriangles))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    const bool opaqueWorld = cabin == canopy::Original && OpenGL.Texture && !use_two_tex &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER && Glide.State.DepthBufferWritting && !OpenGL.Blend;
    const auto launch = art && opaqueWorld &&
        placement::allowPlate(OGLRender.TVertex, OGLRender.NumberOfTriangles)
        ? architecture::launchBay(material, OGLRender.TVertex, OGLRender.NumberOfTriangles) : yard::None;
    if (place)
        placement::batch(material, OGLRender.TVertex, OGLRender.NumberOfTriangles, opaqueWorld && !launch);
    // Preserve placement observations and survey diagnostics while art is off.
    if (remaster && cabin == canopy::Original && OpenGL.Texture && !use_two_tex &&
        (comm_portraits::draw(material, OGLRender.TVertex, OGLRender.NumberOfTriangles,
                              OGLRender.TColor, OGLRender.TTexture,
                              OpenGL.Blend && OpenGL.SrcBlend==GL_SRC_ALPHA && OpenGL.DstBlend==GL_ONE) ||
         ui_icons::draw(material, OGLRender.TVertex, OGLRender.NumberOfTriangles, OGLRender.TTexture) ||
         encyclopedia_plates::draw(material, OGLRender.TVertex, OGLRender.NumberOfTriangles) ||
         media_plates::draw(material, OGLRender.TVertex, OGLRender.NumberOfTriangles)))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (art && opaqueWorld &&
        architecture::draw(material, OGLRender.TVertex, OGLRender.TColor,
                           OGLRender.TTexture, OGLRender.NumberOfTriangles, launch))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (art && cabin == canopy::Original && OpenGL.Texture && !use_two_tex &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        ((!Glide.State.DepthBufferWritting && OpenGL.Blend &&
          architecture::shadow(material, OGLRender.TVertex,
                      OGLRender.TColor, OGLRender.TTexture, OGLRender.NumberOfTriangles)) ||
         aperture::draw(material, OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture,
                        OGLRender.NumberOfTriangles)))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (art && cabin == canopy::Original && OpenGL.Texture && !use_two_tex && !OpenGL.Blend &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        worlds::draw(material, OGLRender.TVertex, OGLRender.TTexture,
            OGLRender.NumberOfTriangles, OGLRender.TColor))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    // A split sphere can fall back to stock. Its blended limb is a separate
    // draw even when the sphere fit succeeded. Keep both behind hulls.
    const bool planetPass=remaster && cabin==canopy::Original && OpenGL.Texture && !use_two_tex &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER && !sheet && !engine_bridge::mfdScope() &&
        !presentation::camera().hangar && Glide.WindowWidth==640 && Glide.WindowHeight==480;
    const bool limb=planetPass && orbit::limb(material);
    const auto body=planetPass && opaqueWorld ? orbit::identify(material) : orbit::Other;
    const auto farSamples = [&]() {
        for (long j=0;j<OGLRender.NumberOfTriangles;++j) {
            const auto& v=OGLRender.TVertex[j];
            if (!(v.az>0 && v.az<=.0005 && v.bz>0 && v.bz<=.0005 && v.cz>0 && v.cz<=.0005))
                return false;
        }
        return true;
    };
    // Constant-W sprites outside the verified q interval belong at infinity.
    const bool finite=(limb || (body!=orbit::Other && !atmosphere::vault(body))) && farSamples();
    engine_bridge::CloudDepth planetDepth(limb || finite,finite,limb);
    if (art && cabin == canopy::Original && OpenGL.Texture && !use_two_tex && OpenGL.Blend &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER && !Glide.State.DepthBufferWritting &&
        bolts::draw(material, OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture,
                    OGLRender.NumberOfTriangles))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    const bool terminalBatch = art && OpenGL.Texture && !use_two_tex && cabin == canopy::Original &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        ((!OpenGL.Blend && material.format == 11 && material.height == 256) ||
         (OpenGL.Blend && OpenGL.SrcBlend == GL_SRC_ALPHA &&
          (OpenGL.DstBlend == GL_ONE_MINUS_SRC_ALPHA || OpenGL.DstBlend == GL_ONE)));
    if (!terminalBatch && remaster && OpenGL.Texture && material.format==11 && material.height==256)
        terminal_screens::debriefReject(material,"driver state");
    if (terminalBatch && terminal_screens::draw(material, OGLRender.TVertex, OGLRender.TColor,
                               OGLRender.TTexture, OGLRender.NumberOfTriangles))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    // Only keyed station walls can bypass the normal alpha/depth-write gates.
    const bool wall = material.format == 11 && material.height == 256 &&
                      (material.width == 128 || material.width == 256);
    const bool alphaPanel = OpenGL.Blend && OpenGL.SrcBlend == GL_SRC_ALPHA &&
        (OpenGL.DstBlend == GL_ONE_MINUS_SRC_ALPHA || OpenGL.DstBlend == GL_ONE);
    if (roomArt && cabin == canopy::Original && OpenGL.Texture && !use_two_tex &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        (alphaPanel || (wall && !OpenGL.Blend)) &&
        (rooms::chart(material, OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture,
                      OGLRender.NumberOfTriangles, Glide.State.DepthBufferWritting) ||
         (art && alphaPanel && Glide.State.DepthBufferWritting &&
          (contracts::draw(material, OGLRender.TVertex, OGLRender.TColor,
                           OGLRender.TTexture, OGLRender.NumberOfTriangles) ||
           (OpenGL.DstBlend == GL_ONE_MINUS_SRC_ALPHA &&
            dials::draw(material, OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture,
                        OGLRender.NumberOfTriangles)))) ||
         ((wall || Glide.State.DepthBufferWritting) &&
          rooms::draw(material, OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture,
                      OGLRender.NumberOfTriangles))))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (place && OpenGL.Texture && !use_two_tex && OpenGL.Blend &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER && !Glide.State.DepthBufferWritting &&
        placement::effect(material, OGLRender.TVertex,
            OGLRender.TColor, OGLRender.NumberOfTriangles))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (remaster && cabin == canopy::Original && !OpenGL.Texture && OpenGL.Blend &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER && !Glide.State.DepthBufferWritting &&
        placement::glazingPass(OGLRender.TVertex, OGLRender.TColor, OGLRender.NumberOfTriangles))
    {
        OGLRender.NumberOfTriangles = 0;
        return;
    }
    if (art && cabin == canopy::Original && OpenGL.Texture && !use_two_tex &&
        (OpenGL.Blend || placement::allowPlate(OGLRender.TVertex, OGLRender.NumberOfTriangles)))
        plates::begin(material, OGLRender.TVertex, OGLRender.TTexture,
            OGLRender.NumberOfTriangles, Glide.State.DepthBufferMode,
            Glide.State.DepthBufferWritting, OpenGL.Blend);

    const bool shaded = art && cabin == canopy::Original && OpenGL.Texture && !use_two_tex &&
        OpenGL.Blend && OpenGL.SrcBlend == GL_SRC_ALPHA && OpenGL.DstBlend == GL_ONE &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER && !Glide.State.DepthBufferWritting &&
        driver_effects::begin(material, OGLRender.TVertex, OGLRender.TColor, OGLRender.TTexture,
                              OGLRender.NumberOfTriangles);

    """
                    + anchor,
                )
                + sep
                + tail
            )
            verify_triangle_order(source.partition(sep)[0])
            # Unsupported font columns retain their original ink. Isolate the
            # filter changes from the driver's cached sampler and alpha test.
            anchor = "    if( !OpenGL.Blend && Glide.State.ChromaKeyMode )"
            source = substitute(source, anchor, """    const bool bitmapText = art && OpenGL.Texture &&
        !use_two_tex && OpenGL.Blend && material.format == 2 && !material.palette &&
        (material.width == 64 || material.width == 128) &&
        (material.height == 16 || material.height == 32) && terminal_screens::textScreen();
    if (bitmapText) {
        glPushAttrib(GL_TEXTURE_BIT | GL_COLOR_BUFFER_BIT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
        glEnable(GL_ALPHA_TEST);
        glAlphaFunc(GL_GREATER, 1.f/255);
    }
""" + anchor)
            anchor = "    if ( ! InternalConfig.EXT_secondary_color )"
            source = substitute(
                source, anchor, "    if (bitmapText) glPopAttrib();\n    if (shaded) driver_effects::end();\n" + anchor
            )
            anchor = "    OGLRender.NumberOfTriangles = 0;\n}"
            source = substitute(
                source,
                anchor,
                "    plates::end();\n    placement::end();\n    canopy::end();\n"
                "    if (overlay != frontend::Screen::Count) frontend::render(overlay);\n" + anchor,
            )
            for primitive in ("GL_LINES", "GL_POINTS"):
                anchor = f"    glBegin( {primitive} );"
                before = "    placement::flush();\n    presentation::WorldView world;\n"
                if primitive == "GL_LINES":
                    before += (
                        "    if (presentation::remastered() && !OpenGL.Texture && (world.frameLine(*pV,*pC,*pC2) ||\n"
                        "        navigation::connection(*pV,*pC) || "
                        "contracts::indicator(*pV,*pC))) return;\n"
                    )
                source = substitute(source, anchor, before + anchor)
        elif name == "grguSstGlide.cpp":
            source = '#include "plates.h"\nnamespace ui_icons { void warm(); }\n' + source
            anchor = "        InternalConfig.NoSplash = true;\n    }"
            source = substitute(source, anchor, anchor + "\n    plates::present();\n    ui_icons::warm();\n    engine_bridge::init([] { return Glide.WindowWidth==640 && Glide.WindowHeight==480 && Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT; }, "
                "[](const engine_bridge::FogState& f) {\n"
                "        if (!InternalConfig.FogEnable || !OpenGL.Fog || !Glide.State.FogMode) return false;\n"
                "        for (int j=0;j<3;++j) {\n"
                "            const float delta=OpenGL.FogColor[j]-f.rgb[j];\n"
                "            if (delta<-.005f || delta>.005f) return false;\n"
                "        }\n"
                "        return true;\n"
                "    });")
            anchor = "    Glide.State.OriginInformation = origin;"
            source = substitute(source, anchor, "    placement::flush();\n" + anchor)
            anchor = "    FinaliseOpenGLWindow( );"
            source = substitute(
                source, anchor, "    engine_bridge::shutdown();\n    placement::release();\n    materials::release();\n" + anchor
            )
        elif name == "grguBuffer.cpp":
            source = '#include "cadence.h"\n#include "comm_portraits.h"\n' + source
            if source.count("    RenderDrawTriangles( );") != 3:
                raise ValueError("Unexpected OpenGLide buffer boundaries")
            source = source.replace(
                "    RenderDrawTriangles( );", "    RenderDrawTriangles( );\n    placement::flush();"
            )
            source = substitute(
                source,
                "    SwapBuffers( );",
                "    engine_bridge::onFlush();\n    placement::present();\n    engine_bridge::onSwap();\n    materials::present();\n    comm_portraits::present();\n    cadence::beforeSwap();\n"
                "    const bool wasRemastered=presentation::remastered();\n    SwapBuffers( );\n"
                "    if (wasRemastered && !presentation::remastered()) placement::resetContinuity();\n    cadence::afterSwap();",
            )
        elif name == "grguLfb.cpp":
            anchor = "    RenderDrawTriangles( );"
            source = substitute(source, anchor, anchor + "\n    placement::flush();")
        elif name == "grguMisc.cpp":
            anchor = "    OpenGL.ClipMaxY = OpenGL.WindowHeight * maxy / Glide.WindowHeight;"
            source = substitute(source, anchor, anchor +
                "\n    if (presentation::closedWipe(minx,miny,maxx,maxy)) OpenGL.ClipMaxY = OpenGL.ClipMinY;")
            anchor = "    Glide.State.ClipMinX = minx;"
            source = substitute(source, anchor,
                "    if (Glide.State.ClipMinX != minx || Glide.State.ClipMaxX != maxx ||\n"
                "        Glide.State.ClipMinY != miny || Glide.State.ClipMaxY != maxy) placement::flush();\n" + anchor)
        elif name == "grguDepth.cpp":
            anchor = "    Glide.State.DepthBufferMode = mode;"
            source = substitute(
                source,
                anchor,
                "    if (Glide.State.DepthBufferMode != mode) placement::flush();\n" + anchor,
            )
        path.write_text(source, encoding="latin1", newline="\n")
