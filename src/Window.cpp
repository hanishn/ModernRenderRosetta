#include "vksample/Window.hpp"

#include "vksample/Log.hpp"
#include "vksample/RuntimeConfig.hpp"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <algorithm>
#include <chrono>
#include <stdexcept>
#include <string>

namespace vksample {
namespace {

struct WindowState {
    int width = 960;
    int height = 640;
    int seconds = 0;
    std::chrono::steady_clock::time_point closeAt{};
    Logger* logger = nullptr;
    bool closeOnTimer = false;
};

std::wstring toWideAscii(const char* value) {
    const String text(value);
    return std::wstring(text.begin(), text.end());
}

String lastErrorMessage(const char* action) {
    const DWORD code = GetLastError();
    return String(action) + runtime_config::kDiagnosticWindowErrorGetLastErrorSeparator + std::to_string(code);
}

void log(WindowState* state, const String& message) {
    if (state && state->logger) {
        state->logger->info(String(runtime_config::kDiagnosticWindowLogPrefix) + message);
    }
}

void drawTriangle(HDC dc, RECT rect) {
    HBRUSH background = CreateSolidBrush(RGB(18, 24, 30));
    FillRect(dc, &rect, background);
    DeleteObject(background);

    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    POINT pts[3] = {
        {rect.left + w / 2, rect.top + h / 5},
        {rect.left + w / 5, rect.top + (h * 4) / 5},
        {rect.left + (w * 4) / 5, rect.top + (h * 4) / 5},
    };

    HBRUSH triangle = CreateSolidBrush(RGB(36, 180, 150));
    HPEN pen = CreatePen(PS_SOLID, 3, RGB(240, 210, 110));
    HGDIOBJ oldBrush = SelectObject(dc, triangle);
    HGDIOBJ oldPen = SelectObject(dc, pen);
    Polygon(dc, pts, 3);
    SelectObject(dc, oldBrush);
    SelectObject(dc, oldPen);
    DeleteObject(triangle);
    DeleteObject(pen);

    SetBkMode(dc, TRANSPARENT);
    SetTextColor(dc, RGB(232, 238, 242));
    const std::wstring title = toWideAscii(runtime_config::kDiagnosticWindowPreviewTitle);
    TextOutW(dc, 24, 24, title.c_str(), static_cast<int>(title.size()));
    SetTextColor(dc, RGB(156, 170, 181));
    const std::wstring note = toWideAscii(runtime_config::kDiagnosticWindowPreviewNote);
    TextOutW(dc, 24, 52, note.c_str(), static_cast<int>(note.size()));
}

LRESULT CALLBACK windowProc(HWND hwnd, UINT msg, WPARAM wparam, LPARAM lparam) {
    auto* state = reinterpret_cast<WindowState*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
    switch (msg) {
    case WM_CREATE: {
        auto* create = reinterpret_cast<CREATESTRUCTW*>(lparam);
        state = reinterpret_cast<WindowState*>(create->lpCreateParams);
        SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(state));
        log(state, runtime_config::kDiagnosticWindowCreateReceived);
        if (state && state->closeOnTimer) {
            SetTimer(hwnd, 1, 100, nullptr);
            log(state, String(runtime_config::kDiagnosticWindowCloseTimerArmedPrefix) + std::to_string(state->seconds) +
                           runtime_config::kDiagnosticWindowCloseTimerArmedSuffix);
        } else {
            log(state, runtime_config::kDiagnosticWindowTimerDisabled);
        }
        return 0;
    }
    case WM_SHOWWINDOW:
        log(state, String(runtime_config::kDiagnosticWindowShowWindowPrefix) +
                       (wparam ? runtime_config::kDiagnosticBooleanTrue : runtime_config::kDiagnosticBooleanFalse));
        return 0;
    case WM_TIMER:
        if (state && state->closeOnTimer && std::chrono::steady_clock::now() >= state->closeAt) {
            log(state, runtime_config::kDiagnosticWindowTimerElapsed);
            DestroyWindow(hwnd);
        }
        return 0;
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        RECT rect;
        GetClientRect(hwnd, &rect);
        drawTriangle(dc, rect);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_CLOSE:
        log(state, runtime_config::kDiagnosticWindowCloseReceived);
        DestroyWindow(hwnd);
        return 0;
    case WM_DESTROY:
        log(state, runtime_config::kDiagnosticWindowDestroyPostingQuit);
        PostQuitMessage(0);
        return 0;
    default:
        return DefWindowProcW(hwnd, msg, wparam, lparam);
    }
}

} // namespace

void showTriangleWindow(int width, int height, int seconds, Logger* logger) {
    WindowState state;
    state.width = std::max(width, 320);
    state.height = std::max(height, 240);
    state.seconds = seconds;
    state.closeOnTimer = seconds > 0;
    state.logger = logger;
    if (state.closeOnTimer) {
        state.closeAt = std::chrono::steady_clock::now() + std::chrono::seconds(state.seconds);
    }

    log(&state, String(runtime_config::kDiagnosticWindowPreparingVisiblePrefix) + std::to_string(state.width) +
                    runtime_config::kDiagnosticDimensionSeparator + std::to_string(state.height));
    HINSTANCE instance = GetModuleHandleW(nullptr);
    const wchar_t* className = L"VulkanSampleVisibleWindow";
    WNDCLASSW wc{};
    wc.lpfnWndProc = windowProc;
    wc.hInstance = instance;
    wc.lpszClassName = className;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    const ATOM atom = RegisterClassW(&wc);
    if (atom == 0) {
        const DWORD code = GetLastError();
        if (code != ERROR_CLASS_ALREADY_EXISTS) {
            throw std::runtime_error(String("RegisterClassW") + runtime_config::kDiagnosticWindowErrorGetLastErrorSeparator +
                                     std::to_string(code));
        }
        log(&state, runtime_config::kDiagnosticWindowClassAlreadyRegistered);
    } else {
        log(&state, runtime_config::kDiagnosticWindowClassRegistered);
    }

    RECT rect{0, 0, state.width, state.height};
    if (!AdjustWindowRect(&rect, WS_OVERLAPPEDWINDOW, FALSE)) {
        throw std::runtime_error(lastErrorMessage("AdjustWindowRect"));
    }
    const std::wstring windowTitle = toWideAscii(runtime_config::kApplicationName);
    HWND hwnd = CreateWindowExW(0, className, windowTitle.c_str(), WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT,
                                rect.right - rect.left, rect.bottom - rect.top, nullptr, nullptr, instance, &state);
    if (!hwnd) {
        throw std::runtime_error(lastErrorMessage("CreateWindowExW"));
    }
    log(&state, runtime_config::kDiagnosticWindowCreateSucceeded);
    ShowWindow(hwnd, SW_SHOWNORMAL);
    UpdateWindow(hwnd);
    SetForegroundWindow(hwnd);
    log(&state, runtime_config::kDiagnosticWindowEnteredMessageLoop);

    MSG msg{};
    while (true) {
        const BOOL result = GetMessageW(&msg, nullptr, 0, 0);
        if (result == -1) {
            throw std::runtime_error(lastErrorMessage("GetMessageW"));
        }
        if (result == 0) {
            break;
        }
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    log(&state, runtime_config::kDiagnosticWindowMessageLoopExited);
}

} // namespace vksample
