// Steam build 19321 launches this helper synchronously when the user hits Play.
#include <windows.h>
#include <shellapi.h>
#include <mfplay.h>
#include <wrl.h>
#include <cstdio>
#include <string>

using namespace Microsoft::WRL;
using std::wstring;

static int original(const wstring& directory, const wchar_t* args) {
    wstring exe = directory + L"tachyon-remastered.original\\Binkplay.exe";
    wstring command = L"\"" + exe + L"\" " + args;
    STARTUPINFOW startup{sizeof(startup)};
    PROCESS_INFORMATION child{};
    if (!CreateProcessW(exe.c_str(), command.data(), nullptr, nullptr, FALSE, 0,
                        nullptr, nullptr, &startup, &child)) return 0;
    CloseHandle(child.hThread);
    WaitForSingleObject(child.hProcess, INFINITE);
    DWORD code = 0;
    GetExitCodeProcess(child.hProcess, &code);
    CloseHandle(child.hProcess);
    return static_cast<int>(code);
}

static LRESULT CALLBACK windowProc(HWND window, UINT msg, WPARAM key, LPARAM param) {
    switch (msg) {
    case WM_SETCURSOR:
        SetCursor(nullptr);
        return TRUE;
    case WM_KEYDOWN:
        if (key != VK_ESCAPE && key != VK_SPACE && key != VK_RETURN) break;
        [[fallthrough]];
    case WM_LBUTTONDOWN:
    case WM_RBUTTONDOWN:
    case WM_MBUTTONDOWN:
    case WM_XBUTTONDOWN:
    case WM_CLOSE:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(window, msg, key, param);
}

// Default MFPlay callbacks run on the creating STA's message loop.
class Playback final : public RuntimeClass<RuntimeClassFlags<ClassicCom>, IMFPMediaPlayerCallback> {
public:
    bool probe = false;
    bool started = false;
    SIZE size{};
    ULONGLONG duration = 0;
    HRESULT result = S_OK;

    HRESULT start(IMFPMediaPlayer* player) {
        ComPtr<IMFPMediaItem> item;
        HRESULT hr = player->GetMediaItem(&item);
        if (FAILED(hr)) return hr;
        BOOL video = FALSE, audio = FALSE;
        if (FAILED(hr = item->HasVideo(nullptr, &video))) return hr;
        if (FAILED(hr = item->HasAudio(nullptr, &audio))) return hr;
        if (!video || !audio) {
            if (probe) printf("Missing selected stream video=%d audio=%d\n", video, audio);
            return E_FAIL;
        }
        PROPVARIANT time{};
        if (FAILED(hr = player->GetDuration(MFP_POSITIONTYPE_100NS, &time))) return hr;
        if (time.vt == VT_UI8) duration = time.uhVal.QuadPart / 10000;
        PropVariantClear(&time);
        if (!duration) return E_FAIL;
        if (FAILED(hr = player->GetNativeVideoSize(&size, nullptr))) return hr;
        if (FAILED(hr = player->SetAspectRatioMode(MFVideoARMode_PreservePicture))) return hr;
        if (FAILED(hr = player->SetBorderColor(RGB(0, 0, 0)))) return hr;
        if (probe && FAILED(hr = player->SetMute(TRUE))) return hr;
        return player->Play();
    }

    void STDMETHODCALLTYPE OnMediaPlayerEvent(MFP_EVENT_HEADER* event) override {
        HRESULT hr = event->hrEvent;
        if (SUCCEEDED(hr)) {
            switch (event->eEventType) {
            case MFP_EVENT_TYPE_MEDIAITEM_CREATED:
                hr = event->pMediaPlayer->SetMediaItem(MFP_GET_MEDIAITEM_CREATED_EVENT(event)->pMediaItem);
                break;
            case MFP_EVENT_TYPE_MEDIAITEM_SET:
                // S_FALSE means partial playback (e.g. unsupported fpcm audio).
                hr = hr == S_OK ? start(event->pMediaPlayer) : E_FAIL;
                break;
            case MFP_EVENT_TYPE_PLAY:
                started = true;
                break;
            case MFP_EVENT_TYPE_PLAYBACK_ENDED:
                result = started ? S_OK : E_FAIL;
                PostQuitMessage(0);
                return;
            case MFP_EVENT_TYPE_ERROR:
                hr = E_FAIL;
                break;
            }
        }
        if (FAILED(hr)) {
            result = hr;
            PostQuitMessage(0);
        }
    }
};

static HRESULT play(const wchar_t* file, bool probe) {
    // Windows N without Media Feature Pack must still reach the retail player.
    HMODULE library = LoadLibraryExW(L"mfplay.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!library) return HRESULT_FROM_WIN32(GetLastError());
    auto create = reinterpret_cast<decltype(&MFPCreateMediaPlayer)>(
        GetProcAddress(library, "MFPCreateMediaPlayer"));
    if (!create) return E_NOTIMPL;

    WNDCLASSW wc{};
    wc.lpfnWndProc = windowProc;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    wc.lpszClassName = L"TachyonIntro";
    if (!RegisterClassW(&wc)) return HRESULT_FROM_WIN32(GetLastError());
    HWND window = CreateWindowExW(probe ? 0 : WS_EX_TOPMOST, wc.lpszClassName,
        L"Tachyon", WS_POPUP, 0, 0, GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN),
        nullptr, nullptr, wc.hInstance, nullptr);
    if (!window) return HRESULT_FROM_WIN32(GetLastError());
    if (!probe) {
        ShowWindow(window, SW_SHOW);
        SetForegroundWindow(window);
        SetCursor(nullptr);
        UpdateWindow(window);
    }

    auto events = Make<Playback>();
    events->probe = probe;
    ComPtr<IMFPMediaPlayer> player;
    HRESULT hr = create(nullptr, FALSE, 0, events.Get(), window, &player);
    if (SUCCEEDED(hr)) hr = player->CreateMediaItemFromURL(file, FALSE, 0, nullptr);
    if (SUCCEEDED(hr)) {
        const auto deadline = GetTickCount64() + 10000;
        MSG msg{};
        hr = SetTimer(window, 1, 50, nullptr) ? S_OK : E_FAIL;
        while (SUCCEEDED(hr) && GetMessageW(&msg, nullptr, 0, 0) > 0) {
            if (msg.hwnd == window && msg.message == WM_TIMER) {
                if (probe && events->started) {
                    // Require an advancing playback clock, not just container metadata.
                    PROPVARIANT position{};
                    hr = player->GetPosition(MFP_POSITIONTYPE_100NS, &position);
                    bool ready = (position.vt == VT_I8 && position.hVal.QuadPart >= 2000000) ||
                                 (position.vt == VT_UI8 && position.uhVal.QuadPart >= 2000000);
                    PropVariantClear(&position);
                    if (FAILED(hr) || ready) break;
                }
                if (events->started && !probe) KillTimer(window, 1);
                else if (GetTickCount64() >= deadline) {
                    hr = HRESULT_FROM_WIN32(ERROR_TIMEOUT);
                    break;
                }
            }
            if (msg.hwnd == window && msg.message == WM_PAINT && events->started)
                player->UpdateVideo();
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        if (FAILED(events->result)) hr = events->result;
    }
    // Release the display and silence the renderer before MF tears down its graph.
    if (!probe) ShowWindow(window, SW_HIDE);
    if (player) {
        if (!probe && events->started) player->SetMute(TRUE);
        player->Shutdown();
    }
    if (probe && SUCCEEDED(hr))
        printf("OK duration_ms=%llu video=%ldx%ld audio=1\n",
               events->duration, events->size.cx, events->size.cy);
    DestroyWindow(window);
    return hr;
}

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR args, int) {
    wchar_t path[32768];
    DWORD length = GetModuleFileNameW(nullptr, path, ARRAYSIZE(path));
    wstring directory(path, length);
    directory.resize(directory.find_last_of(L'\\') + 1);
    wstring movie = directory + L"LabIntro.mp4";
    int count = 0;
    auto argv = CommandLineToArgvW(GetCommandLineW(), &count);
    if (!argv) return original(directory, args);
    bool probe = count > 1 && !wcscmp(argv[1], L"--probe");
    bool target = count == 1;
    wchar_t setting[2];
    bool bypass = GetEnvironmentVariableW(L"TACHYON_INTRO", setting, 2) == 1 && setting[0] == L'0';
    for (int i = 1; i < count; ++i) {
        wstring arg(argv[i]);
        auto name = arg.c_str() + (arg.find_last_of(L"\\/") + 1);
        if (!_wcsicmp(name, L"tachyon.bik")) target = true;
        else if (arg == L"--original" ||
                 (arg.size() >= 4 && !_wcsicmp(arg.c_str() + arg.size() - 4, L".bik")))
            bypass = true;
    }
    if (probe && count == 3) {
        length = GetFullPathNameW(argv[2], ARRAYSIZE(path), path, nullptr);
        if (!length || length >= ARRAYSIZE(path)) return 2;
        movie = path;
    }
    LocalFree(argv);
    if (probe && count != 3) return 2;
    if (!probe && (bypass || !target || GetFileAttributesW(movie.c_str()) == INVALID_FILE_ATTRIBUTES))
        return original(directory, args);

    SetProcessDPIAware();
    HRESULT hr = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
    if (SUCCEEDED(hr)) {
        hr = play(movie.c_str(), probe);
        CoUninitialize();
    }
    if (SUCCEEDED(hr)) return 0;
    if (!probe) return original(directory, args);
    printf("ERROR Media Foundation HRESULT=0x%08lX\n", hr);
    return 1;
}
