# A local Glide 2 renderer for the flight lab

The Steam game has a 3dfx mode. That mode expects a Glide 2 graphics library. The lab can compile [OpenGLide](https://github.com/voyageur/openglide/tree/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92) for the original 32-bit program and translate Glide operations to OpenGL. Use this for controlled comparisons on your own installed game. No game data goes into the build.

## Build on Windows

Use Python 3.10+, Visual Studio Build Tools with x86 C++ and the Windows SDK. The commands run from the project root. The first command can fetch missing public source files over HTTPS. The other two work offline once the cache exists.

```powershell
python -m tools.glide build --fetch
python -m tools.glide check
python -m tools.glide build
```

The [input list](../tools/glide/sources.py) pins all three revisions, byte counts and SHA-256 digests. A mismatch stops the build. The local cache lives under `.local/glide/sources`. No SDK header is installed globally. Builds run in a temporary directory. The compiler assembles the Windows target with the upstream stdcall exports. A successful build keeps the driver, template configuration, license and build record together under `.local/glide/<record digest>`. A failed build leaves the selected version intact. The check verifies these local files against that record and the current source pins. It cannot establish trust in an untrusted working directory.

## Attribution and scope

- [OpenGLide, revision ad9a3dd](https://github.com/voyageur/openglide/tree/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92) includes its [GNU Lesser General Public License 2.1](https://github.com/voyageur/openglide/blob/ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92/LICENSE). Keep the original notices and corresponding source available for any planned distribution. Revisit distribution terms before packaging.
- The Khronos Group publishes [GL/glext.h](https://github.com/KhronosGroup/OpenGL-Registry/blob/6af574a14089ccfee87efe230ebcdd8742859813/api/GL/glext.h) and [KHR/khrplatform.h](https://github.com/KhronosGroup/EGL-Registry/blob/aa39a34729e6d20b0b982e279c351976a5c91075/api/KHR/khrplatform.h) with permissive notices in each file. The verified downloads retain both.
- Local testing uses the original game in a [disposable environment](compatibility-lab.md). The repository contains the build recipe. Keep all dependency sources, binaries and game inputs outside Git. The build never looks up a Steam directory, changes a Windows display or starts the game.

## Separate input and display

For UHD tests, [the local extension](../tools/glide/extension.py) integrates an [owned presentation window](../tools/glide/presentation.h) into an ephemeral copy of OpenGLide's Windows backend at compile time. It only selects that mode for the 2880 × 2160 request on a 3840 × 2160 desktop. The original game window remains 640 × 480 at (0, 0) with focus. The black backdrop spans the desktop. Its OpenGL child occupies (480, 0) through (3359, 2159). Creation checks the actual screen rectangle. The regular 640 × 480 path uses OpenGLide's normal drawable. The build record includes the extension revision.

Windows documents [owned windows](https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features#owned-windows), [WS_EX_NOACTIVATE](https://learn.microsoft.com/en-us/windows/win32/winmsg/extended-window-styles) and [same-thread input hit testing](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-nchittest). The drawable accepts no focus. No input remapping, game patch, host display override or private game interface is used. This experiment has only run in the private Wine environment.

```powershell
python -m tools.lab --session sol4k start --glide --uhd
python -m tools.lab --session sol4k launch
python -m tools.lab --session sol4k info
python -m tools.lab --session sol4k snap menu
```

Follow [the opening sequence](compatibility-lab.md#repeat-the-opening) with `sol4k` as the session. To discard the pilot and renderer, run `python -m tools.lab --session sol4k stop`. To start with the original Direct3D control, omit both graphics flags on the next fresh session.
