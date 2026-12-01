// Persistent software window. Preferences/object lifetimes are in WAYLAND_DEBUG.
#include <SDL3/SDL.h>
#include <chrono>
#include <csignal>
#include <iostream>
#include <unistd.h>

static volatile std::sig_atomic_t stopping = 0;
static void stop(int) { stopping = 1; }

static long long ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
int main() {
    if (!SDL_Init(SDL_INIT_VIDEO)) { std::cerr << SDL_GetError(); return 2; }
    SDL_Window *window = SDL_CreateWindow("fractional-scale diagnosis", 800, 600,
        SDL_WINDOW_HIGH_PIXEL_DENSITY | SDL_WINDOW_RESIZABLE);
    if (!window) { std::cerr << SDL_GetError(); SDL_Quit(); return 3; }
    auto props = SDL_GetWindowProperties(window);
    auto surface = SDL_GetPointerProperty(props, SDL_PROP_WINDOW_WAYLAND_SURFACE_POINTER, nullptr);
    std::cout << "{\"kind\":\"start\",\"monoNs\":" << ns() << ",\"pid\":" << getpid()
              << ",\"windowId\":" << SDL_GetWindowID(window) << ",\"surfacePointer\":\""
              << surface << "\",\"compiledSDL\":" << SDL_VERSION
              << ",\"runtimeSDL\":" << SDL_GetVersion() << "}" << std::endl;
    std::signal(SIGTERM, stop);
    std::signal(SIGINT, stop);
    bool running = true;
    int result = 0;
    while (running && !stopping) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            std::cout << "{\"kind\":\"event\",\"monoNs\":" << ns()
                      << ",\"eventNs\":" << event.common.timestamp << ",\"type\":"
                      << event.type << "}" << std::endl;
            if (event.type == SDL_EVENT_QUIT) running = false;
        }
        SDL_Surface *buffer = SDL_GetWindowSurface(window);
        if (!buffer || !SDL_FillSurfaceRect(buffer, nullptr, 0xffffffff)
                    || !SDL_UpdateWindowSurface(window)) {
            std::cerr << SDL_GetError(); result = 4; break;
        }
        int w, h, pw, ph;
        if (!SDL_GetWindowSize(window, &w, &h)
            || !SDL_GetWindowSizeInPixels(window, &pw, &ph)) { result = 5; break; }
        std::cout << "{\"kind\":\"sample\",\"monoNs\":" << ns()
                  << ",\"windowId\":" << SDL_GetWindowID(window)
                  << ",\"logical\":[" << w << ',' << h << "],\"pixels\":[" << pw << ',' << ph
                  << "],\"buffer\":[" << buffer->w << ',' << buffer->h
                  << "],\"density\":" << SDL_GetWindowPixelDensity(window)
                  << ",\"displayScale\":" << SDL_GetWindowDisplayScale(window) << "}" << std::endl;
        SDL_Delay(100);
    }
    std::cout << "{\"kind\":\"destroy\",\"monoNs\":" << ns() << "}" << std::endl;
    SDL_DestroyWindow(window);
    SDL_Quit();
    return result;
}
