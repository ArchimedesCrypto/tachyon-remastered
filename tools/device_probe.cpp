// Offscreen preflight for a program we build ourselves. No game files or window.
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <stdexcept>

using Microsoft::WRL::ComPtr;
static_assert(sizeof(void*) == 4, "Use the x86 compiler to match the game process");

namespace {
constexpr UINT width = 3840, height = 2160;
constexpr UINT vertexCount = 48;
constexpr uint32_t red = 0xFF0000FF, green = 0xFF00FF00, black = 0xFF000000;

void check(HRESULT hr, const char* what) {
    if (FAILED(hr)) {
        std::fprintf(stderr, "%s failed with HRESULT %08lX\n", what, static_cast<unsigned long>(hr));
        throw std::runtime_error("Direct3D call failed");
    }
}

constexpr char shader[] = R"(
cbuffer Instance : register(b0) {
    float4 placement;
    float4 tint;
};
float4 vs(float3 p : POSITION) : SV_POSITION {
    return float4(p.xy * placement.xy + float2(placement.z, 0), p.z * 0.2 + placement.w, 1);
}
float4 ps() : SV_TARGET { return tint; }
)";

ComPtr<ID3DBlob> compile(const char* entry, const char* target) {
    ComPtr<ID3DBlob> code, error;
    HRESULT hr = D3DCompile(shader, sizeof(shader)-1, nullptr, nullptr, nullptr,
                            entry, target, D3DCOMPILE_ENABLE_STRICTNESS, 0, &code, &error);
    if (FAILED(hr) && error) {
        std::fwrite(error->GetBufferPointer(), 1, error->GetBufferSize(), stderr);
    }
    check(hr, "Compile shader");
    return code;
}

struct Constants {
    float xScale, yScale, xPosition, depth;
    float r, g, b, a;
};

class Probe {
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> context;
    ComPtr<ID3D11Texture2D> color, depth, readback;
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11DepthStencilView> depthView;
    ComPtr<ID3D11Buffer> vertices, constants;

    void targets() {
        D3D11_TEXTURE2D_DESC td{};
        td.Width = width;
        td.Height = height;
        td.MipLevels = td.ArraySize = td.SampleDesc.Count = 1;
        td.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
        td.BindFlags = D3D11_BIND_RENDER_TARGET;
        check(device->CreateTexture2D(&td, nullptr, &color), "Color target");
        check(device->CreateRenderTargetView(color.Get(), nullptr, &target), "Color view");
        td.BindFlags = D3D11_BIND_DEPTH_STENCIL;
        td.Format = DXGI_FORMAT_D32_FLOAT;
        check(device->CreateTexture2D(&td, nullptr, &depth), "Depth target");
        check(device->CreateDepthStencilView(depth.Get(), nullptr, &depthView), "Depth view");
        td.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
        td.BindFlags = 0;
        td.Usage = D3D11_USAGE_STAGING;
        td.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
        check(device->CreateTexture2D(&td, nullptr, &readback), "Readback texture");
        context->OMSetRenderTargets(1, target.GetAddressOf(), depthView.Get());
        D3D11_VIEWPORT vp{0, 0, static_cast<float>(width), static_cast<float>(height), 0, 1};
        context->RSSetViewports(1, &vp);
        ComPtr<ID3D11RasterizerState> state;
        D3D11_RASTERIZER_DESC rs{};
        rs.FillMode = D3D11_FILL_SOLID;
        rs.CullMode = D3D11_CULL_NONE;
        rs.DepthClipEnable = TRUE;
        check(device->CreateRasterizerState(&rs, &state), "Rasterizer");
        context->RSSetState(state.Get());
    }

    void geometry() {
        std::array<float, 3 * vertexCount> data{};
        std::ifstream src("plate.bin", std::ios::binary);
        if (!src.read(reinterpret_cast<char*>(data.data()), sizeof(data)) ||
            src.peek() != std::char_traits<char>::eof()) {
            throw std::runtime_error("Invalid fixture stream");
        }
        D3D11_BUFFER_DESC desc{};
        desc.ByteWidth = sizeof(data);
        desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
        desc.Usage = D3D11_USAGE_IMMUTABLE;
        D3D11_SUBRESOURCE_DATA initial{data.data(), 0, 0};
        check(device->CreateBuffer(&desc, &initial, &vertices), "Vertex buffer");
        UINT stride = sizeof(float) * 3, offset = 0;
        context->IASetVertexBuffers(0, 1, vertices.GetAddressOf(), &stride, &offset);
        context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        desc.ByteWidth = sizeof(Constants);
        desc.Usage = D3D11_USAGE_DEFAULT;
        desc.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
        check(device->CreateBuffer(&desc, nullptr, &constants), "Instance constants");
        context->VSSetConstantBuffers(0, 1, constants.GetAddressOf());
        context->PSSetConstantBuffers(0, 1, constants.GetAddressOf());

        auto vsCode = compile("vs", "vs_4_0");
        auto psCode = compile("ps", "ps_4_0");
        ComPtr<ID3D11VertexShader> vs;
        ComPtr<ID3D11PixelShader> ps;
        ComPtr<ID3D11InputLayout> layout;
        const D3D11_INPUT_ELEMENT_DESC element{"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT,
                                               0, 0, D3D11_INPUT_PER_VERTEX_DATA, 0};
        check(device->CreateVertexShader(vsCode->GetBufferPointer(), vsCode->GetBufferSize(),
                                         nullptr, &vs), "Vertex shader");
        check(device->CreatePixelShader(psCode->GetBufferPointer(), psCode->GetBufferSize(),
                                        nullptr, &ps), "Pixel shader");
        check(device->CreateInputLayout(&element, 1, vsCode->GetBufferPointer(),
                                        vsCode->GetBufferSize(), &layout), "Input layout");
        context->IASetInputLayout(layout.Get());
        context->VSSetShader(vs.Get(), nullptr, 0);
        context->PSSetShader(ps.Get(), nullptr, 0);
    }

    void draw(bool isRed, bool left, bool nearPlane) {
        Constants instance{static_cast<float>(height) / width, 1,
                           left ? -0.2f : 0.2f, nearPlane ? 0.25f : 0.75f,
                           isRed ? 1.0f : 0.0f, isRed ? 0.0f : 1.0f, 0, 1};
        context->UpdateSubresource(constants.Get(), 0, nullptr, &instance, 0, 0);
        context->Draw(vertexCount, 0);
    }

public:
    explicit Probe(bool warp) {
        D3D_FEATURE_LEVEL level{};
        check(D3D11CreateDevice(nullptr, warp ? D3D_DRIVER_TYPE_WARP : D3D_DRIVER_TYPE_HARDWARE,
                                nullptr, 0, nullptr, 0, D3D11_SDK_VERSION,
                                &device, &level, &context), "Create device");
        if (level < D3D_FEATURE_LEVEL_10_0) throw std::runtime_error("Feature level 10.0 required");
        ComPtr<IDXGIDevice> graphics;
        ComPtr<IDXGIAdapter> adapter;
        DXGI_ADAPTER_DESC info{};
        check(device.As(&graphics), "Query DXGI");
        check(graphics->GetAdapter(&adapter), "Query adapter");
        check(adapter->GetDesc(&info), "Query device details");
        std::printf("x86 %s | %ls | feature level 0x%X\n",
                    warp ? "WARP" : "hardware", info.Description, static_cast<unsigned int>(level));
        targets();
        geometry();
    }

    void frame(bool redLeft, bool redNear, bool redFirst) {
        constexpr float clear[] = {0, 0, 0, 1};
        context->ClearRenderTargetView(target.Get(), clear);
        context->ClearDepthStencilView(depthView.Get(), D3D11_CLEAR_DEPTH, 1, 0);
        for (bool isRed : {redFirst, !redFirst}) {
            draw(isRed, redLeft == isRed, redNear == isRed);
        }
        context->CopyResource(readback.Get(), color.Get());
        D3D11_MAPPED_SUBRESOURCE pixels{};
        check(context->Map(readback.Get(), 0, D3D11_MAP_READ, 0, &pixels), "Read pixels");
        const auto sample = [&pixels](UINT x, UINT y, uint32_t expected) {
            const auto* row = static_cast<const uint8_t*>(pixels.pData) + y * pixels.RowPitch;
            uint32_t actual;
            std::memcpy(&actual, row + 4 * x, sizeof(actual));
            if (actual == expected) return true;
            std::fprintf(stderr, "Pixel (%u,%u) expected %08X, got %08X\n", x, y, expected, actual);
            return false;
        };
        const auto left = redLeft ? red : green;
        // Left and right silhouettes, center overlap, cut and uncut corners, background.
        const bool ok = sample(1152, 1080, left) &&
                        sample(2688, 1080, redLeft ? green : red) &&
                        sample(1920, 1080, redNear ? red : green) &&
                        sample(922, 605, left) && sample(3034, 605, black) &&
                        sample(1, 1, black);
        context->Unmap(readback.Get(), 0);
        if (!ok) throw std::runtime_error("Instance, orientation or depth check failed");
    }
};
} // namespace

int main(int argc, char** argv) {
    try {
        Probe probe(argc == 2 && std::strcmp(argv[1], "--warp") == 0);
        for (const bool redLeft : {true, false})
            for (const bool redNear : {true, false})
                for (const bool redFirst : {true, false})
                    probe.frame(redLeft, redNear, redFirst);
        std::puts("PASS: 3840x2160 offscreen, two instances, eight arrangements, 48 pixel checks.");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "Probe failed: %s\n", e.what());
        return 1;
    }
}
