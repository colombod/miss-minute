# Power, sleep and wake on the 1.85B

[Miss Minute Agent](../README.md) · [Firmware and wiring](firmware.md)

**Choose what must keep working while the screen is dark.** For a badge waiting for network messages, start with the backlight off and Wi-Fi associated. For a badge that only needs a scheduled check, investigate timer wake from deep sleep. For a badge sitting in a drawer, use PWR. The firmware choices here are design guidance. This unit has no measured power or wake results yet.

## Read the battery

Waveshare specifies a 3.7 V, 500 mAh cell for its factory profile. Check the actual cell and connector polarity. With USB disconnected, fit the supplied battery first, then connect Type-C. To replace it, disconnect USB before removing the battery. Keep the battery attached for factory RTC and battery tests. See [battery setup and interpretation][vendor] and the [factory app guide][factory].

| What the Battery app shows | How to interpret it |
| --- | --- |
| Positive current | Net current into the cell. The USB supply can also be powering the board. |
| Negative current | Net discharge. Compare unplugged readings under the same workload. |
| Near zero | Little net flow at the cell. USB may still be supplying significant power. |
| 100%, voltage or “present” on USB alone | Inconclusive. These readings can appear with an empty socket. Verify the cell physically. |
| Missing, stale or invalid value | Show unknown in the UI. Never convert a failed read into 0% or 100%. |
| Remaining, full and design capacity | Compare reported remaining charge with learned full capacity. Design capacity is a configured nominal value. |
| Temperature | The gauge measures its own die. It cannot establish cell temperature. |

The **BQ27220 monitors charge**. The factory Battery app provides neither charger control nor automatic low-charge shutdown. PWR operates separate hardware. The vendor describes a one-second press for power-on and a two-second hold for toggling power. BOOT is a separate active-low input. See [board controls][board].

**A gauge check can change the device.** In Waveshare’s [battery implementation][gauge], `bsp_battery_init()` compares the gauge configuration with the supplied cell profile and can program it. The example’s `bsp_init()` also calls it. A flash backup of the ESP32 excludes the gauge’s own configuration. For an unknown battery use a reviewed read-only register path, skip profile migration and avoid blanket initialization.

## Choose a firmware state

| Required behavior | Firmware approach | What survives and what to verify |
| --- | --- | --- |
| Display animation, play sound or listen continuously | Keep necessary peripherals active. Tune brightness, refresh rate and audio buffering. | Verify touch latency, audio continuity and peak current under simultaneous load. |
| Respond to a tap immediately | Save the user brightness, stop unnecessary redraws and turn off the backlight. Keep touch serviced. | Same app and RAM. A dark LCD can still draw power through the panel, CPU and peripherals. |
| Receive Wi-Fi messages while idle | Start with station modem sleep. Add driver-managed automatic light sleep if latency permits. | Keep association. Measure message delivery across idle intervals with the real access point. |
| Pause offline and resume in place | Stop radio services, arm wake and call `esp_light_sleep_start()`. Check its return code before assuming sleep occurred. | RAM and execution context survive. Resume after the call, restore devices and restart needed services. |
| Check periodically from battery | Save minimal state, arm a timer and enter `esp_deep_sleep_start()`. | Wake runs startup again. Recreate tasks, drivers, display, time and connections. Ordinary RAM is lost. |
| Switch the board off | Finish writes before using PWR. | Power restoration depends on the board circuit. An unpowered S3 cannot wake itself by timer or GPIO. |

### Make connected idle work

Use `esp_wifi_set_ps(WIFI_PS_MIN_MODEM)` for the station and check the result. The access point’s DTIM interval affects receive latency. Explicit light sleep and deep sleep interrupt radio sessions. A device in deep sleep cannot receive a live network command or stream microphone samples.

For automatic light sleep with ESP-IDF 5.5.4 enable `CONFIG_PM_ENABLE` and `CONFIG_FREERTOS_USE_TICKLESS_IDLE`. Supply supported clock limits and `light_sleep_enable = true` to `esp_pm_configure()` and check for errors. Block idle tasks on events. Inspect periodic LVGL callbacks, I²S and driver locks with `esp_pm_dump_locks(stdout)` if current stays high. Keep timing locks bounded to the transfer that needs them.

See Espressif’s [power management][pm], [Wi-Fi driver][wifi] and [sleep modes][sleep].

### Wake on a tap

The CST816S is an **external I²C controller**. Its interrupt reaches **GPIO4**. ESP32 capacitive-pad wake APIs serve electrodes attached directly to the chip. For this screen the signal to investigate is the external interrupt.

1. Establish timer-only wake first. For example, `esp_sleep_enable_timer_wakeup(5ULL * 1000000)` requests five seconds. Check for success before sleeping. Keep the timer as a fallback during tap trials.
2. Verify that the controller and its pull supply stay powered. Measure the resting level, active polarity and pulse duration on GPIO4 in the intended controller mode. Clear pending events and wait for release before sleeping.
3. For light sleep, test level wake with `gpio_wakeup_enable()` and `esp_sleep_enable_gpio_wakeup()` where supported. For deep sleep, GPIO4 is RTC-capable. Test EXT0 or `esp_sleep_enable_ext1_wakeup_io()` using the measured level. A brief pulse can be missed. A stuck active level can cause an immediate wake loop.
4. On return, capture `esp_sleep_get_wakeup_cause()` and the EXT1 mask when applicable. Restore digital pad routing and release holds as needed, then restore touch. Distinguish timer fallback from a genuine GPIO wake.
5. For Miss Minute, consider using the first tap only to light the display. Wait for release before accepting a new action. Repeat at the center and rim and check for accidental button activation.

The PCF85063 interrupt on GPIO6 is another candidate for a scheduled alarm if powered and configured. The S3 timer works independently. Test the alarm signal and clear its flag before rearming. The published pin table gives no dedicated motion IRQ for the QMI8658. Treat tilt-to-wake as unverified. A running app can poll the IMU.

### Enter and leave sleep cleanly

Finish storage writes, release card users, drain display DMA and pause rendering. Cache brightness before setting it to zero. Stop audio workers, mute playback and verify that the amplifier on GPIO9 is quiet. Stop unneeded sensors and radios while keeping the selected wake device alive. Check the actual levels of backlight GPIO5 and amplifier GPIO9 in sleep. Software state alone cannot establish their physical output.

Commit settings that must survive power removal. Keep only small validated resume data in retained RTC memory. On wake, log reset reason, wake source and a boot identifier. Restore buses and devices in dependency order. Render a complete first frame before raising brightness. On light-sleep rejection, unwind the same preparation so the app remains usable.

**USB can change the experiment.** Deep sleep disconnects native USB Serial/JTAG. Light sleep can leave the host unable to resume the port. `CONFIG_USJ_NO_AUTO_LS_ON_CONNECTION` can prevent automatic light sleep while USB is connected. Recheck [USB identity](../README.md#identify-the-badge) after reconnecting. Use battery-side measurements and on-device wake evidence for untethered behavior. See [Espressif’s USB notes][usb].

## Measure runtime

Measure the whole badge on battery under a repeatable workload. Include boot, reconnect, idle, touch, animation and audio bursts. Record the firmware revision, battery, brightness, radio state, sample duration, mean and peak current, wake cause, tap-to-first-frame delay and missed actions. A once-per-second gauge display can miss brief peaks. Use a power analyzer for transients.

**Illustrative calculation only.** At 100 mA for 6 minutes and 10 mA for 54 minutes each hour, the time-weighted average is 19 mA. With 400 mAh usable, the estimate is 400 ÷ 19 ≈ 21 hours. These are invented inputs for the formula. Replace both current and usable capacity with measurements before making a runtime claim.

Compare runs changing one variable at a time. Start with fixed brightness and radios off, then repeat with the backlight off, Wi-Fi associated, audio active and each sleep mode. Compare total charge for one complete use cycle, including reconnection. Verify the UI, speaker and network after wake as well as current during sleep.

[vendor]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/ESP-IDF
[factory]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/Instructions-For-Use
[board]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B
[gauge]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/05_bq27220/components/esp32_s3_touch_lcd_1_85B/bsp_board.cpp
[pm]: https://docs.espressif.com/projects/esp-idf/en/v5.5.4/esp32s3/api-reference/system/power_management.html
[sleep]: https://docs.espressif.com/projects/esp-idf/en/v5.5.4/esp32s3/api-reference/system/sleep_modes.html
[usb]: https://docs.espressif.com/projects/esp-idf/en/v5.5.4/esp32s3/api-guides/usb-serial-jtag-console.html
[wifi]: https://docs.espressif.com/projects/esp-idf/en/v5.5.4/esp32s3/api-guides/wifi.html
