/**
 * DigitalPersona Bridge - Linux Native C Helper Implementation
 * Provides a clean C bridge between Python ctypes and libdpfpdd.so / libdpfj.so.
 */

#include "dp_helper.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>

/* Function pointer definitions matching official DP SDK signatures */
typedef int (*fn_dpfpdd_init)(void);
typedef int (*fn_dpfpdd_exit)(void);
typedef int (*fn_dpfpdd_query_devices)(unsigned int*, void*);
typedef int (*fn_dpfpdd_open)(const char*, void**);
typedef int (*fn_dpfpdd_close)(void*);
typedef int (*fn_dpfj_create_fmd_from_raw)(const unsigned char*, unsigned int, unsigned int, unsigned int, unsigned int, unsigned int, unsigned int, unsigned int, unsigned char*, unsigned int*);
typedef int (*fn_dpfj_compare)(unsigned int, const unsigned char*, unsigned int, unsigned int, unsigned int, const unsigned char*, unsigned int, unsigned int, unsigned int*);

static void* g_libdpfpdd = NULL;
static void* g_libdpfj = NULL;

static fn_dpfpdd_init p_dpfpdd_init = NULL;
static fn_dpfpdd_exit p_dpfpdd_exit = NULL;
static fn_dpfpdd_query_devices p_dpfpdd_query_devices = NULL;
static fn_dpfpdd_open p_dpfpdd_open = NULL;
static fn_dpfpdd_close p_dpfpdd_close = NULL;
static fn_dpfj_create_fmd_from_raw p_dpfj_create_fmd_from_raw = NULL;
static fn_dpfj_compare p_dpfj_compare = NULL;

int dp_helper_init(void) {
    if (g_libdpfpdd && g_libdpfj) {
        return 0; /* Already initialized */
    }

    g_libdpfpdd = dlopen("libdpfpdd.so", RTLD_NOW | RTLD_GLOBAL);
    if (!g_libdpfpdd) {
        g_libdpfpdd = dlopen("/usr/lib/libdpfpdd.so", RTLD_NOW | RTLD_GLOBAL);
    }

    g_libdpfj = dlopen("libdpfj.so", RTLD_NOW | RTLD_GLOBAL);
    if (!g_libdpfj) {
        g_libdpfj = dlopen("/usr/lib/libdpfj.so", RTLD_NOW | RTLD_GLOBAL);
    }

    if (!g_libdpfpdd || !g_libdpfj) {
        return -1; /* Missing SDK shared objects */
    }

    p_dpfpdd_init = (fn_dpfpdd_init)dlsym(g_libdpfpdd, "dpfpdd_init");
    p_dpfpdd_exit = (fn_dpfpdd_exit)dlsym(g_libdpfpdd, "dpfpdd_exit");
    p_dpfpdd_query_devices = (fn_dpfpdd_query_devices)dlsym(g_libdpfpdd, "dpfpdd_query_devices");
    p_dpfpdd_open = (fn_dpfpdd_open)dlsym(g_libdpfpdd, "dpfpdd_open");
    p_dpfpdd_close = (fn_dpfpdd_close)dlsym(g_libdpfpdd, "dpfpdd_close");

    p_dpfj_create_fmd_from_raw = (fn_dpfj_create_fmd_from_raw)dlsym(g_libdpfj, "dpfj_create_fmd_from_raw");
    p_dpfj_compare = (fn_dpfj_compare)dlsym(g_libdpfj, "dpfj_compare");

    if (p_dpfpdd_init) {
        return p_dpfpdd_init();
    }
    return 0;
}

void dp_helper_exit(void) {
    if (p_dpfpdd_exit) {
        p_dpfpdd_exit();
    }
    if (g_libdpfpdd) {
        dlclose(g_libdpfpdd);
        g_libdpfpdd = NULL;
    }
    if (g_libdpfj) {
        dlclose(g_libdpfj);
        g_libdpfj = NULL;
    }
}

int dp_helper_open(const char* device_name, void** dev_handle) {
    if (!p_dpfpdd_open) return -1;
    return p_dpfpdd_open(device_name, dev_handle);
}

int dp_helper_close(void* dev_handle) {
    if (!p_dpfpdd_close) return -1;
    return p_dpfpdd_close(dev_handle);
}

int dp_helper_extract_fmd(const unsigned char* img_data, unsigned int img_size, unsigned int width, unsigned int height, unsigned int dpi, unsigned char* fmd_buffer, unsigned int* fmd_size) {
    if (!p_dpfj_create_fmd_from_raw) return -1;
    return p_dpfj_create_fmd_from_raw(img_data, img_size, width, height, dpi, 0, 0, 0 /* DPFJ_FMD_DP_PRE_REG_FEATURES */, fmd_buffer, fmd_size);
}

int dp_helper_compare(const unsigned char* fmd1, unsigned int fmd1_size, const unsigned char* fmd2, unsigned int fmd2_size, unsigned int* score) {
    if (!p_dpfj_compare) return -1;
    return p_dpfj_compare(0 /* DPFJ_FMD_DP_PRE_REG_FEATURES */, fmd1, fmd1_size, 0, 1 /* DPFJ_FMD_DP_REG_FEATURES */, fmd2, fmd2_size, 0, score);
}
