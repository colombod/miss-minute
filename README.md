# Miss Minute

A voice assistant for the [**Waveshare ESP32-S3-Touch-LCD-1.85B · SKU 34554**](https://www.waveshare.com/esp32-s3-touch-lcd-1.85b.htm?sku=34554). Hold the clock face, release and speak. You can interrupt a spoken answer, ask a new question and pick up where you left off. The paired badge connects over Wi-Fi and works with the Mac switched off.

[Release 0.7.13](https://github.com/colombod/miss-minute/releases/tag/v0.7.13) · [Install and configure](docs/installation.md) · [Test results](docs/delivery.md) · [Source and hardware guide](docs/firmware.md)

In the 0.7.14-rc1 source build, the badge sleeps after five idle minutes. Tap to wake it. Wi-Fi Live keeps [checking the inbox while idle](docs/power.md).

<p align="center">
  <img src="preview/screen.png" width="300" alt="Miss Minute listening, with a Wi-Fi indicator and cream audio bars">
  <br>
  <em>Listening · 360 × 360 screen capture from the <a href="preview/render.cpp">firmware renderer</a></em>
</p>

![Idle, listening, thinking, speaking and offline faces](preview/expressions.png)

Standalone runs entirely through its own cloud gateway and Eve profile. To contact other agents, use [Miss Minute Constellation](https://github.com/colombod/miss-minute-constellation). The products use separate pairings, stores and spending limits.

## Try it on a paired badge

1. Say “Count from one to fifty, one number per second.”
2. While the badge is speaking, ask “Stop. What is two plus two?” Listen for “four”.
3. Say “Resume counting where you left off.” If the last complete number was six, the next one should be seven.

## How it listens while speaking

The badge compares the microphones with an electrical copy of its own speaker output. It can mute the current reply locally while the gateway checks for speech. If the pause was caused by echo, playback can continue from the last confirmed speaker write.

[Follow a question from microphone to answer](docs/voice-interruption.md) · [See the measured interruption trace](docs/voice-interruption.md#4-resume-at-the-next-number) · [How counting resumes](docs/paced-counting.md)

![Local voice detection, echo control and interruption confirmation](docs/voice-path.svg)

## How the parts fit together

```mermaid
flowchart LR
  Badge[Wi-Fi badge] <-->|Audio| Gateway[Standalone Vercel gateway]
  Gateway <-->|Live voice| Voice[OpenAI]
  Gateway <-->|Recent turns, inbox and budget| Session[Private gateway store]
  Gateway <-->|Signed profile requests| Eve[Standalone Eve]
  Eve <-->|Saved preferences| Profile[Private profile store]
```

| Explore | Where to start |
| --- | --- |
| Badge, display, touch, audio codecs and power | [Hardware and pins](docs/firmware.md) · [Board drivers](firmware/components/) · [Power and restart](docs/power.md) |
| Wi-Fi, speaker output and microphone processing | [Firmware](firmware/main/) · [Full-duplex design](docs/duplex.md) · [Voice and interruption guide](docs/voice-interruption.md) |
| Authentication, voice sessions and metering | [Gateway](backend/) · [Service architecture](docs/architecture.md) · [Usage and budget](docs/costs.md) |
| Saved preferences and recent conversations | [Eve](eve/) · [Service boundaries](docs/architecture.md) |
| Validation and earlier experiments | [Release evidence](qualification/results/) · [Lean contracts](contracts/) · [Interactive reports](contracts/evidence/README.md) · [Development history](qualification/Acceptance.md) |

## Controls and setup

Swipe the face and tap **Phone setup**. Scan the Wi-Fi QR, tap once and scan the setup page QR. Pick a 2.4 GHz network and keep the existing assistant pairing. The badge remembers up to six networks. Use **Save for later** for a hotspot you plan to turn on after setup. Tap a saved network to connect, change its password or forget it.

The small dark Wi-Fi icon at the top means the badge has an IP address. A slash means it is offline. Swipe and open **Debug** for the current network and **Test Vercel** for a silent connection check. The Mac can be off.

Hold the face until the cream bars appear below the mouth, then release and speak. Interrupt by talking over a reply or tapping while the badge is speaking. Tap while listening to close the microphone. Tap the top row of Settings to switch between live and one-turn modes.

**Try remembering a preference.** Say “Remember that I prefer brief answers.” Start another session and ask “How do I like my answers?”

Normal Live mode sends microphone-derived frames to the paired gateway while the session is active. The five timed microphone windows described in the [physical test](docs/delivery.md) belong to the diagnostic build. Model use incurs charges. [Inspect usage](docs/costs.md) before running paid tests.

## Build and verify

Start with the [installation guide](docs/installation.md) for the toolchain, credentials, paired device backup and app-only upgrade procedure. With the dependencies installed, these commands run the local checks and build the normal image without flashing a device.

```sh
sh qualification/verify-local.sh
sh scripts/build.sh
python3 -B qualification/resumed.py
```

The [0.7.13 delivery report](docs/delivery.md) distinguishes the recorded conversation, the hosted service checks and the installed firmware checks. The [USB voice bridge](docs/live.md) is optional.

## Identify the badge

Miss Minute targets the **Waveshare ESP32-S3-Touch-LCD-1.85B** with a 360 × 360 display, 8 MiB PSRAM and 16 MiB flash. Check the printed model before connecting a programmer. On macOS, use `ioreg -p IOService -w0 -l -r -c IOUSBHostDevice` to match the USB serial to the callout port. The generic USB name alone cannot identify the display.

Set the [private device binding](docs/prototype.md#pairing-and-local-tools) and [verify the backup](docs/firmware.md#before-writing-flash) before an app upgrade. Never select the first serial port automatically.
