"""Generate an isolated bounded-microphone diagnostic from a disposable checkout."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def prepare(folder, label):
    if not re.fullmatch('[a-z0-9]{9}', label):
        raise ValueError('Expected immutable deployment label')
    folder = folder.resolve()
    target = folder/'firmware/main'
    if (folder/'.git').exists() or target.resolve() != target or folder == HERE.parents[1]:
        raise ValueError('Expected a separate, disposable source archive')
    for name in ('main.cpp','gateway.hpp','duplex.inc','scoped_worker.inc'):
        p = target/name
        if p.is_symlink() or p.stat().st_nlink != 1 or p.read_bytes() != (HERE.parents[1]/'firmware/main'/name).read_bytes():
            raise ValueError(name)
    subprocess.run(['git','apply',str(HERE/'synthetic.patch')],cwd=folder,check=True)
    for name, changes in {
        'gateway.hpp': [
            ('if(strlen(id)!=9', f'if(strcmp(id,"{label}")||strlen(id)!=9'),
            ('#include "synthetic.hpp"', '#include "mic_windows.hpp"'),
            ('SyntheticInput synthetic;', 'MicWindows windows;'),
            ('bool tick(bool stop,void *reply)', 'bool tick(bool stop,const int16_t *mic,void *reply)'),
            ('synthetic.next()', 'windows.next(mic,uint32_t(esp_timer_get_time()/1000))'),
            ('bool frame(bool stop,const int16_t *,void *reply)', 'bool frame(bool stop,const int16_t *mic,void *reply)'),
            ('return adaptive && tick(stop,reply);', 'return adaptive && tick(stop,mic,reply);')],
        'duplex.inc': [
            ('g.tick(false,packet)', 'g.tick(false,zeros,packet)'),
            ('g->frame(stop,nullptr,packet)', 'g->frame(stop,mono,packet)'),
            ('g->synthetic.trigger(stop)', 'g->windows.trigger(stop,now())'),
            ('if(metering)message("MMA1 LIVELOW', 'if(metering&&g)message("MMA1 FDWINDOW %u %u\\n",g->windows.index,g->windows.sent);\n    if(metering)message("MMA1 LIVELOW')]
    }.items():
        p = target/name
        s = p.read_text()
        for old, new in changes:
            if s.count(old)!=1:
                raise ValueError(old)
            s = s.replace(old,new)
        p.write_text(s)
    with (target/'mic_windows.hpp').open('xb') as f:
        f.write((HERE/'mic_windows.hpp').read_bytes())


if __name__ == '__main__':
    prepare(Path(sys.argv[1]),sys.argv[2])
