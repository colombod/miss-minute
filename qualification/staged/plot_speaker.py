"""Render two 18-second speaker excerpts from the verified 0.7.13 release WAV."""
from array import array
from hashlib import sha256
import json
from pathlib import Path
import sys
import wave

ROOT = Path(__file__).resolve().parents[2]


def render(wav):
    record = json.loads((ROOT/'qualification/results/microphone-3.json').read_text())
    with wave.open(str(wav), 'rb') as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (12000, 1, 2):
            raise ValueError('Expected 12 kHz mono signed PCM16')
        raw = f.readframes(f.getnframes())
    if sha256(raw).hexdigest() != record['speakerSHA256']:
        raise ValueError('Unexpected speaker recording')
    samples = array('h',raw)
    if sys.byteorder=='big':
        samples.byteswap()
    scale = 44/max(map(abs,samples))
    out = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="732" viewBox="0 0 1440 732" role="img" aria-labelledby="title description">
<title id="title">Two interruptions on the physical badge</title>
<desc id="description">Speaker output for a count that paused after six and twelve. The badge answered four and seven, then resumed at seven and thirteen. The final count reached fifty.</desc>
<style>
text{font-family:Arial,sans-serif;fill:#173542;font-size:22px}
.head{font-size:29px;font-weight:bold}.title{font-family:'Avenir Next',Arial,sans-serif;font-weight:bold;font-size:44px;letter-spacing:-1px}
.tag{font-size:17px;font-weight:bold;letter-spacing:1.55px}.dim{font-size:20px;fill:#44616b}
.a{fill:#ab4709;font-weight:bold}.c{fill:#006f69;font-weight:bold}
</style>
<rect width="1440" height="732" fill="#f7f7f2"/>
<circle cx="60" cy="45" r="15" fill="#ff892b"/><path d="M60 36V45L67 49" stroke="#1b303a" stroke-width="3" stroke-linecap="round" fill="none"/>
<text x="88" y="51" class="tag">MISS MINUTE</text>
<text x="1394" y="51" text-anchor="end" class="tag">SPEAKER RECORDING   /   0.7.13</text>
<text x="44" y="114" class="title">Two answers, then back to the next number</text>
<text x="46" y="157" class="dim">Measured speaker output in two 18-second excerpts. Times refer to the full release recording.</text>''']
    prompts = {p['prompt']:p['triggerMs'] for p in record['observations']}
    for row,(start,last,question) in enumerate([(12000,6,'What is two plus two?'),(30000,12,'How many days in a week?')]):
        y=188+241*row
        ans=record['reviewRegions'][row]
        resume=record['comparison'][last]['startMs']
        def at(ms):
            return round(72+(ms-start)*.072)
        out.append(f'''<rect x="44" y="{y}" width="1352" height="223" rx="20" fill="#fff" stroke="#ceddd9" stroke-width="2"/>
<text x="72" y="{y+44}" class="head">{question}</text>
<text x="1368" y="{y+43}" text-anchor="end" class="c">After {last}, resume at {last+1}</text>
<path d="M72 {y+134}h1296" stroke="#b3c4c6" stroke-width="2"/>''')
        # One vertical min/max range per horizontal pixel. Retain the same scale on both rows.
        paths = [[],[]]
        for j in range(1296):
            offset = start*12
            window = samples[offset+j*12000//72:offset+(j+1)*12000//72]
            low,high = round(min(window)*scale),round(max(window)*scale)
            if high==low:
                continue
            t = start+j*1000/72
            paths[int(ans['startMs']-100<t<ans['endMs']+100)].append(f'M{j+72} {-high}V{-low}')
        for path,color in zip(paths,['#00766e','#c4530d']):
            out.append(f'<path transform="translate(0 {y+134})" d="{"".join(path)}" stroke="{color}" stroke-width="1.5"/>')
        for ms,label,cls in [(prompts[2+3*row],'Question','dim'),(ans['startMs'],('Four','Seven')[row],'a'),(prompts[4+2*row],'Resume request','dim'),(resume,str(last+1),'c')]:
            x=at(ms)
            out.append(f'<text x="{x}" y="{y+83}" text-anchor="middle" class="{cls}">{label}</text>')
            out.append(f'<path d="M{x} {y+92}v84" stroke="#7c9298" stroke-dasharray="4 4"/>')
            out.append(f'<text x="{x}" y="{y+202}" text-anchor="middle" class="dim">{ms/1000:.2f} s</text>')
    out.append('''<text x="46" y="700" class="dim">Question and resume markers are prompt triggers. The recording contains only the electrical speaker signal.</text>
<text x="1394" y="700" text-anchor="end" class="c">50 / 50 in order</text>
</svg>''')
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: plot_speaker.py speaker-reference.wav')
    sys.stdout.write(render(Path(sys.argv[1])))
