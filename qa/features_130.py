"""QA for Drop 2048 1.3.0 (save/resume, NEXT, big tiles, idle ads, daily). python3 -I qa/features_130.py /path/to/repo /tmp/shots"""
import asyncio, sys, json
from playwright.async_api import async_playwright
ROOT, SHOTS = sys.argv[1], sys.argv[2]
URL = 'file://' + ROOT + '/index.html'
ok = []; bad = []
def check(name, cond, info=''):
    (ok if cond else bad).append(name + ('' if cond else f'  <-- {info}'))

async def fresh(b, w, h):
    ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2)
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(300)
    return ctx, pg, errs

async def drops(pg, n, cols=None):
    vals = []
    for i in range(n):
        st = await pg.evaluate('({cur: currentValue, next: nextValue, full: board[0].every(v=>v>0)})')
        if st['full']: break
        col = cols[i % len(cols)] if cols else await pg.evaluate('(()=>{let b=-1,bc=0;for(let c=0;c<5;c++){if(board[0][c]===0){return c}}return 0})()')
        await pg.evaluate(f'dropIntoColumn({col})')
        await pg.wait_for_function('!isProcessing', timeout=15000)
        vals.append((st['cur'], st['next'], await pg.evaluate('currentValue')))
    return vals

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for (w, h) in [(360, 740), (412, 915)]:
            tag = f'{w}x{h}'
            ctx, pg, errs = await fresh(b, w, h)
            await pg.screenshot(path=f'{SHOTS}/home_{tag}.png')
            await pg.click('#start-btn'); await pg.wait_for_timeout(400)
            # layout: next chip between header and dropper, no overlap, no horizontal scroll
            box = await pg.evaluate("""(()=>{const r=id=>document.querySelector(id).getBoundingClientRect();
              return {hdr:r('header').bottom, chipT:r('#next-chip').top, chipB:r('#next-chip').bottom, drop:r('#dropper-strip').top,
                      board:r('#board-frame').bottom, vh:innerHeight, sw:document.documentElement.scrollWidth, w:innerWidth}})()""")
            check(f'{tag} next chip below header', box['chipT'] >= box['hdr'] - 1, box)
            check(f'{tag} next chip above dropper', box['chipB'] <= box['drop'] + 1, box)
            check(f'{tag} board fits screen', box['board'] <= box['vh'], box)
            check(f'{tag} no horizontal scroll', box['sw'] <= box['w'], box)
            # NEXT queue: every dropped value = NEXT shown before the previous drop
            v = await drops(pg, 30, cols=[0,1,2,3,4,2,1,3])
            seq_ok = all(v[i][1] == v[i+1][0] for i in range(len(v)-1))
            check(f'{tag} NEXT becomes the block in hand ({len(v)} drops)', seq_ok and len(v) >= 10, v[:5])
            await pg.screenshot(path=f'{SHOTS}/game_{tag}.png')
            # save + resume after reload
            before = await pg.evaluate('JSON.stringify({board, score, cur: currentValue, next: nextValue})')
            await pg.reload(); await pg.wait_for_timeout(300)
            lbl = await pg.inner_text('#start-btn')
            check(f'{tag} home says Continue Game', 'Continue' in lbl, lbl)
            await pg.click('#start-btn'); await pg.wait_for_timeout(300)
            after = await pg.evaluate('JSON.stringify({board, score, cur: currentValue, next: nextValue})')
            check(f'{tag} resumed the same board, score, hand and NEXT', before == after)
            # Clear 2 Rows keeps hand and next
            hn = await pg.evaluate('[currentValue,nextValue]'); await pg.evaluate('clearTopRows()')
            check(f'{tag} clear 2 rows keeps hand and NEXT', hn == await pg.evaluate('[currentValue,nextValue]'))
            # restart rolls fresh and Start tap never calls an ad break
            await pg.evaluate("window.__breaks=[]; const ob=UnityAdsManager.onGameBreak.bind(UnityAdsManager); UnityAdsManager.onGameBreak=r=>{__breaks.push(r); return ob(r)}; 0")
            await pg.evaluate("showScreen('home-screen')"); await pg.click('#start-btn'); await pg.wait_for_timeout(200)
            check(f'{tag} Start/Continue tap asks for no ad', (await pg.evaluate('__breaks')) == [])
            # big tiles
            await pg.evaluate('board[6][0]=4096; board[6][1]=131072; board[6][2]=16384; renderBoard()')
            st = await pg.evaluate("""[...document.querySelectorAll('.tile')].filter(t=>+t.innerText>2048).map(t=>[t.innerText,getComputedStyle(t).backgroundColor,t.style.fontSize, t.scrollWidth<=t.clientWidth])""")
            check(f'{tag} big tiles have their own colours', len(set(x[1] for x in st)) == 3 and all(x[1] != 'rgb(59, 130, 246)' for x in st), st)
            check(f'{tag} big numbers fit their tiles', all(x[3] for x in st), st)
            await pg.screenshot(path=f'{SHOTS}/bigtiles_{tag}.png')
            await ctx.close()

            # ---------- DAILY ----------
            ctx, pg, errs2 = await fresh(b, w, h)
            await pg.evaluate("localStorage.setItem('drop2048_lives','0'); LifeManager.init(); localStorage.setItem('drop2048_hi','777')")
            await pg.reload(); await pg.wait_for_timeout(300)
            await pg.click('#daily-btn'); await pg.wait_for_timeout(300)
            await pg.screenshot(path=f'{SHOTS}/daily_panel_{tag}.png')
            await pg.click('#daily-play-btn'); await pg.wait_for_timeout(300)
            check(f'{tag} daily opens with 0 lives (no Out of Lives)', not await pg.evaluate("document.getElementById('over-modal').classList.contains('active')"))
            b1 = await pg.evaluate('JSON.stringify(board)')
            v1 = [x[0] for x in await drops(pg, 20, cols=[0,4,1,3,2])]
            await pg.evaluate('startDaily()')
            b2 = await pg.evaluate('JSON.stringify(board)')
            v2 = [x[0] for x in await drops(pg, 20, cols=[0,4,1,3,2])]
            check(f'{tag} same day: identical start board', b1 == b2)
            check(f'{tag} same day: identical first 20 values', v1 == v2, (v1, v2))
            check(f'{tag} daily never touches lives', await pg.evaluate("localStorage.getItem('drop2048_lives')") == '0')
            check(f'{tag} daily never touches Classic best', await pg.evaluate("localStorage.getItem('drop2048_hi')") == '777')
            # goals: build a 512 by merging two 256s
            await pg.evaluate("board=Array.from({length:7},()=>Array(5).fill(0)); board[6][0]=256; currentValue=256; nextValue=2; renderBoard(); showHand(false)")
            await pg.evaluate('dropIntoColumn(0)'); await pg.wait_for_function('!isProcessing', timeout=15000)
            await pg.wait_for_timeout(100)
            toast = await pg.inner_text('#game-toast')
            check(f'{tag} 512 gives a star + toast, no modal', await pg.evaluate('runStars') == 1 and 'goal' in toast.lower()
                  and not await pg.evaluate("[...document.querySelectorAll('.modal')].some(m=>m.classList.contains('active'))"), toast)
            await pg.screenshot(path=f'{SHOTS}/daily_star_{tag}.png')
            await pg.evaluate("board[6][1]=1024; board[6][2]=2048; renderBoard(); checkDailyGoals()")
            check(f'{tag} 1024 and 2048 give stars 2 and 3', await pg.evaluate('runStars') == 3)
            await pg.reload(); await pg.wait_for_timeout(300)
            check(f'{tag} stars survive a restart', await pg.evaluate('starsMap()[todayKey()]') == 3)
            check(f'{tag} home line shows stars and streak', '★★★' in await pg.inner_text('#daily-line'))
            # full board -> daily modal with Try Again / Done
            await pg.click('#daily-btn'); await pg.click('#daily-play-btn'); await pg.wait_for_timeout(200)
            await pg.evaluate('board=board.map((r,i)=>r.map((_,c)=> [2,4,8,16,32][(i+c)%5])); renderBoard(); checkBoardFull()')
            check(f'{tag} full board opens the daily card', await pg.evaluate("document.getElementById('daily-full-modal').classList.contains('active')"))
            await pg.screenshot(path=f'{SHOTS}/daily_full_{tag}.png')
            await pg.click('#daily-done-btn'); await pg.wait_for_timeout(200)
            check(f"{tag} Done keeps today's stars", await pg.evaluate('starsMap()[todayKey()]') == 3)
            # streak with faked days
            r = await pg.evaluate("""(()=>{const d=n=>{const x=new Date();x.setDate(x.getDate()-n);return dateKey(x)};
              const S=m=>{localStorage.setItem('drop2048_daily_stars',JSON.stringify(m));return streak()};
              return [S({[d(0)]:1,[d(1)]:2,[d(2)]:1}), S({[d(1)]:1,[d(2)]:1,[d(3)]:1}), S({[d(2)]:1,[d(3)]:1,[d(4)]:1})]})()""")
            check(f'{tag} streak: 3 days ending today=3, ending yesterday=3, missed a day=0', r == [3, 3, 0], r)
            # 365 dates: different boards, no ready merge, nothing floating
            r = await pg.evaluate("""(()=>{let bad=0,seen=new Set();for(let i=0;i<365;i++){const x=new Date(2027,0,1);x.setDate(x.getDate()+i);
              const b=dailyStartBoard(dateKey(x));seen.add(JSON.stringify(b));let n=0;
              for(let r=0;r<7;r++)for(let c=0;c<5;c++){const v=b[r][c];if(!v)continue;n++;
                if(r<6&&!b[r+1][c])bad++; if((r<6&&b[r+1][c]===v)||(c<4&&b[r][c+1]===v))bad++;}
              if(n!==8)bad++;}return [bad,seen.size]})()""")
            check(f'{tag} 365 start boards: 8 tiles, no ready merge, none floating, all different', r[0] == 0 and r[1] > 300, r)
            check(f'{tag} no page errors', not errs and not errs2, errs + errs2)
            await ctx.close()
        await b.close()
    print('\n'.join('PASS ' + x for x in ok)); print('\n'.join('FAIL ' + x for x in bad))
    print(f'{len(ok)}/{len(ok)+len(bad)} passed')
asyncio.run(main())
