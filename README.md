# Miss Minute

A voice assistant for the **Waveshare ESP32-S3-Touch-LCD-1.85B**. Hold the clock face, release and speak. You can interrupt a spoken answer, ask a new question and pick up where you left off. The paired badge connects over Wi-Fi and works with the Mac switched off.

[Release 0.7.13](https://github.com/colombod/miss-minute/releases/tag/v0.7.13) · [Install and configure](docs/installation.md) · [Test results](docs/delivery.md) · [Source and hardware guide](docs/firmware.md)

![Clock face states](preview/expressions.png)

## Constellation review build

[Connect Miss Minute to Observatory](constellation/README.md) · [Review the test evidence](docs/constellation-results.md)

This branch adds an Eve-backed Constellation Instance, named handoffs and spoken incoming questions. The 0.7.13 release instructions below describe the existing installation. Incoming events and automatic listening require separate opt-in.

## Try it on a paired badge

1. Say “Count from one to fifty, one number per second.”
2. While the badge is speaking, ask “Stop. What is two plus two?” Listen for “four”.
3. Say “Resume counting where you left off.” If the last complete number was six, the next one should be seven.

## How it listens while speaking

The badge compares the microphones with an electrical copy of its own speaker output. It can mute the current reply locally while the gateway checks for speech. If the pause was caused by echo, playback can continue from the last confirmed speaker write.

[Follow a question from microphone to answer](docs/voice-interruption.md) · [See the measured interruption trace](docs/voice-interruption.md#4-resume-at-the-next-number) · [How counting resumes](docs/paced-counting.md)

![Local voice detection, echo control and interruption confirmation](docs/voice-path.svg)

## How the parts fit together

![Badge, gateway, OpenAI, profile storage and optional Wrath worker](docs/architecture.svg)

| Explore | Where to start |
| --- | --- |
| Badge, display, touch, audio codecs and power | [Hardware and pins](docs/firmware.md) · [Board drivers](firmware/components/) · [Power and wake](docs/power.md) |
| Wi-Fi, speaker output and microphone processing | [Firmware](firmware/main/) · [Full-duplex design](docs/duplex.md) · [Voice and interruption guide](docs/voice-interruption.md) |
| Authentication, voice sessions and metering | [Gateway](backend/) · [Service architecture](docs/architecture.md) · [Usage and budget](docs/costs.md) |
| Saved preferences and delegated work | [Eve](eve/) · [Wrath and its worker](docs/constellation.md) · [Service boundaries](docs/handoff.md) |
| Validation and earlier experiments | [Release evidence](qualification/results/) · [Lean contracts](contracts/) · [Interactive reports](contracts/evidence/README.md) · [Development history](qualification/Acceptance.md) |

## Controls and setup

Swipe the face and tap **Phone setup**. Scan the Wi-Fi QR, tap once and scan the setup page QR. Pick a 2.4 GHz network and keep the existing assistant pairing. The badge remembers up to six networks. Use **Save for later** for a hotspot you plan to turn on after setup. Tap a saved network to connect, change its password or forget it.

The small dark Wi-Fi icon at the top means the badge has an IP address. A slash means it is offline. Swipe and open **Debug** for the current network and **Test Vercel** for a silent connection check. The Mac can be off.

Hold the face until the cream bars appear below the mouth, then release and speak. Interrupt by talking over a reply or tapping while the badge is speaking. Tap while listening to close the microphone. Tap the top row of Settings to switch between live and one-turn modes.

**Try a handoff.** Say “Ask my agent to reply with clock ready.” Check the readback, then say “Confirm send.” Ask “Agent status” for the answer. Only Wrath is connected. Say “Who can I hand off to?” to hear the commands. The [home worker](docs/constellation.md) must be running for delivery.

Normal Live mode sends microphone-derived frames to the paired gateway while the session is active. The five timed microphone windows described in the [physical test](docs/delivery.md) belong to the diagnostic build. Model use incurs charges. [Inspect usage](docs/costs.md) before running paid tests.

## Build and verify

Start with the [installation guide](docs/installation.md) for the toolchain, credentials, paired device backup and app-only upgrade procedure. With the dependencies installed, these commands run the local checks and build the normal image without flashing a device.

```sh
sh qualification/verify-local.sh
sh scripts/build.sh
python3 -B qualification/resumed.py
```

The [0.7.13 delivery report](docs/delivery.md) distinguishes the recorded conversation, the hosted service checks and the installed firmware checks. The [USB voice bridge](docs/live.md) is optional.

## Hardware reference

This project uses the **Waveshare ESP32-S3-Touch-LCD-1.85B** round badge. The ESP32-S3R8 has two CPU cores, 8 MiB of PSRAM and 16 MiB of external flash. The round 360 × 360 LCD has its own backlight. Touch, motion, dual microphones, a speaker connection, a clock, a battery gauge and microSD give us ways to interact with it without adding a dial.

| I want to… | Start here |
| --- | --- |
| Check the board without changing firmware | [Identify the badge](#identify-the-badge) and [try the factory apps](#try-the-factory-apps) |
| Run on battery, dim the display or wake on touch | [Power, sleep and wake](docs/power.md) |
| Build an app, find a GPIO or call a driver | [Programming guide and pin map](docs/firmware.md) |
| Preserve the current firmware before a change | [Backup and recovery](docs/firmware.md#before-writing-flash) |

## Identify the badge

Use `ioreg -p IOService -w0 -l -r -c IOUSBHostDevice` to match the USB serial and `IOCalloutDevice` on macOS. Check the physical model separately. The generic USB name alone cannot identify the display. Set the verified values in the private device binding described in the [prototype guide](docs/prototype.md). Never select the first serial port automatically.

The original flash identifies the factory app as `01_factory` and contains a separate `xiaozhi` app. Battery, speaker, card, visible output, physical touch, sensors and sleep behavior require bench verification. The instructions below describe [Waveshare’s factory image dated 2026-11-09][factory]. Earlier images can differ.

## Try the factory apps

With power available, press **PWR** for about one second to turn on. A two-second hold toggles power. Leave **BOOT** released during startup for normal operation. Swipe horizontally between desktop pages and tap an icon. Most apps return via the back arrow or a swipe up from the bottom center.

**First check → Settings → Device info.** Record the firmware version, ESP-IDF version, memory sizes and displayed MAC. If the desktop differs, identify that firmware before relying on these gestures. No new firmware is needed for the following checks on the documented image.

| Factory app | What to do and what to look for |
| --- | --- |
| Settings | Try brightness and volume. Check card capacity or device information. Wi-Fi scan only lists networks. |
| Display Test | Watch red, green, blue, yellow and white fill the circle. Look for lines or flicker within a color. Double-tap one spot or press BOOT to exit. |
| Touch Test | Draw a circle near the rim, then cross the center vertically and horizontally. Look for gaps or displaced strokes. |
| Button Test | Release BOOT, then press and release once. Expect one count and PASS. PWR operates the power circuit. |
| Battery | With the supplied battery fitted, compare current with and without USB. See [battery interpretation](docs/power.md#read-the-battery). |
| Sensor | With the battery connected, check that the hardware clock advances. Tilt and rotate to exercise acceleration and angular velocity. |
| Watch | Tap to switch clock views. Watch uses system time. Sensor reads the hardware clock. Factory network sync writes UTC+8 time to that clock. |
| Mic Test | Speak and watch both meters. Record up to five seconds, then listen to MIC1 and MIC2 separately through a connected speaker. The clip lives in RAM and disappears when the app closes. |
| Badge | Store up to six static images in internal flash. Swipe between images, tap for controls. See [phone transfer](#phone-transfer-and-wi-fi). |
| Photos | Swipe between JPEGs in `/photo`. A 360 × 360 image avoids unnecessary cropping. Keep each file at or below 1 MB. |
| Music | Play MP3s from `/music` through the speaker. Leaving the app stops playback. |
| Video | Choose an MJPEG AVI from `/video`, up to 360 × 360. Factory playback is silent. Tap the video to stop. |
| Weather | Refresh while online. The factory location is Shenzhen. |
| AIChats | Requires network, activation and speaker. Tap Talk and Stop for a voice session. This sends audio to a server. Use Mic Test for a local check. |
| Gravity | Start flat and still for calibration, then tilt to move. BOOT recalibrates. |
| 2048 | Swipe in four directions to merge tiles. |
| Lucky Wheel | Choose 2–18 options and tap the center to spin. The option count resets on reboot. |

For media, prepare a FAT32 microSD (TF) card with the directories above and insert it before power-on. Finish transfers and power down before removing it. Close Music, Mic Test or AIChats before switching audio apps because they share the audio hardware.

## Phone transfer and Wi-Fi

1. On the badge, open **Settings → Connect Wi-Fi**. Use the phone to join the hotspot shown on the badge. Stay connected through the phone’s offline warning. The Mac can stay on its current network.
2. Open the device page on the phone at `http://192.168.4.1` if it does not appear automatically. Select **Transfer Images** for local badge artwork or **Wi-Fi Setup** to save a 2.4 GHz network.
3. For an image, pick an empty slot, crop a JPEG, PNG or WebP to the round preview, then upload. The browser produces a static JPEG limited to 256 KB. Reusing an occupied slot replaces that picture. No card or Internet access is needed.
4. Finish editing with **Done** on the phone before scanning for Wi-Fi. On the home page choose **Disconnect & close hotspot** when finished. Leaving the Badge app alone can leave the phone session active.

Source guides cover [hardware and controls][hardware], [factory apps and transfer][factory] and [firmware examples][idf].

[hardware]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B
[factory]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/Instructions-For-Use
[idf]: https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B/ESP-IDF
