// x86 only. All game-facing calls retain the original stack and return address.
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

namespace {
enum Kind : uint8_t { Data = 1, Discovery, Register, Ack };
#pragma pack(push, 1)
struct Header {
    char magic[4];
    uint8_t kind, flags;
    uint16_t port;       // little endian, like length
    uint32_t ip;         // network order
    uint16_t length, reserved;
};
#pragma pack(pop)
static_assert(sizeof(Header) == 16 && sizeof(void*) == 4, "TMP1 on x86");

bool bridged, direct;
uint16_t gamePort;
sockaddr_in bridge, host;
wchar_t directHost[256];
uint16_t directPort;

sockaddr_in endpoint(uint32_t ip, uint16_t port) {
    sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = ip;
    addr.sin_port = htons(port);
    return addr;
}

void configure() {
    wchar_t path[MAX_PATH];
    DWORD size = GetFullPathNameW(L"LabMultiplayer.ini", MAX_PATH, path, nullptr);
    if (!size || size >= MAX_PATH) return;
    auto read = [&](const wchar_t* key, wchar_t* value, DWORD capacity) {
        GetPrivateProfileStringW(L"multiplayer", key, L"", value, capacity, path);
        value[wcscspn(value, L" \t;")] = 0;
    };
    auto port = [&](const wchar_t* key, uint16_t fallback) -> uint16_t {
        UINT p = GetPrivateProfileIntW(L"multiplayer", key, fallback, path);
        return p && p <= 65535 ? static_cast<uint16_t>(p) : fallback;
    };
    wchar_t value[64];
    read(L"mode", value, _countof(value));
    bridged = !_wcsicmp(value, L"host") || !_wcsicmp(value, L"client");
    direct = !_wcsicmp(value, L"direct");
    gamePort = port(L"game_port", 2766);
    bridge = endpoint(htonl(INADDR_LOOPBACK), port(L"bridge_port", 27660));
    host = endpoint(htonl(INADDR_LOOPBACK), gamePort);
    read(L"host_virtual_ip", value, _countof(value));
    IN_ADDR ip;
    if (InetPtonW(AF_INET, value, &ip) == 1) host.sin_addr = ip;
    read(L"direct_host", directHost, _countof(directHost));
    directPort = port(L"direct_port", gamePort);
}

int error(int code) {
    WSASetLastError(code);
    return SOCKET_ERROR;
}

int transmit(SOCKET s, Kind kind, const sockaddr_in& peer, const char* data, int len, int flags) {
    if (len < 0 || (!data && len)) return error(WSAEFAULT);
    if (len > 65507 - int(sizeof(Header))) return error(WSAEMSGSIZE);
    Header h = {{'T','M','P','1'}, kind, 0, ntohs(peer.sin_port), peer.sin_addr.s_addr,
                static_cast<uint16_t>(len), 0};
    WSABUF parts[] = {{sizeof(h), reinterpret_cast<char*>(&h)},
                      {static_cast<ULONG>(len), const_cast<char*>(data)}};
    DWORD sent;
    if (WSASendTo(s, parts, len ? 2 : 1, &sent, flags, reinterpret_cast<sockaddr*>(&bridge),
                  sizeof(bridge), nullptr, nullptr)) return SOCKET_ERROR;
    return len;
}

int WSAAPI gameBind(SOCKET s, const sockaddr* name, int size) {
    if (!name || size < int(sizeof(sockaddr_in)) || name->sa_family != AF_INET)
        return bind(s, name, size);
    sockaddr_in local = *reinterpret_cast<const sockaddr_in*>(name);
    if (bridged) {
        local = endpoint(htonl(INADDR_LOOPBACK), 0);
    } else if ((ntohl(local.sin_addr.s_addr) >> 24) != 127) {
        // A hostname lookup can select a VPN/Hyper-V adapter. Preserve explicit loopback.
        local.sin_addr.s_addr = INADDR_ANY;
    }
    int result = bind(s, reinterpret_cast<sockaddr*>(&local), sizeof(local));
    if (result || !bridged) return result;
    return transmit(s, Register, host, nullptr, 0, 0);
}

int WSAAPI gameName(SOCKET s, sockaddr* name, int* size) {
    int result = getsockname(s, name, size);
    if (!result && bridged && name->sa_family == AF_INET)
        reinterpret_cast<sockaddr_in*>(name)->sin_port = htons(gamePort);
    return result;
}

int WSAAPI gameSend(SOCKET s, const char* data, int len, int flags, const sockaddr* to, int size) {
    if ((!bridged && !direct) || !to || size < int(sizeof(sockaddr_in)) || to->sa_family != AF_INET)
        return sendto(s, data, len, flags, to, size);
    auto peer = *reinterpret_cast<const sockaddr_in*>(to);
    bool broadcast = (ntohl(peer.sin_addr.s_addr) & 255) == 255;
    if (bridged) {
        if (broadcast) peer.sin_addr = host.sin_addr;
        return transmit(s, broadcast ? Discovery : Data, peer, data, len, flags);
    }
    if (!broadcast || !directHost[0]) return sendto(s, data, len, flags, to, size);
    ADDRINFOW hints = {}, *addresses = nullptr;
    hints.ai_family = AF_INET;
    hints.ai_socktype = SOCK_DGRAM;
    int status = GetAddrInfoW(directHost, nullptr, &hints, &addresses);
    if (status) return error(status);
    peer = *reinterpret_cast<sockaddr_in*>(addresses->ai_addr);
    FreeAddrInfoW(addresses);
    peer.sin_port = htons(directPort);
    return sendto(s, data, len, flags, reinterpret_cast<sockaddr*>(&peer), sizeof(peer));
}

int WSAAPI gameReceive(SOCKET s, char* data, int len, int flags, sockaddr* from, int* size) {
    if (!bridged) return recvfrom(s, data, len, flags, from, size);
    if (len < 0 || (!data && len) || (from && (!size || *size < int(sizeof(sockaddr_in)))))
        return error(WSAEFAULT);
    // Read the whole datagram even when the game supplied a tiny peek buffer.
    static thread_local char packet[65507];
    for (;;) {
        sockaddr_in src = {};
        int n = sizeof(src);
        int count = recvfrom(s, packet, sizeof(packet), flags, reinterpret_cast<sockaddr*>(&src), &n);
        if (count == SOCKET_ERROR) return SOCKET_ERROR;
        Header h;
        if (src.sin_addr.s_addr == bridge.sin_addr.s_addr && src.sin_port == bridge.sin_port &&
            count >= int(sizeof(h))) {
            memcpy(&h, packet, sizeof(h));
            if (!memcmp(h.magic, "TMP1", 4) && (h.kind == Data || h.kind == Discovery) &&
                !h.flags && !h.reserved && count == int(sizeof(h)) + h.length) {
                if (from) {
                    *reinterpret_cast<sockaddr_in*>(from) = endpoint(h.ip, h.port);
                    *size = sizeof(sockaddr_in);
                }
                int copied = len < h.length ? len : h.length;
                if (copied) memcpy(data, packet + sizeof(h), copied);
                return copied == h.length ? copied : error(WSAEMSGSIZE);
            }
        }
        // Drain ACKs, malformed packets and unrelated senders even under MSG_PEEK.
        if ((flags & MSG_PEEK) &&
            recvfrom(s, packet, sizeof(packet), flags & ~MSG_PEEK, nullptr, nullptr) == SOCKET_ERROR)
            return SOCKET_ERROR;
    }
}

// The real UDP socket owns its lifetime, blocking state and socket options.
int WSAAPI gameClose(SOCKET s) { return closesocket(s); }
int WSAAPI gameIoctl(SOCKET s, long cmd, u_long* arg) { return ioctlsocket(s, cmd, arg); }
int WSAAPI gameOption(SOCKET s, int level, int opt, const char* value, int size) {
    return setsockopt(s, level, opt, value, size);
}

bool intercept(HMODULE module) {
    struct Hook { WORD ordinal; const char* name; FARPROC replacement; };
    const Hook hooks[] = {
        {2, "bind", FARPROC(gameBind)}, {3, "closesocket", FARPROC(gameClose)},
        // WSOCK32 ordinal 6 is getsockname. Ordinal 7 is the five-argument getsockopt.
        {6, "getsockname", FARPROC(gameName)}, {12, "ioctlsocket", FARPROC(gameIoctl)},
        {17, "recvfrom", FARPROC(gameReceive)}, {20, "sendto", FARPROC(gameSend)},
        {21, "setsockopt", FARPROC(gameOption)}
    };
    auto base = reinterpret_cast<BYTE*>(module);
    auto dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
    auto nt = reinterpret_cast<IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    DWORD rva = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress;
    if (!rva) return !bridged && !direct;
    auto imports = reinterpret_cast<IMAGE_IMPORT_DESCRIPTOR*>(base + rva);
    for (; imports->Name; ++imports) {
        if (_stricmp(reinterpret_cast<char*>(base + imports->Name), "WSOCK32.dll")) continue;
        auto slots = reinterpret_cast<IMAGE_THUNK_DATA*>(base + imports->FirstThunk);
        auto lookup = reinterpret_cast<IMAGE_THUNK_DATA*>(base + imports->OriginalFirstThunk);
        for (int i = 0; slots[i].u1.Function; ++i) {
            auto& slot = slots[i].u1.Function;
            for (const Hook& hook : hooks) {
                if (!bridged && hook.ordinal != 2 && !(direct && hook.ordinal == 20)) continue;
                if (!imports->OriginalFirstThunk) {
                    auto proc = GetProcAddress(GetModuleHandleW(L"wsock32.dll"), hook.name);
                    if (slot != DWORD(proc)) continue;
                } else {
                    DWORD id = lookup[i].u1.Ordinal;
                    if (IMAGE_SNAP_BY_ORDINAL(id)) {
                        if (IMAGE_ORDINAL(id) != hook.ordinal) continue;
                    } else {
                        auto symbol = reinterpret_cast<IMAGE_IMPORT_BY_NAME*>(base + id);
                        if (strcmp(symbol->Name, hook.name)) continue;
                    }
                }
                DWORD old;
                if (!VirtualProtect(&slot, sizeof(slot), PAGE_READWRITE, &old)) return false;
                slot = DWORD(hook.replacement);
                if (!VirtualProtect(&slot, sizeof(slot), old, &old)) return false;
                break;
            }
        }
    }
    return true;
}

INIT_ONCE once = INIT_ONCE_STATIC_INIT;
FARPROC targets[30];
extern "C" IMAGE_DOS_HEADER __ImageBase;

BOOL CALLBACK initialize(PINIT_ONCE, void*, void**) {
    wchar_t path[MAX_PATH];
    auto self = reinterpret_cast<HMODULE>(&__ImageBase);
    DWORD size = GetModuleFileNameW(self, path, MAX_PATH);
    if (!size || size >= MAX_PATH) return FALSE;
    wchar_t* file = wcsrchr(path, L'\\');
    if (!file) return FALSE;
    ++file;
    auto load = [&](const wchar_t* relative) -> HMODULE {
        if (wcslen(relative) >= _countof(path) - (file - path)) return nullptr;
        wcscpy_s(file, _countof(path) - (file - path), relative);
        return LoadLibraryW(path);
    };
    HMODULE original = load(L"tachyon-remastered.original\\Netsock.dll");
    if (!original) original = load(L"Netsock.original.dll");
    if (!original) return FALSE;
    configure();
    // Keep both modules resident while the original IAT references our code.
    HMODULE pinned;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN,
                            reinterpret_cast<LPCWSTR>(self), &pinned) || !intercept(original)) {
        FreeLibrary(original);
        return FALSE;
    }
#define FORWARD(name, index) targets[index] = GetProcAddress(original, #name);
#include "exports.inc"
#undef FORWARD
    return TRUE;
}

// Resolve on first use, outside the loader lock. Retail exports are cdecl.
FARPROC __cdecl resolve(int index) {
    return InitOnceExecuteOnce(&once, initialize, nullptr, nullptr) ? targets[index] : nullptr;
}
}

#define FORWARD(name, index)                       \
    extern "C" __declspec(naked) void name() {     \
        __asm push index                           \
        __asm call resolve                         \
        __asm add esp, 4                           \
        __asm test eax, eax                        \
        __asm jz unavailable                       \
        __asm jmp eax                              \
        __asm unavailable:                         \
        __asm ret                                  \
    }
#include "exports.inc"
