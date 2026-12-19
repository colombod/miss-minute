"""Preserve ESP-IDF boot/fault diagnostics without treating CRLF as a timeout."""
import sys
import time
sys.path.insert(0,'experiments/duplex-frozen')
import capture
class Diagnostic(capture.Player):
    def readline(self):
        deadline=time.monotonic()+self.timeout
        while True:
            raw=super().readline()
            if raw and not raw.strip() and time.monotonic()<deadline:
                continue
            print('RX',raw[:300],flush=True)
            return raw
if __name__=='__main__':
    capture.Player=Diagnostic
    capture.series()
