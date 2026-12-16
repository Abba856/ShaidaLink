/**
 * DigitalPersona Bridge - Windows Native C Helper Header
 */

#ifndef DP_HELPER_WINDOWS_H
#define DP_HELPER_WINDOWS_H

#ifdef __cplusplus
extern "C" {
#endif

#ifdef _WIN32
  #define DP_EXPORT __declspec(dllexport)
#else
  #define DP_EXPORT
#endif

typedef struct {
    char device_name[1024];
    char product_name[256];
    char vendor_name[256];
    char serial_num[256];
    int modality;
} DPHelperDeviceInfoWin;

DP_EXPORT int dp_helper_win_init(void);
DP_EXPORT void dp_helper_win_exit(void);
DP_EXPORT int dp_helper_win_open(const char* device_name, void** dev_handle);
DP_EXPORT int dp_helper_win_close(void* dev_handle);

#ifdef __cplusplus
}
#endif

#endif /* DP_HELPER_WINDOWS_H */
