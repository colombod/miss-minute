"""Offline regression for the disposable firmware patch, including startup."""
from pathlib import Path
import tempfile
import shutil
import subprocess

root = Path(__file__).resolve().parents[2]
patch = root / 'qualification/staged/synthetic.patch'
with tempfile.TemporaryDirectory() as work:
    tree = Path(work) / 'firmware/main'
    tree.mkdir(parents=True)
    for name in ('main.cpp', 'gateway.hpp', 'duplex.inc', 'scoped_worker.inc'):
        shutil.copyfile(root/'firmware/main'/name, tree/name)
    subprocess.run(['git', 'apply', str(patch)], cwd=work, check=True)
    main = (tree/'main.cpp').read_text()
    gateway = (tree/'gateway.hpp').read_text()
    duplex = (tree/'duplex.inc').read_text()
    start = main.index('void voice(void*)')
    acquire = main.index('!busy.exchange(true)', start)
    if 'busy=false;' not in main[start:acquire]:
        raise ValueError('Startup lock prevents the stage check')
    if 'synthetic.next(),960' not in gateway or 'mic,960' in gateway:
        raise ValueError('Expected fixed synthetic source')
    if 'g->frame(stop,nullptr,packet)' not in duplex or 'readingFrame.mic[80' in duplex:
        raise ValueError('Unexpected microphone routing')
    if 'inbox.poll()' in main[start:] or 'verified&&!spent' not in main[start:]:
        raise ValueError('Unexpected background work or repeat access')
    print('Disposable synthetic fixture applies, releases startup lock and isolates ADC')

from inbox_fixture import prepare
with tempfile.TemporaryDirectory() as work:
    folder = Path(work).resolve()
    tree = folder/'firmware/main'
    tree.mkdir(parents=True)
    for name in ('main.cpp', 'network.cpp', 'network.hpp', 'inbox.inc'):
        shutil.copyfile(root/'firmware/main'/name, tree/name)
    prepare(folder)
    main = (tree/'main.cpp').read_text()
    driver = main[main.index('void voice(void*)'):main.index('extern "C" void app_main()')]
    assert 'inbox.poll()' in driver and 'if(armed)' in driver and 'id==boot' in driver
    assert 'void touch(lv_event_t *e){return;' in main
    assert not any(x in driver for x in ('capture(', 'duplex(', 'exchange(', 'turn(', 'voice_read'))
    assert (tree/'inbox.inc').read_bytes() == (root/'firmware/main/inbox.inc').read_bytes()
    net = (tree/'network.cpp').read_text()
    assert 'return "miss-minute-gate-d.vercel.app"' in net and 'return guest[0]?guest:nullptr' in net
    try:
        prepare(folder)
    except ValueError:
        pass
    else:
        raise ValueError('Accepted a modified fixture')
    print('Disposable inbox fixture keeps playback and requires fresh arming after restart')
