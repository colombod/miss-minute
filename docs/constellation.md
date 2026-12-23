# Upgrading to cloud-only standalone

The 0.7.13 release included an optional private Wrath bridge. The current standalone gateway supports voice, task lists, reviews and Eve profile memory. Use [Miss Minute Constellation](https://github.com/colombod/miss-minute-constellation) for private agents and Observatory.

Keep the standalone gateway and Eve domains, badge issuer, signing material, private stores and budget ledger. Finish any in-flight jobs before changing releases. Remove the private network and directory settings from standalone and deploy the [cloud-only services](installation.md#configure-services). Check that the old worker, tunnel and status endpoints return 404, and verify profile recall after promotion. Retire the legacy shared listener only after the Constellation worker is ready. Preserve old records for recovery without importing them into a different product.

Previously saved badge settings select the product. Switching products requires the destination gateway and its matching pairing. No automatic forwarding or memory transfer occurs.
