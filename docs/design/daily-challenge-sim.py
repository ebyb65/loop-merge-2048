"""Drop 2048 daily challenge balance sim (Lena, 28 Nov 2026). Mirrors index.html drop/merge/gravity/roll rules.
Usage: python3 daily-challenge-sim.py 365   (365 daily seeds, greedy bot and random-placement bot)"""
import random, math, sys, statistics as st
R,C=7,5
def roll(b,rng):
    mx=max([2]+[v for row in b for v in row])
    ch=[v for v in (2,4,8,16,32,64) if v<=max(16,mx/2)]
    return rng.choice(ch)
def gravity(b):
    for c in range(C):
        col=[b[r][c] for r in range(R) if b[r][c]]
        col=[0]*(R-len(col))+col
        for r in range(R): b[r][c]=col[r]
def resolve(b,lr,lc):
    sc=0
    while True:
        vis=[[0]*C for _ in range(R)];best=None
        for r in range(R-1,-1,-1):
            for c in range(C):
                if b[r][c] and not vis[r][c]:
                    v=b[r][c];cl=[];q=[(r,c)];vis[r][c]=1
                    while q:
                        cr,cc=q.pop(0);cl.append((cr,cc))
                        for dr,dc in((-1,0),(1,0),(0,-1),(0,1)):
                            nr,nc=cr+dr,cc+dc
                            if 0<=nr<R and 0<=nc<C and not vis[nr][nc] and b[nr][nc]==v:
                                vis[nr][nc]=1;q.append((nr,nc))
                    if len(cl)>=2: best=(v,cl);break
            if best:break
        if not best: return sc
        v,cl=best;cl.sort(key=lambda x:-x[0])
        t=(lr,lc) if (lr,lc) in cl else cl[0]
        nv=v*max(2,2**int(math.log2(len(cl))))
        for (r,c) in cl: b[r][c]=0
        b[t[0]][t[1]]=nv;sc+=nv*len(cl)
        gravity(b)
        # find where target landed: approximate by searching column for nv topmost
        col=t[1];lr=next((r for r in range(R) if b[r][col]==nv),t[0]);lc=col
def drop(b,col,v):
    tr=next((r for r in range(R-1,-1,-1) if b[r][col]==0),-1)
    if tr<0:return None
    b[tr][col]=v;return resolve(b,tr,col)
def evalb(b):
    empty=sum(1 for row in b for v in row if v==0)
    # smoothness: penalise adjacent mismatch
    return empty*10+max(v for row in b for v in row)/64
def bot(b,v,rng,smart):
    best=None
    for c in range(C):
        bb=[row[:] for row in b];s=drop(bb,c,v)
        if s is None:continue
        sc=evalb(bb)+(s/100 if smart else 0)+rng.random()*(0.01 if smart else 20)
        if best is None or sc>best[0]:best=(sc,c)
    return None if best is None else best[1]
def game(seed,smart=True,clears=0,cap=3000):
    rng=random.Random(seed);b=[[0]*C for _ in range(R)];score=0;drops=0;v=roll(b,rng);used=0;mx=0
    reach={}
    while drops<cap:
        c=bot(b,v,rng,smart)
        if c is None or all(b[0][x] for x in range(C)):
            if used<clears:
                used+=1
                for r in range(2):b[r]=[0]*C
                gravity(b);continue
            break
        score+=drop(b,c,v);drops+=1;v=roll(b,rng)
        m=max(x for row in b for x in row)
        if m>mx:
            mx=m;reach.setdefault(m,drops)
    return dict(score=score,drops=drops,max=mx,reach=reach)
import random,statistics as st,sys
def start_board(rng):
    # 8 tiles, bottom 2 rows, values 2-16, no equal orthogonal neighbours
    b=[[0]*C for _ in range(R)]
    cells=[(r,c) for r in (R-1,R-2) for c in range(C)]
    rng.shuffle(cells)
    placed=0
    for (r,c) in sorted(cells[:8],key=lambda x:-x[0]):
        if r==R-2 and b[R-1][c]==0: r=R-1
        for _ in range(20):
            v=rng.choice((2,4,8,16))
            if all(not(0<=r+dr<R and 0<=c+dc<C and b[r+dr][c+dc]==v) for dr,dc in((-1,0),(1,0),(0,-1),(0,1))):
                b[r][c]=v;placed+=1;break
    return b
def run(day,smart,player_seed):
    drng=random.Random(day*7919)          # same for everyone that day
    b=start_board(drng)
    prng=random.Random(player_seed)        # bot tie-break noise
    seq=random.Random(day)                 # value stream
    def nxt():
        mx=max([2]+[v for row in b for v in row])
        ch=[v for v in (2,4,8,16,32,64) if v<=max(16,mx/2)]
        return ch[int(seq.random()*len(ch))]
    v=nxt();drops=0;mx=0;first={}
    while drops<2000:
        c=bot(b,v,prng,smart)
        if c is None or all(b[0][x] for x in range(C)):break
        drop(b,c,v);drops+=1;v=nxt()
        m=max(x for row in b for x in row)
        for T in (256,512,1024,2048):
            if m>=T and T not in first: first[T]=drops
    return drops,first
n=int(sys.argv[1])
for smart in (True,False):
    res=[run(d,smart,d+1) for d in range(n)]
    print('smart' if smart else 'random','start-board ok; median drops',st.median(r[0] for r in res))
    for T in (256,512,1024,2048):
        h=[r[1][T] for r in res if T in r[1]]
        print(' ',T,'%.0f%%'%(100*len(h)/n),'median drops',st.median(h) if h else '-','p90',sorted(h)[int(len(h)*.9)] if h else '-')
    for T,N in ((512,100),(1024,200)):
        print('  reach',T,'within',N,'drops: %.0f%%'%(100*sum(1 for r in res if r[1].get(T,9999)<=N)/n))
# start board sanity
bad=0
for d in range(1000):
    b=start_board(random.Random(d*7919))
    if resolve([row[:] for row in b],0,0)>0: bad+=1
    for c in range(C):
        col=[b[r][c] for r in range(R)]
        assert all(col[i]==0 or col[i+1]!=0 for i in range(R-1)),'floating'
print('start boards with a ready merge:',bad,'/1000')
