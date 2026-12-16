/**
 * DigitalPersona Bridge - Windows Native C Helper Implementation
 */

#include "dp_helper.h"
#include <windows.h>

typedef int (*fn_dpfpdd_init)(void);
typedef int (*fn_dpfpdd_exit)(void);
typedef int (*fn_dpfpdd_open)(const char*, void**);
typedef int (*fn_dpfpdd_close)(void*);

static HMODULE g_hDpfpdd = NULL;
static fn_dpfpdd_init p_dpfpdd_init = NULL;
static fn_dpfpdd_exit p_dpfpdd_exit = NULL;
static fn_dpfpdd_open p_dpfpdd_open = NULL;
static fn_dpfpdd_close p_dpfpdd_close = NULL;

DP_EXPORT int dp_helper_win_init(void) {
    if (g_hDpfpdd) return 0;

    g_hDpfpdd = LoadLibraryA("dpfpdd.dll");
    if (!g_hDpfpdd) {
        g_hDpfpdd = LoadLibraryA("C:\\Windows\\System32\\dpfpdd.dll");
    }
    if (!g_hDpfpdd) return -1;

    p_dpfpdd_init = (fn_dpfpdd_init)GetProcAddress(g_hDpfpdd, "dpfpdd_init");
    p_dpfpdd_exit = (fn_dpfpdd_exit)GetProcAddress(g_hDpfpdd, "dpfpdd_exit");
    p_dpfpdd_open = (fn_dpfpdd_open)GetProcAddress(g_hDpfpdd, "dpfpdd_open");
    p_dpfpdd_close = (fn_dpfpdd_close)GetProcAddress(g_hDpfpdd, "dpfpdd_close");

    if (p_dpfpdd_init) {
        return p_dpfpdd_init();
    }
    return 0;
}

DP_EXPORT void dp_helper_win_exit(void) {
    if (p_dpfpdd_exit) p_dpfpdd_exit();
    if (g_hDpfpdd) {
        FreeLibrary(g_hDpfpdd);
        g_hDpfpdd = NULL;
    }
}

DP_EXPORT int dp_helper_win_open(const char* device_name, void** dev_handle) {
    if (!p_dpfpdd_open) return -1;
    return p_dpfpdd_open(device_name, dev_handle);
}

DP_EXPORT int dp_helper_win_close(void* dev_handle) {
    if (!p_dpfpdd_close) return -1;
    return p_dpfpdd_close(dev_handle);
}
