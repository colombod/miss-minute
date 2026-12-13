# Miss Minute badge firmware

Run `scripts/build.sh` from the project root for the ESP-IDF 5.5.4 build. The original Waveshare board components are distributed under the included license. The application and face are in `main/`. See [the prototype guide](../docs/prototype.md) for the relay, original flash layout and restoration process.

**Do not run the generic IDF flash command on this badge.** Its installed factory partition starts at `0x20000`. The build’s example partition layout differs. Only the app image is used.
