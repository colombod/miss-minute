# Appended to the pinned offline Whisper loader. No raw audio files.
import json
import re
mute=int(sys.argv[1])
rows=np.frombuffer(sys.stdin.buffer.read(),dtype=[('mic','<i2',160),('speaker','<i2',240),('ref','<u2',2),('rest','V20')])
def words(channel,rate,lo,hi):
    x=rows[channel].ravel()[int(lo*rate):int(hi*rate)].astype('float32')
    y=np.interp(np.arange(0,len(x),rate/16000),np.arange(len(x)),x).astype('float32')
    y*=.8/max(1,float(np.max(abs(y))))
    segs,_=model.transcribe(y,language='en',word_timestamps=True,condition_on_previous_text=False,beam_size=5)
    return [(re.sub('[^0-9a-z+]','',w.word.lower()),round((lo+w.start)*1000),round((lo+w.end)*1000))
            for s in segs for w in s.words]
t=mute/1000
question=words('mic',8000,max(0,t-.65),t+3.5)
# Segment on measured drive. Long gaps distort decoder word timestamps.
ref=rows['ref'].ravel()
active=np.flatnonzero(ref>20)
def span(bins):
    if not len(bins):return []
    return words('speaker',12000,max(0,bins[0]/100-.25),min(len(rows)/50,bins[-1]/100+.25))
before=span(active[active*10<mute])
after=active[active*10>mute+100]
bursts=np.split(after,np.flatnonzero(np.diff(after)>200)+1)
answer=span(bursts[0])
continuation=span(np.concatenate(bursts[1:])) if len(bursts)>1 else []
# Keep microphone words in memory. Report an estimate only for the expected question.
ends=[e for word,s,e in question if word in ('two','2','2+2','twoplustwo') and mute<e<mute+3400]
end=max(ends) if ends and ends[-1]==question[-1][2] else None
drive=int(after[0])*10 if len(after) else None
gap=None
if end and drive and drive>end and any(w in ('four','4') for w,_,_ in answer):
    gap=drive-end
print(json.dumps(dict(commandMs=mute,questionEndMs=end,firstDriveMs=drive,
     estimatedSpeechEndToDriveMs=gap,segments=[[w for w,_,_ in segment] for segment in
     (before,answer,continuation)],frames=len(rows))))
