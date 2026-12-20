# Miss Minute firmware and wiring

Target board · [Waveshare ESP32-S3-Touch-LCD-1.85B, SKU 34554](https://www.waveshare.com/esp32-s3-touch-lcd-1.85b.htm?sku=34554)

[Miss Minute](../README.md) · [How speech interrupts playback](voice-interruption.md) · [Power and wake](power.md)

Use the **1.85B** board support package (BSP) for this badge. The similarly named 1.85, 1.85C, AMOLED and rotary knob boards have different wiring. The [Waveshare overview][board] and the [pinned BSP header][header] identify the connections below.

## Build Miss Minute

Follow the [installation guide](installation.md) and run `sh scripts/build.sh` from the repository root. This builds the app without accessing USB. The [badge application](../firmware/main/main.cpp) owns the screen and voice controls. The [audio loop](../firmware/main/duplex.inc) coordinates microphone capture, echo control and speaker output. Retest both microphones and the speaker after changing codec settings.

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

Miss Minute renders its [clock face](../firmware/main/) with LVGL. Update widgets under the display lock. Release it before calling `bsp_display_show()`, which takes its own lock. Keep network and storage waits outside the lock so they cannot stall touch feedback.

- A 360 × 360 RGB565 frame costs 259,200 bytes. Two 16-row buffers cost 23,040 bytes together. Check the largest DMA-capable free block under audio and Wi-Fi load. Free PSRAM alone does not establish that DMA buffers fit.
- Keep controls within the circle. A centered 240 × 240 square fits with margin. Test taps at 12, 3, 6 and 9 o’clock after rotation and confirm that the first tap after waking behaves as designed.

## Before writing flash

1. Recheck [the badge serial and current port](../README.md#identify-the-badge). Stop if they do not agree. Check for an existing port owner with `lsof`. Select the verified port explicitly.
2. Record the current image version, flash size, partition layout and security state using an explicitly targeted inspection. A bootloader probe can reset the badge. Keep it separate from passive USB discovery.
3. Before replacing firmware, preserve the complete original flash privately, including bootloader, partitions, settings, artwork and models. For a confirmed 16 MiB chip expect 16,777,216 bytes. Compare two independent reads by size and SHA-256. Stop on mismatch or restricted reads. Check restore compatibility with security settings. A matching pair alone does not prove a restore will boot.
4. Keep credentials, backups and identifiers out of published artifacts. Back up the card separately. The ESP flash image excludes the card and gauge. Review every destination offset against the original partition map, especially `assets` and NVS.
5. Use the [app-only upgrade and rollback procedure](installation.md#device-and-rollback). The verified application starts at `0x20000` on this layout. Check display, touch, volume, Wi-Fi, pairing and audio after reboot.

If USB does not appear, check the cable and port owner. To enter ROM download mode deliberately, hold BOOT during power-on. Release BOOT and restart normally after servicing the badge.

[board]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B
[header]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/01_lvgl_demo/components/esp32_s3_touch_lcd_1_85B/include/bsp/esp32_s3_touch_lcd_1_85B.h
[dac]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/Arduino-V3.2.0/examples/03_audio_out_no_tf/es8311.h
[adc]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/Arduino-V3.2.0/examples/06_esp_sr/06_esp_sr.ino
