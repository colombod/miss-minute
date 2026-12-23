# Power and restart

[Miss Minute](../README.md) · [Firmware and wiring](firmware.md) · [Using the badge](installation.md#start-and-use)

## Sleep and inbox delivery

Firmware 0.7.14-rc1 puts the ESP32-S3 into deep sleep after about five minutes of inactivity. Calls, setup, playback, active requests and unacknowledged deliveries can keep it awake. A check due in the next few seconds can also delay sleep.

Tap the screen to wake the badge. Wait for the face and the Wi-Fi indicator, then hold and release as usual to talk. The wake tap does not start recording. This feature requires the new firmware. The 0.7.13 release keeps its original power behavior.

In **Wi-Fi Live**, a timer wakes the badge with the screen dark. It reconnects and checks the paired inbox, aiming for one check about every 45 seconds. A complete playable item lights the display and starts playback. The badge acknowledges it after successful playback. An empty check lets the badge sleep again. Push to talk does not check the Wi-Fi inbox.

[Deep sleep disconnects Wi-Fi](https://docs.espressif.com/projects/esp-idf/en/v5.5.4/esp32s3/api-reference/system/sleep_modes.html). Reconnection, poor coverage and server delays can extend delivery time. USB can disappear during sleep. Wake the badge before using the USB tools. Switching off power stops both wake paths.

## Turn the badge off and on

Finish the voice session before powering down. Wait for any settings change or firmware update to finish. The [1.85B board guide][board] describes a two-second hold on PWR to toggle power and a one-second press to turn it on. To restart, switch the badge off and then on. BOOT selects a startup mode and is separate from PWR.

After startup, wait for the Wi-Fi icon. Open **Debug → Test Vercel** for a silent connection check. The badge must be powered and online to receive speech.

These timings come from the board guide. The recorded [restart tests](delivery.md) used USB control. They do not establish PWR behavior under every USB and battery combination.

## Read the battery

The BQ27220 reports the battery state. A USB-powered board can report voltage or a charge percentage with no cell attached. A missing reading does not establish that the battery is empty. Battery runtime has not been measured for this build.

For firmware changes, review the [gauge driver][gauge] before initializing the battery monitor. It can write a cell profile, which an ESP32 flash backup cannot restore.

[board]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B
[gauge]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/05_bq27220/components/esp32_s3_touch_lcd_1_85B/bsp_board.cpp
