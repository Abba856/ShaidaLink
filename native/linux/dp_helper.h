/**
 * DigitalPersona Bridge - Linux Native C Helper Header
 * Optional C helper layer wrapping official HID DigitalPersona C SDK headers (dpfpdd.h, dpfj.h).
 */

#ifndef DP_HELPER_LINUX_H
#define DP_HELPER_LINUX_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    char device_name[1024];
    char product_name[256];
    char vendor_name[256];
    char serial_num[256];
    int modality;
} DPHelperDeviceInfo;

typedef struct {
    int success;
    int quality;
    unsigned int score;
    unsigned int width;
    unsigned int height;
    unsigned int dpi;
    unsigned int image_size;
} DPHelperCaptureResult;

int dp_helper_init(void);
void dp_helper_exit(void);
int dp_helper_query_devices(DPHelperDeviceInfo* devices, unsigned int max_devices, unsigned int* device_count);
int dp_helper_open(const char* device_name, void** dev_handle);
int dp_helper_close(void* dev_handle);
int dp_helper_capture(void* dev_handle, unsigned int timeout_ms, DPHelperCaptureResult* result, unsigned char* img_buffer, unsigned int max_buffer);
int dp_helper_extract_fmd(const unsigned char* img_data, unsigned int img_size, unsigned int width, unsigned int height, unsigned int dpi, unsigned char* fmd_buffer, unsigned int* fmd_size);
int dp_helper_compare(const unsigned char* fmd1, unsigned int fmd1_size, const unsigned char* fmd2, unsigned int fmd2_size, unsigned int* score);

#ifdef __cplusplus
}
#endif

#endif /* DP_HELPER_LINUX_H */
