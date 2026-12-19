# Programming the Waveshare ESP32-S3-Touch-LCD-1.85B

[Miss Minute](../README.md) · [How speech interrupts playback](voice-interruption.md) · [Power and wake](power.md)

Use the **1.85B** board support package (BSP) for this badge. The similarly named 1.85, 1.85C, AMOLED and rotary knob boards have different wiring. The [Waveshare overview][board] and the [pinned BSP header][header] identify the connections below.

## Start a build without touching USB

For the existing Miss Minute firmware, follow the [release build and app-only installation guide](installation.md). The starter instructions below are for a fresh, empty project.

The local [1.85B skill][skill] and [ESP32-S3 fundamentals][core] are in the `esp32-skills` checkout. The board starter pins Waveshare revision `5a98b8da1948340c07032a408ac0d93c47ca558f`. It copies the LVGL example, components, license and dependency lock into a **new** directory. Run from the Miss Minute Agent root with Python 3, Git, network access and ESP-IDF **5.5.4** activated.

```sh
skill_root="$HOME/workspaces/esp-32-devices/esp32-skills/skills"
badge_skill="$skill_root/waveshare-esp32-s3-touch-lcd-1-85b"
idf.py --version
python3 "$badge_skill/scripts/start_project.py" "$PWD/firmware" &&
  cd firmware && idf.py build
```

If the directory already exists, inspect it and build from there. The starter uses absolute paths for two local dependencies. Check those paths if the project moves. The first build resolves managed components. The skill flags a yanked `esp_codec_dev` version in the lock, so inspect resolution failures before changing versions. Retest both microphones and speaker after any codec change. These commands create and build a project only. This guide was prepared without building or installing firmware.

| Route | Reference configuration |
| --- | --- |
| [Native ESP-IDF][idf] | Target `esp32s3`, ESP-IDF 5.5.4, LVGL 9.5.0, flash 16 MiB, octal PSRAM at 80 MHz. Check the generated partition table. The display starter has a single app partition. OTA rollback needs a different layout. |
| [Arduino][arduino] | ESP32S3 Dev Module, Arduino-ESP32 3.2.0, 16 MB flash, OPI PSRAM. Use the vendor package’s LVGL 8.4.0, configuration and sketch-local drivers together. |

## Board map

Numbers below are ESP32-S3 GPIO numbers. Addresses are **seven-bit** for raw I²C operations. The board uses one shared I²C bus on SDA 11 and SCL 10. The BSP selects I²C controller 1 at 400 kHz. Share its handle with additional clients and check address conflicts at the external header.

| Function | Interface and connections |
| --- | --- |
| 360 × 360 ST77916 LCD | SPI2 in QSPI mode. Clock 40, CS 21, data 0–3 in order 46, 45, 42, 41. Reset 3, PWM backlight 5. |
| CST816S touch | I²C `0x15`, reset 1, IRQ 4. Read coordinates through the touch driver. |
| BOOT and PWR | BOOT on 0, active low, sampled during startup. PWR drives the power circuit. |
| QMI8658 | I²C `0x6B`, accelerometer and gyroscope. |
| PCF85063 | I²C `0x51`, RTC interrupt 6. |
| BQ27220 | I²C `0x55`, battery fuel gauge. |
| ES8311 and ES7210 | Playback `0x18`, microphone capture `0x40`. Shared I²S MCLK 2, BCLK 48, LRCK 38, MCU output 47, input 39. Amplifier enable 9. |
| TF / microSD | Four-bit SDMMC, clock 15, command 14, data 0–3 in order 16, 17, 12, 13. |
| USB-C and UART0 | Native USB D− 19, D+ 20. Reserve both for USB. Separate UART header TX 43, RX 44. |

**Address discrepancy.** The product table lists `0x30` and `0x80` for the audio chips. Those are shifted values. Waveshare’s [ES8311 header][dac] and [ES7210 example][adc] use `0x18` and `0x40` for seven-bit access. When using the codec library, keep its own constants and address conversion.

## Display and touch

Follow the [example entry point][main] and [BSP implementation][bsp]. Keep panel identification at low clock speed and the matching initialization sequence. In `main/main.cpp`, the first frame follows this pattern inside `app_main()` with the starter headers.

```cpp
ESP_ERROR_CHECK(bsp_display_start() ? ESP_OK : ESP_FAIL);
if (!bsp_display_lock(UINT32_MAX)) return;
lv_obj_t *label = lv_label_create(lv_screen_active());
lv_label_set_text(label, "Miss Minute Agent");
lv_obj_center(label);
bsp_display_unlock();
ESP_ERROR_CHECK(bsp_display_show());
```

`bsp_display_show()` takes its own lock, refreshes the screen and drains the last transfer before releasing the backlight. Calling it while holding the widget lock can break startup. For later UI updates from another task, use the display lock and keep network or storage waits outside it.

- Set brightness with `bsp_display_brightness_set(0…100)`. Store the chosen value before calling `bsp_display_backlight_off()`. The off call sets brightness to zero and `bsp_display_backlight_on()` restores the configured default. To restore the user's setting, pass the saved value explicitly.
- A 360 × 360 RGB565 frame costs 259,200 bytes. Two 16-row buffers cost 23,040 bytes together. Check the largest DMA-capable free block under audio and Wi-Fi load. Free PSRAM alone does not establish that DMA buffers fit.
- Keep controls within the circle. A centered 240 × 240 square fits with margin. Test taps at 12, 3, 6 and 9 o’clock after rotation and confirm that the first tap after waking behaves as designed.

## Peripheral recipes

The [six vendor projects][examples] each carry their own components. Check their local headers before moving code. Examples 03–05 report through serial and can leave the display dark. Consult [the vendor test procedures][idf] for the expected output.

| Example | Calls or workflow | Evidence of operation and side effects |
| --- | --- | --- |
| `01_lvgl_demo` | Start display, lock, create widgets, unlock, show. | Two taps should increment the counter twice. Move the slider from 10% to 100% and check actual light output. |
| `02_sd_card` | Acquire with `bsp_sdcard_acquire()`, close files, release and unmount. | Each run overwrites `/test.txt` on the card. Use a disposable FAT32 test card. Confirm byte comparison and unmount separately. |
| `03_qmi8658` | `bsp_imu_init()` then `bsp_imu_get_data()`. | Check gravity at rest, changing axes when tilted and a gyro response during rotation. Determine axis signs in the final enclosure. |
| `04_pcf85063` | `bsp_rtc_init()` and `bsp_rtc_get_datetime()`. | Leave `SET_TIME_ON_BOOT` false. Initialization may still set an invalid or stopped clock. Compare successive readings and verify continuity across restart with RTC power maintained. |
| `05_bq27220` | `bsp_battery_init()` then `bsp_battery_get_data()`. | Initialization may rewrite the gauge profile. Read the [battery precautions](power.md#read-the-battery) first. Check current direction with an actual cell. |
| `06_mic_test` | Record both channels locally and play each separately. | Verify two changing meters and two intelligible playbacks. Check for clicks at start and stop. A passing local test leaves echo cancellation and network voice untested. |

Use `bsp_i2c_init()` and `bsp_i2c_get_handle()` for shared I²C. Read BOOT with `bsp_user_button_init()` and `bsp_button_get_pressed()` after the initial release. For audio, coordinate the speaker and microphone codec handles under one owner. Stop workers before `bsp_audio_deinit()`. The special four-slot voice capture uses a playback reference. Keep that mapping separate from ordinary stereo recording.

## Before writing flash

1. Recheck [the badge serial and current port](../README.md#identify-the-badge). Stop if they do not agree. Check for an existing port owner with `lsof`. Avoid port auto-selection with the dials attached.
2. Record the current image version, flash size, partition layout and security state using an explicitly targeted inspection. A bootloader probe can reset the badge. Keep it separate from passive USB discovery.
3. Before replacing firmware, preserve the complete original flash privately, including bootloader, partitions, settings, artwork and models. For a confirmed 16 MiB chip expect 16,777,216 bytes. Compare two independent reads by size and SHA-256. Stop on mismatch or restricted reads. Check restore compatibility with security settings. A matching pair alone does not prove a restore will boot.
4. Keep credentials, backups and identifiers out of published artifacts. Back up the card separately. The ESP flash image excludes the card and gauge. Review every destination offset against the original partition map, especially `assets` and NVS.
5. On this badge the factory slot starts at `0x20000`. The prototype uses an app-only installer, since the IDF example’s default full-flash offsets differ. After boot, record the running version, partition and reset reason. Verify display, touch, settings retention and any audio or wake features used by the app on the actual badge.

If normal USB enumeration fails, first rule out sleep and an occupied port. For intentional ROM download mode, hold BOOT during power-on and release it once connected. Start again with BOOT released for normal execution. The [vendor factory image][factory] can restore the factory application suite. Personal network settings and artwork require the original backup.

[skill]: https://github.com/colombod/esp32-skills/tree/c359422cb8d497438fefd5d83e5082427fcb557a/skills/waveshare-esp32-s3-touch-lcd-1-85b
[core]: https://github.com/colombod/esp32-skills/tree/c359422cb8d497438fefd5d83e5082427fcb557a/skills/esp32-s3-fundamentals
[board]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B
[idf]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/ESP-IDF
[arduino]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/Arduino
[factory]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/Instructions-For-Use
[examples]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/tree/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf
[header]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/01_lvgl_demo/components/esp32_s3_touch_lcd_1_85B/include/bsp/esp32_s3_touch_lcd_1_85B.h
[main]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/01_lvgl_demo/main/main.cpp
[bsp]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/01_lvgl_demo/components/esp32_s3_touch_lcd_1_85B/esp32_s3_touch_lcd_1_85B.cpp
[dac]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/Arduino-V3.2.0/examples/03_audio_out_no_tf/es8311.h
[adc]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/Arduino-V3.2.0/examples/06_esp_sr/06_esp_sr.ino
