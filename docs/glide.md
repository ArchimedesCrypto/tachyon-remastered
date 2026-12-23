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
