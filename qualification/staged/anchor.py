def sustained(frames,n,first):
    # Both questions need five consecutive 20 ms frames, each with
    # two driven electrical bins. A quiet bin restarts acquisition.
    if n-first<5:return False
    recent={key:frames[key][n-5:n] for key in ('ref','low','cuts','ms')}
    return (not recent['low'].any() and recent['ref'].min()>20 and
            recent['cuts'].min()==recent['cuts'].max() and
            int(recent['ms'][-1])-int(recent['ms'][0]) in range(60,101))

class Player:
    def __init__(self,root,paths):
        import subprocess
        self.proc=subprocess.Popen([str(root/'player'),*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    def expect(self,value):
        import select
        if not select.select([self.proc.stdout],[],[],3)[0] or self.proc.stdout.readline().strip()!=str(value):
            raise RuntimeError('Prompt player failed')
    def __enter__(self):
        try:self.expect('prepared')
        except BaseException:
            self.proc.kill();self.proc.wait();raise
        return self
    def play(self,k):
        self.proc.stdin.write(str(k)+'\n');self.proc.stdin.flush()
        self.expect(k)
    def __exit__(self,*args):
        self.proc.stdin.close()
        if self.proc.wait(timeout=5):raise RuntimeError('Prompt playback failed')
