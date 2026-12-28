// x86 Ibrowse adapter. Load the original on first use, outside the loader lock.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <string.h>

extern "C" IMAGE_DOS_HEADER __ImageBase;

static HMODULE load_original() {
    wchar_t path[MAX_PATH];
    DWORD length = GetModuleFileNameW(reinterpret_cast<HMODULE>(&__ImageBase), path, MAX_PATH);
    if (!length || length >= MAX_PATH) return nullptr;
    wchar_t* leaf = wcsrchr(path, L'\\');
    if (!leaf) return nullptr;
    ++leaf;
    const size_t space = MAX_PATH - (leaf - path);
    const wchar_t* candidates[] = {
        L"tachyon-remastered.original\\Ibrowse.dll", L"Ibrowse.original.dll"
    };
    for (auto name : candidates) {
        if (wcslen(name) >= space) continue;
        wcscpy_s(leaf, space, name);
        HMODULE dll = LoadLibraryW(path);
        if (dll && dll != reinterpret_cast<HMODULE>(&__ImageBase)) return dll;
    }
    return nullptr;
}

// Each cdecl entry point keeps its caller's stack, including the return address.
// Missing originals fail closed with a zero result.
static FARPROC __cdecl resolve(int ordinal) {
    static HMODULE original = load_original();
    return original ? GetProcAddress(original, MAKEINTRESOURCEA(ordinal)) : nullptr;
}

#define FORWARD(name, ordinal)                             \
    extern "C" __declspec(naked) void ibrowse_##name() {   \
        __asm push ordinal                                 \
        __asm call resolve                                 \
        __asm add esp, 4                                   \
        __asm test eax, eax                                \
        __asm jz missing                                   \
        __asm jmp eax                                      \
        __asm missing:                                     \
        __asm ret                                          \
    }

FORWARD(GetCookieValue, 1)
FORWARD(GetMetaValue, 2)
FORWARD(GetTitle, 3)
FORWARD(Init, 4)
FORWARD(InitEx, 5)
FORWARD(Invalidate, 6)
FORWARD(Next, 7)
FORWARD(OnCancel, 8)
FORWARD(OnChar, 9)
FORWARD(OnKeyDown, 10)
FORWARD(OnKeyUp, 11)
FORWARD(OnLMouseDown, 12)
FORWARD(OnLMouseDrag, 13)
FORWARD(OnLMouseUp, 14)
FORWARD(OnMouseMove, 15)
FORWARD(OnRMouseDown, 16)
FORWARD(OnRMouseDrag, 17)
FORWARD(OnRMouseUp, 18)
FORWARD(OnSysKeyDown, 19)
FORWARD(OnSysKeyUp, 20)
FORWARD(Prev, 22)
FORWARD(Render, 23)
FORWARD(RenderEx, 24)
FORWARD(SetCallback, 25)
FORWARD(SetColor, 26)
FORWARD(SetPrefValue, 27)
FORWARD(SetSize, 28)
FORWARD(ShutDown, 29)

static bool legacy_host(const char* url) {
    if (!url) return false;
    const char* host;
    if (!_strnicmp(url, "http://", 7)) host = url + 7;
    else if (!_strnicmp(url, "https://", 8)) host = url + 8;
    else return false;

    const char* end = host + strcspn(host, "/?#");
    if (memchr(host, '@', end - host)) return false;
    const char* port = static_cast<const char*>(memchr(host, ':', end - host));
    if (port) {
        if (port + 1 == end) return false;
        for (auto p = port + 1; p < end; ++p)
            if (*p < '0' || *p > '9') return false;
        end = port;
    }
    if (end > host && end[-1] == '.') --end;
    const char* domains[] = {"novalogic.com", "novaworld.com", "novaworld.net"};
    for (auto domain : domains) {
        const size_t n = strlen(domain);
        if (size_t(end - host) < n) continue;
        const char* suffix = end - n;
        if ((suffix == host || suffix[-1] == '.') && !_strnicmp(suffix, domain, n))
            return true;
    }
    return false;
}

// Retail ordinal 21 takes one narrow URL pointer and leaves cleanup to the caller.
extern "C" DWORD __cdecl ibrowse_OpenURL(const char* url) {
    using OpenURL = DWORD (__cdecl *)(const char*);
    auto open = reinterpret_cast<OpenURL>(resolve(21));
    if (!open) return 0;
    char ini[MAX_PATH], browser[1024];
    if (legacy_host(url)) {
        DWORD n = GetFullPathNameA("LabMultiplayer.ini", MAX_PATH, ini, nullptr);
        if (n && n < MAX_PATH && GetPrivateProfileIntA("multiplayer", "novaworld_browser", 1, ini)) {
            DWORD count = GetPrivateProfileStringA("multiplayer", "browser_url",
                "http://127.0.0.1:8767/novaworld", browser, sizeof(browser), ini);
            if (count && count < sizeof(browser) - 1) url = browser;
        }
    }
    return open(url);
}
