"""One PONCE transaction. Never opens a device or chooses an endpoint."""
import re
import threading
import time
from launch import Meter, need

FIELDS = {'FDSCOPE', 'FDAFE', 'FDLOSS', 'LIVELOW', 'LINK', 'CLOCK', 'GAPS'}


def send(wire, data):
    need(wire.write(data) == len(data), 'short write')


def stage(wire, boot, host, header, ping):
    match = re.fullmatch(rb'miss-minute-agent-([a-z0-9]{9})-wintermute-team\.vercel\.app', host)
    need(match and re.fullmatch(rb'Cookie: _vercel_jwt=[!-~]{1,3040}', header), 'stage auth')
    wire.timeout = 22
    send(wire, b'PSTAGE '+match[1]+b'\n'+header+b'\n')
    need(wire.readline().strip() == b'MMA1 STAGE 1', 'stage handshake')
    need(ping(wire) == boot, 'stage boot changed')


def capture(wire, player, boot, marker, *, limit=60):
    need(re.fullmatch(rb'MMA1 READY [0-9a-f]{8} 1', boot) and 0 < limit <= 60, 'boot or deadline')
    token = boot.split()[2]
    wire.timeout = 8  # Initial TLS connection is inside the same 60 s budget.
    wire.write_timeout = .3
    meter = Meter()
    deadline = meter.runner.start + limit
    cancelled = threading.Event()
    finished = threading.Event()
    stopped = threading.Event()
    errors, result = [], []

    def stop():
        if not stopped.is_set():
            send(wire, b'!')
            stopped.set()

    def read_stream():
        meta = {}
        preamble = 0
        samples = 0
        try:
            while not cancelled.is_set():
                raw = wire.readline()
                need(raw.endswith(b'\n') and len(raw) <= 256, 'serial EOF or timeout')
                parts = raw.split()
                if len(parts) < 3 or parts[0] != b'MMA1':
                    # Only allow blank lines or informational ESP log framing
                    # before SAMPLE 1. Never search ahead in a started stream.
                    info = re.fullmatch(rb'(?:\x1b\[0;32m)?I \([0-9]+\) [\w.-]+: [ -~]*(?:\x1b\[0m)?\r?\n',raw)
                    if not samples and not meta and preamble < 8 and (info or raw in (b'\n', b'\r\n')):
                        preamble += 1
                        continue
                    kind = ('protocol' if raw.startswith(b'MMA1') else
                            'reset' if raw.startswith((b'ESP-ROM:',b'rst:')) else
                            'text' if raw.rstrip().isascii() else 'binary')
                    raise ValueError(f'unexpected serial data kind={kind} bytes={len(raw)} samples={samples} preamble={preamble}')
                name = parts[1].decode('ascii')
                if name == 'SAMPLE':
                    need(len(parts) == 3 and not meta, 'sample order')
                    index = int(parts[2])
                    if index == 1:
                        wire.timeout = 2
                    data = wire.read(824)
                    need(not cancelled.is_set() and time.monotonic() < deadline, 'deadline')
                    if stopped.is_set():
                        meter.tail(index, data)
                        continue
                    prompt = meter.accept(index, data)
                    samples = index
                    if prompt:
                        need(not cancelled.is_set() and time.monotonic() < deadline, 'late prompt')
                        player.play(prompt)
                    if meter.stop_due:
                        stop()
                elif name == 'METEREND':
                    need(stopped.is_set() and parts[2:] == [b'1', token], 'wrong terminal boot or status')
                    need(FIELDS <= meta.keys(), 'missing counters')
                    result.append(meter.end(dict(meta, METEREND=[1])))
                    return
                else:
                    need(stopped.is_set() and name not in meta and
                         name in FIELDS | {'FDLEVEL','FDMEM','FDCPU','FDRUN','FDDUCK'}, 'unexpected status')
                    meta[name] = list(map(int, parts[2:]))
                    if name in FIELDS:
                        need(len(meta[name]) == 3, 'counter width')
        except BaseException as exc:
            errors.append(exc)
        finally:
            finished.set()

    # Reserve once before any start write. The supervisor never waits on a
    # blocking read, prompt acknowledgement or receipt of METEREND to abort.
    marker.touch(exist_ok=False)
    worker = threading.Thread(target=read_stream, daemon=True)
    try:
        send(wire, b'PONCE '+token+b'\n')
        worker.start()
        need(finished.wait(max(0, deadline-time.monotonic())) and time.monotonic() < deadline, 'deadline')
        if errors:
            raise errors[0]
        need(len(result) == 1, 'missing result')
        return result[0]
    finally:
        cancelled.set()
        try:
            stop()
        finally:
            if worker.is_alive():
                try:
                    wire.cancel_read()
                finally:
                    worker.join(.4)
