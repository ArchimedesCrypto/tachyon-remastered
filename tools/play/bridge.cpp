// Local bridge for the disposable Xvfb screen. No host input or socket listener.
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <csignal>
#include <string>
#include <jpeglib.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <X11/extensions/XShm.h>
#include <sys/ipc.h>
#include <sys/shm.h>
#include <unistd.h>

namespace {
struct DisplayBuffer {
    Display *d;
    Window root;
    XImage *img = nullptr;
    XShmSegmentInfo segment = {};
    int left = 0, width = 0, height = 0;
    bool attached = false;

    explicit DisplayBuffer(Display *screen) : d(screen), root(DefaultRootWindow(screen)) {}
    bool open() {
        const int screen = DefaultScreen(d);
        width = DisplayWidth(d, screen);
        height = DisplayHeight(d, screen);
        if (width == 3840 && height == 2160) {
            const char *wide = std::getenv("FLIGHT_WIDE");
            if (!wide || std::strcmp(wide, "1")) {
                left = 480;
                width = 2880;
            }
        } else if (width != 640 || height != 480) return false;
        if (DefaultDepth(d,screen) != 24 || !XShmQueryExtension(d)) return false;
        img = XShmCreateImage(d, DefaultVisual(d,screen), 24, ZPixmap, nullptr,
                              &segment, width, height);
        if (!img || img->bits_per_pixel != 32 || img->byte_order != LSBFirst ||
            img->red_mask != 0xff0000 || img->green_mask != 0xff00 || img->blue_mask != 0xff)
            return false;
        segment.shmid = shmget(IPC_PRIVATE, size_t(img->bytes_per_line)*height, IPC_CREAT | 0600);
        if (segment.shmid < 0) return false;
        void *address = shmat(segment.shmid, nullptr, 0);
        if (address == reinterpret_cast<void*>(-1)) {
            shmctl(segment.shmid,IPC_RMID,nullptr);
            return false;
        }
        segment.shmaddr = img->data = static_cast<char*>(address);
        segment.readOnly = False;
        attached = XShmAttach(d,&segment);
        XSync(d,False);
        shmctl(segment.shmid,IPC_RMID,nullptr);
        return attached;
    }
    ~DisplayBuffer() {
        if (attached) XShmDetach(d,&segment);
        if (img) {
            img->data = nullptr;
            XDestroyImage(img);
        }
        if (segment.shmaddr) shmdt(segment.shmaddr);
    }
    bool emit() {
        if (!XShmGetImage(d,root,img,left,0,AllPlanes)) return false;
        jpeg_compress_struct c{};
        jpeg_error_mgr error{};
        c.err = jpeg_std_error(&error);
        jpeg_create_compress(&c);
        unsigned char *data = nullptr;
        unsigned long size = 0;
        jpeg_mem_dest(&c, &data, &size);
        c.image_width = width;
        c.image_height = height;
        c.input_components = 4;
        c.in_color_space = JCS_EXT_BGRX;
        jpeg_set_defaults(&c);
        // Full chroma preserves small instrument labels.
        for (int i = 0; i < c.num_components; ++i)
            c.comp_info[i].h_samp_factor = c.comp_info[i].v_samp_factor = 1;
        jpeg_set_quality(&c, 94, TRUE);
        jpeg_start_compress(&c, TRUE);
        while (c.next_scanline < c.image_height) {
            auto *row = reinterpret_cast<unsigned char*>(img->data + c.next_scanline*img->bytes_per_line);
            jpeg_write_scanlines(&c, &row, 1);
        }
        jpeg_finish_compress(&c);
        jpeg_destroy_compress(&c);
        const uint32_t fields[]{uint32_t(size),uint32_t(width),uint32_t(height)};
        const bool ok = size > 0 && size <= (32U << 20) &&
            std::fwrite(fields,sizeof(fields),1,stdout) == 1 &&
            std::fwrite(data,1,size,stdout) == size && std::fflush(stdout) == 0;
        std::free(data);
        return ok;
    }
};

struct Controls {
    Display *d;
    std::array<bool,256> keys{};
    std::array<bool,6> buttons{};
    void reset() {
        for (unsigned i=1; i<keys.size(); ++i)
            if (keys[i]) XTestFakeKeyEvent(d,i,False,CurrentTime);
        for (unsigned i=1; i<buttons.size(); ++i)
            if (buttons[i]) XTestFakeButtonEvent(d,i,False,CurrentTime);
        keys.fill(false);
        buttons.fill(false);
        XFlush(d);
    }
    bool input(const char *line) {
        int a = 0, b = 0;
        char symbol[32]{}, tail;
        if (!std::strcmp(line,"reset\n")) {
            reset();
        } else if (std::sscanf(line,"key %d %31[a-zA-Z0-9_] %c",&a,symbol,&tail) == 2 &&
                   (a == 0 || a == 1)) {
            const KeySym ks = XStringToKeysym(symbol);
            const KeyCode k = ks == NoSymbol ? 0 : XKeysymToKeycode(d,ks);
            if (!k) return false;
            if (keys[k] != bool(a)) XTestFakeKeyEvent(d,k,a,CurrentTime);
            keys[k] = a;
        } else if (std::sscanf(line,"button %d %d %c",&a,&b,&tail) == 2 &&
                   a >= 1 && a <= 5 && (b == 0 || b == 1)) {
            if (buttons[a] != bool(b)) XTestFakeButtonEvent(d,a,b,CurrentTime);
            buttons[a] = b;
        } else if (std::sscanf(line,"move %d %d %c",&a,&b,&tail) == 2 &&
                   a >= 0 && a < 640 && b >= 0 && b < 480) {
            XTestFakeMotionEvent(d,DefaultScreen(d),a,b,CurrentTime);
        } else if (std::sscanf(line,"look %d %d %c",&a,&b,&tail) == 2 &&
                   a >= -320 && a < 320 && b >= -240 && b < 240) {
            XTestFakeRelativeMotionEvent(d,a,b,CurrentTime);
        } else return false;
        XFlush(d);
        return true;
    }
    ~Controls() { reset(); }
};

int run(Display *d) {
    DisplayBuffer screen(d);
    if (!screen.open()) return 2;
    Controls controls{d};
    char line[128];
    while (std::fgets(line,sizeof(line),stdin)) {
        if (!std::strchr(line,'\n')) return 3;
        if (!std::strcmp(line,"frame\n")) {
            if (access("/tmp/flight-active", F_OK) != 0) {
                const uint32_t end[3]{};
                std::fwrite(end,sizeof(end),1,stdout);
                std::fflush(stdout);
                break;
            }
            if (!screen.emit()) return 4;
        } else if (!std::strcmp(line,"close\n")) break;
        else if (!controls.input(line)) return 5;
    }
    return 0;
}
} // namespace

int main() {
    std::signal(SIGPIPE, SIG_IGN);
    // The viewer is only used by the lab inside its own isolated display.
    Display *d = XOpenDisplay(":81");
    if (!d) return 1;
    const int result = run(d);
    XCloseDisplay(d);
    if (result) std::fprintf(stderr,"Viewer bridge error %d\n",result);
    return result;
}
