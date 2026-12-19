"""Replacement for the five-prompt call.py, invoked by the sealed physical wrapper."""
import json
from pathlib import Path
import sys
import tempfile
import time

from launch import Meter, need, verify, b
from transport import capture, stage, checked_ping


def main():
    verify()
    need(__debug__ and sys.argv[1:] in ([], ['--once']), 'arguments')
    sys.path.insert(0, 'scripts')
    from gate_c import wav
    import numpy as np
    with tempfile.TemporaryDirectory() as tmp:
        paths = [str(wav(Path(tmp)/f'{k}.wav', np.fromfile(b/f'ask{k}.pcm','<i2'))[1])
                 for k in (2, 5)]
        if not sys.argv[1:]:
            # Exercise the actual constructor before any write to flash. A seal
            # alone cannot tell whether an input was left off the packing list.
            from anchor import Player
            meter = Meter()
            need([len(x) for x in meter.runner.sources] == [900, 900], 'reference length')
            with Player(b, paths):
                print('References loaded, both prompts prepared', flush=True)
            return
        need((b/'reserved').exists() and not (b/'started').exists(), 'one shot')
        from anchor import Player
        from duplex_lab import ping, open_badge
        from gate_a import volume
        with Player(b, paths) as player, open_badge() as wire:
            boot = ping(wire)
            for _ in range(15):
                wire.write(b'PNET\n')
                if b'MMA1 NET 1 1 1' in wire.read(4096):
                    break
                time.sleep(1)
            else:
                raise RuntimeError('No paired Wi-Fi')
            need(volume(wire) == 80, 'meter volume')
            stage(wire, boot, (b/'host.private').read_bytes(), (b/'auth.private').read_bytes(), checked_ping)
            bounds = capture(wire, player, boot, b/'started')
            need(ping(wire) == boot, 'post-capture reboot')
            with (b/'bounds.json').open('x') as out:
                json.dump({'upperMs':bounds},out)
            print('Observed upper bounds',bounds,flush=True)


if __name__ == '__main__':
    main()
