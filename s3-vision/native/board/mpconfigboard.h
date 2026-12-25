#define MICROPY_HW_BOARD_NAME "S3 Vision P6 N16R8"
#include "boards/ESP32_GENERIC_S3/mpconfigboard.h"

// mp_init() preserves port-defined root slots across soft reboots.
// A new VM must never use pointers from the previous MicroPython heap.
#define MICROPY_PORT_INIT_FUNC do { MP_STATE_VM(s3_sensor_state) = NULL; } while (0)

// Buffer several USB packets so CDC can refill while Python is running.
#define CFG_TUD_CDC_TX_BUFSIZE 4096
