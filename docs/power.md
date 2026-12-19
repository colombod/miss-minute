# Power and restart

[Miss Minute](../README.md) · [Firmware and wiring](firmware.md) · [Using the badge](installation.md#start-and-use)

## Turn the badge off and on

Finish the voice session before powering down. Wait for any settings change or firmware update to finish. The [1.85B board guide][board] describes a two-second hold on PWR to toggle power and a one-second press to turn it on. To restart, switch the badge off and then on. BOOT selects a startup mode and is separate from PWR.

After startup, wait for the Wi-Fi icon. Open **Debug → Test Vercel** for a silent connection check. If a handoff was in flight, ask for its status before sending it again. The badge must be powered and online to receive speech. Pending events are subject to [the delivery and expiry rules](../constellation/README.md).

These timings come from the board guide. The recorded [restart tests](delivery.md) used USB control. They do not establish PWR behavior under every USB and battery combination.

## Read the battery

The BQ27220 reports the battery state. A USB-powered board can report voltage or a charge percentage with no cell attached. A missing reading does not establish that the battery is empty. Battery runtime has not been measured for this build.

For firmware changes, review the [gauge driver][gauge] before initializing the battery monitor. It can write a cell profile, which an ESP32 flash backup cannot restore.

[board]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B
[gauge]: https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/esp-idf/05_bq27220/components/esp32_s3_touch_lcd_1_85B/bsp_board.cpp
