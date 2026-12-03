import asyncio,sys,os
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';SH=os.environ.get('SHOTS','/tmp');FAIL=[]
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    ctx=await b.new_context(viewport={'width':375,'height':740},geolocation={'latitude':29.4241,'longitude':-98.4936,'accuracy':8},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
    await pg.goto('file://'+os.path.abspath(sys.argv[1]));c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(250)
    await put("S.intake={age:35,sex:'m',ft:6,inch:0,wt:190,days:4,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};S.weights={'2026-12-01':190}")
    # plan sheet: run defaults to GPS
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=run]')
    t=await pg.locator('#modal').inner_text();check('Outdoors (GPS)' in t and 'Auto-lap' in t,'run offers GPS + auto-lap')
    await c('[data-act=cPick]') if False else None
    # use bike outdoor for faster simulated movement
    await c('#modal [data-act=close]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=bike]');await c('[data-act=cGps][data-id="1"]');await c('[data-act=cLapMi][data-id="0.25"]');await c('[data-act=cStart]')
    await pg.wait_for_timeout(1200);t=await pg.locator('#main').inner_text();check('miles' in t and 'avg mph' in t and '⚑ Lap' in t,'GPS live view: distance, pace, lap')
    lat=29.4241
    for i in range(9):   # ~55 m every 2.6 s (~21 m/s, under bike limit)
      lat+=0.0005;await ctx.set_geolocation({'latitude':lat,'longitude':-98.4936,'accuracy':8});await pg.wait_for_timeout(2600)
    st=await G();d=st['cdraft'];print('dist m',round(d['dist']),'laps',len(d['laps']),'pts',len(d['pts']))
    check(d['dist']>400,'GPS distance accumulates')
    check(any(l['auto'] for l in d['laps']),'auto-lap fired at 0.25 mi')
    # bad accuracy ignored
    before=d['dist'];await ctx.set_geolocation({'latitude':lat+0.01,'longitude':-98.4936,'accuracy':200});await pg.wait_for_timeout(1500)
    check(abs((await G())['cdraft']['dist']-before)<1,'low-accuracy fix ignored')
    await ctx.set_geolocation({'latitude':lat,'longitude':-98.4936,'accuracy':8});await pg.wait_for_timeout(500)
    await pg.screenshot(path=SH+'/v14_gps_live.png',full_page=True)
    # pause stops distance
    await c('[data-act=cPause]');before=(await G())['cdraft']['dist']
    for i in range(3):
      lat+=0.0005;await ctx.set_geolocation({'latitude':lat,'longitude':-98.4936,'accuracy':8});await pg.wait_for_timeout(1300)
    check(abs((await G())['cdraft']['dist']-before)<1,'paused: no distance counted')
    t1=await pg.locator('[data-celapsed]').inner_text();await pg.wait_for_timeout(1300);t2=await pg.locator('[data-celapsed]').inner_text();check(t1==t2,'paused: clock frozen')
    await c('[data-act=cPause]');await c('[data-act=cLap]');check(len((await G())['cdraft']['laps'])>=2,'manual lap')
    # survives reload
    await pg.reload();await pg.wait_for_timeout(600);check('avg mph' in await pg.locator('#main').inner_text(),'GPS session survives reload')
    await c('[data-act=cFinish]');t=await pg.locator('#modal').inner_text();check('Splits' in t and 'Distance' in t,'finish shows distance + splits');await pg.screenshot(path=SH+'/v14_finish.png',full_page=True)
    await c('[data-act=cSave]');st=await G();e=st['cardio'][-1]
    check(e['gps'] and e['dist']>400 and len(e['route'])>2 and len(e['laps'])>=2,'saved with distance, route, laps')
    # PR logic
    await put("S.cprs={}");print('typeof',await pg.evaluate("typeof cardioPRs"));r=await pg.evaluate("()=>{const a=cardioPRs({type:'run',dist:3300,laps:[{ms:540000,m:1609},{ms:1100000,m:3218}]});const b=cardioPRs({type:'run',dist:3400,laps:[{ms:500000,m:1609}]});return [a,b]}")
    check(r[0]==[] and any('Fastest run mile' in x for x in r[1]) and any('Longest run' in x for x in r[1]),f'cardio PRs {r}')
    # indoor: laps + kcal
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=elliptical]');await c('[data-act=cStart]');await pg.wait_for_timeout(1500)
    t=await pg.locator('#main').inner_text();check('laps' in t and 'kcal' in t and 'miles' not in t,'indoor view: laps + kcal, no GPS');await c('[data-act=cLap]')
    await c('[data-act=cCancel]');await c('[data-act=ok]');check((await G())['cdraft'] is None,'cancel clears session')
    await c('[data-act=nav][data-id=progress]');t=await pg.locator('#main').inner_text();check('Distance this week' in t,'progress shows weekly distance');await pg.screenshot(path=SH+'/v14_progress.png',full_page=True)
    check(not errs,f'no page errors {errs[:3]}');await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL);sys.exit(1 if FAIL else 0)
asyncio.run(main())
