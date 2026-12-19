"""One PONCE transaction. Never opens a device or chooses an endpoint."""
import re
import threading
import time
from launch import Meter, need

FIELDS = {'FDSCOPE', 'FDAFE', 'FDLOSS', 'LIVELOW', 'LINK', 'CLOCK', 'GAPS'}


def send(wire, data):
    need(wire.write(data) == len(data), 'short write')


# Exact model_create printf line seen in three archived badge logs.
VAD_BANNER = (b'MC Quantized vadnet1:vadnet1_mediumv1_Speech_1_0.5_0.1, min speech:96 ms, '
              b'min noise:96 ms, mode:0, threshold:0.500, channel:1, tigger:v1 (May 25 2026 15:51:02)')


def checked_ping(wire):
    # The ordinary boot discovery ping searches a whole chunk and can
    # consume a reset following READY. Only accept one complete reply here.
    wire.timeout = .6
    send(wire, b'PING\n')
    chunk = wire.read(16384)
    need(re.fullmatch(rb'MMA1 READY [0-9a-f]{8} 1\r?\n', chunk),
         f'stage boot phase=before-start bytes={len(chunk)} at_ns={time.monotonic_ns()}')
    return chunk.strip()


def stage(wire, boot, host, header, ping):
    match = re.fullmatch(rb'miss-minute-agent-([a-z0-9]{9})-wintermute-team\.vercel\.app', host)
    need(match and re.fullmatch(rb'Cookie: _vercel_jwt=[!-~]{1,3040}', header), 'stage auth')
    wire.timeout = 22
    send(wire, b'PSTAGE '+match[1]+b'\n'+header+b'\n')
    need(wire.readline().strip() == b'MMA1 STAGE 1', 'stage handshake')
    need(ping(wire) == boot, 'stage boot changed')


# The sealed duplex firmware sends these during finish(), before METEREND.
# Always fail early termination, even if the device reports a clean end.
FOOTER = ('FDSCOPE','FDLEVEL','FDMEM','FDAFE','FDCPU','FDLOSS','FDRUN',
          'FDDUCK','LIVELOW','LINK','CLOCK','GAPS','METEREND')
FAILURES = ('None','WriteFailed','PollFailed','ReadFailed','InvalidAudio','Backlog')


def early_footer(wire, first, token, samples, deadline):
    until=min(deadline,time.monotonic()+1)
    original=wire.timeout
    counters={}
    try:
        for index,key in enumerate(FOOTER):
            remaining=until-time.monotonic()
            if remaining<=0:
                return 'unverified timeout'
            wire.timeout=remaining
            line=wire.read_until(b'\n',96) if index else first
            if time.monotonic()>until or not line.endswith(b'\n') or len(line)>96:
                return 'unverified incomplete'
            tag,name,*fields=line.split()
            if tag!=b'MMA1' or name!=key.encode():
                return 'unverified order'
            if key=='METEREND':
                if len(fields)!=2 or fields[0] not in (b'0',b'1') or fields[1]!=token:
                    return 'unverified terminal'
                status=int(fields[0])
                break
            if len(fields)!=(2 if key=='FDDUCK' else 3) or not all(
                    v.isdigit() and len(v)<=10 and int(v)<=0xffffffff for v in fields):
                return 'unverified counters'
            counters[key]=tuple(map(int,fields))
        failure,offered,returned=counters['LINK']
        seq,elapsed,rx_lost=counters['CLOCK']
        if (seq!=samples or failure>=len(FAILURES) or returned>offered or
                offered>seq+1 or elapsed>150000):
            return 'unverified inconsistent'
        return (f'end={status} firstFailure={FAILURES[failure]} offered={offered} returned={returned} '
                f'badgeMs={elapsed} rxLost={rx_lost} loss={counters["FDLOSS"]} '
                f'scope={counters["FDSCOPE"]} gaps={counters["GAPS"]}')
    except (ValueError,OSError):
        return 'unverified framing'
    finally:
        wire.timeout=original


def capture(wire, player, boot, marker, *, limit=60, meter_factory=Meter):
    need(re.fullmatch(rb'MMA1 READY [0-9a-f]{8} 1', boot) and 0 < limit <= 60, 'boot or deadline')
    token = boot.split()[2]
    wire.timeout = 8  # Initial TLS connection is inside the same 60 s budget.
    wire.write_timeout = .3
    meter = meter_factory()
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
        vad_seen = False
        phase = "startup"
        try:
            while not cancelled.is_set():
                raw = wire.readline()
                need(raw.endswith(b'\n') and len(raw) <= 256, 'serial EOF or timeout')
                parts = raw.split()
                if len(parts) < 3 or parts[0] != b'MMA1':
                    # Only allow blank lines or informational ESP log framing
                    # before SAMPLE 1. Never search ahead in a started stream.
                    info = re.fullmatch(rb'(?:\x1b\[0;32m)?I \([0-9]+\) [\w.-]+: [ -~]*(?:\x1b\[0m)?\r?\n',raw)
                    if not samples and not meta and not vad_seen and preamble < 8 and raw in (VAD_BANNER+b'\n',VAD_BANNER+b'\r\n'):
                        vad_seen = True
                        preamble += 1
                        continue
                    if not samples and not meta and preamble < 8 and (info or raw in (b'\n', b'\r\n')):
                        preamble += 1
                        continue
                    kind = ('protocol' if raw.startswith(b'MMA1') else
                            'reset' if raw.startswith((b'ESP-ROM:',b'rst:')) else
                            'text' if raw.rstrip().isascii() else 'binary')
                    raise ValueError(f'unexpected serial data kind={kind} bytes={len(raw)} samples={samples} preamble={preamble}')
                need(parts[1].isalpha() and parts[1].isascii(), 'invalid record tag')
                name = parts[1].decode('ascii')
                if name == 'SAMPLE':
                    need(len(parts) == 3 and not meta, 'sample order')
                    phase = 'sample'
                    need(parts[2].isdigit() and len(parts[2])<=4,'invalid index')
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
                elif name == 'FDSCOPE' and not stopped.is_set() and not meta:
                    phase = 'early-footer'
                    stop()
                    detail = early_footer(wire, raw, token, samples, deadline)
                    raise ValueError('early termination '+detail)
                elif name == 'METEREND':
                    need(stopped.is_set() and parts[2:] == [b'1', token], 'wrong terminal boot or status')
                    need(FIELDS <= meta.keys(), 'missing counters')
                    result.append(meter.end(dict(meta, METEREND=[1])))
                    return
                else:
                    need(stopped.is_set() and name not in meta and
                         name in FIELDS | {'FDLEVEL','FDMEM','FDCPU','FDRUN','FDDUCK'}, 'unexpected status')
                    phase = 'footer'
                    need(all(v.isdigit() and len(v)<=10 for v in parts[2:]),'invalid counter')
                    meta[name] = list(map(int, parts[2:]))
                    if name in FIELDS:
                        need(len(meta[name]) == 3, 'counter width')
        except BaseException as exc:
            # Never include arbitrary received data in an exception.
            detail = str(exc) if isinstance(exc, ValueError) and type(exc) is ValueError else type(exc).__name__
            errors.append(ValueError(f'{detail} phase={phase} samples={samples} elapsed_ms={int(1000*(time.monotonic()-meter.runner.start))} bytes={len(raw) if "raw" in locals() else 0}'))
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
