import asyncio,sys,os,time
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';FAIL=[]
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
async def main():
  F=os.path.abspath(sys.argv[1])
  async with async_playwright() as p:
    b=await p.chromium.launch()
    ctx=await b.new_context(viewport={'width':375,'height':740},geolocation={'latitude':29.4,'longitude':-98.5,'accuracy':8},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('file://'+F);c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(300)
    base="S.intake={age:35,sex:'m',ft:6,inch:0,wt:190,days:4,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};"
    # 1. v1.3 records in miles migrate to meters
    await put(base+"S.cardio=[{id:'a',type:'run',zone:'mod',min:30,start:new Date().toISOString(),end:new Date().toISOString(),dist:3},{id:'b',type:'walk',zone:'mod',min:40,start:new Date().toISOString(),end:new Date().toISOString(),dist:2.5}]")
    st=await G();d=[x['dist'] for x in st['cardio']]
    check(abs(d[0]-4828)<2 and abs(d[1]-4023)<2 and all(x.get('u')=='m' for x in st['cardio']),f'v1.3 mile distances migrated to meters {d}')
    await pg.reload();await pg.wait_for_timeout(300);st=await G();check(abs(st['cardio'][0]['dist']-4828)<2,'migration runs once (no double conversion)')
    await c('[data-act=nav][data-id=progress]');t=await pg.locator('#main').inner_text();check('5.50 mi' in t and '3.00 mi' in t,'history + weekly distance show the right miles')
    # 2. reload mid-session never bridges the gap
    await put(base+"S.cardio=[]");lat=29.4
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=bike]');await c('[data-act=cGps][data-id="1"]');await c('[data-act=cStart]');await pg.wait_for_timeout(1500)
    for i in range(3):
      lat+=0.0004;await ctx.set_geolocation({'latitude':lat,'longitude':-98.5,'accuracy':8});await pg.wait_for_timeout(2600)
    await pg.wait_for_timeout(1000);await pg.evaluate('save()');before=(await G())['cdraft']['dist'];print('pts before',len((await G())['cdraft']['pts']))
    await ctx.set_offline(False);await pg.reload();saved=(await G())['cdraft']['dist']   # value written on pagehide, before GPS restarts
    await pg.wait_for_timeout(3500);d=(await G())['cdraft'];after=d['dist']
    check(d['pts'][-1][3:]==[1] and abs(after-saved)<1,f'after reload GPS restarts with a segment break; no distance bridged ({round(saved)} -> {round(after)})')
    lat+=0.0004;await ctx.set_geolocation({'latitude':lat,'longitude':-98.5,'accuracy':8});await pg.wait_for_timeout(2600)
    await pg.wait_for_timeout(3500);check((await G())['cdraft']['dist']>after+30,'tracking continues after reload')
    # 3. paused -> reload -> resume restarts GPS
    await c('[data-act=cPause]');await pg.reload();await pg.wait_for_timeout(800);await c('[data-act=cPause]');await pg.wait_for_timeout(1500)
    b0=(await G())['cdraft']['dist']
    for i in range(2):
      lat+=0.0004;await ctx.set_geolocation({'latitude':lat,'longitude':-98.5,'accuracy':8});await pg.wait_for_timeout(2600)
    await pg.wait_for_timeout(3500);check((await G())['cdraft']['dist']>b0+30,'resume after a paused reload restarts GPS')
    await c('[data-act=cCancel]');await c('[data-act=ok]')
    # 4. rolling fastest mile across short laps / points
    r=await pg.evaluate("""()=>{const pts=[];let t=0,lat=29.4;const step=40/111320;
      for(let k=0;k<=81;k++){pts.push([lat,-98.5,t]);lat+=step;t+=k<40?16000:12000}  // ~0.99 mi slow (8:00-ish/40m=16s), then fast 12s per 40 m
      return Math.round(fastestMile(pts,null)/1000)}""")
    check(480<=r<=490,f'rolling fastest mile found inside the run ({r}s ≈ 8:03/mi)')
    q=await pg.evaluate("""()=>{const q=402.336;return Math.round(fastestMile(null,[{ms:150000,m:q},{ms:280000,m:2*q},{ms:400000,m:3*q},{ms:520000,m:4*q},{ms:660000,m:5*q}])/1000)}""")
    check(q==510,f'quarter-mile laps combine into the fastest 4 in a row ({q}s = laps 2-5)')
    g=await pg.evaluate("""()=>{const pts=[[29.4,-98.5,0],[29.4073,-98.5,600000],[29.4074,-98.5,600100,1],[29.4147,-98.5,1200000]];return fastestMile(pts,null)}""")
    check(g is None,'a mile never spans a pause/reload gap')
    check(not errs,f'no page errors {errs[:3]}');await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL);sys.exit(1 if FAIL else 0)
asyncio.run(main())
