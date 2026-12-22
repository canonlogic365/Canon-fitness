# v1.7: live cardio segments (+/- speed/incline, saved plans with voice cues, per-segment calories, edit after) and the
# HIIT section (picture tiles, 8 interval routines, 6 circuits, Quick start). Generic test profile, fake clock.
import asyncio,sys,os,json
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';FAIL=[]
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
SPEECH="window.__said=[];Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak:u=>window.__said.push(u.text),cancel(){}}});"
INT=['Standing legs','Legs & core','Gentle cardio','Glutes & hips','Bike intervals','Incline walk intervals','Elliptical intervals','Stair climber intervals']
CIRC=['Machine circuit','Lower-body machines','Bike + legs','Home standing circuit','Glute circuit','Gentle chair circuit']
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={'width':375,'height':740})
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.clock.install(time='2026-12-22T09:00:00-06:00');await pg.add_init_script(SPEECH)
    await pg.goto('file://'+os.path.abspath(sys.argv[1]));await pg.clock.run_for(1500)
    await pg.evaluate("(k)=>{const S=JSON.parse(localStorage.getItem(k));S.intake={age:40,sex:'m',ft:5,inch:10,wt:200,days:4,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};S.weights={'2026-12-20':200};localStorage.setItem(k,JSON.stringify(S))}",K)
    await pg.reload();await pg.clock.run_for(1500)
    c=lambda s:pg.locator(s).first.click();G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))");modal=lambda:pg.locator('#modal').inner_text()
    S=await G();check(any(t['id']=='tpl-rolling-32' for t in S.get('ctpl',[])),'starter treadmill plan seeded')
    # cardio segments
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=incline]');t=await modal()
    check('Rolling hills' in t and 'Steady' in t,'treadmill plan picker')
    await c('[data-act=cTpl][data-id="tpl-rolling-32"]');await c('[data-act=cStart]');await pg.clock.run_for(1200)
    await c('[data-act=sgAdj][data-id="sp:1"]');S=await G();check(S['cdraft']['segs'][0]['sp']==2.7,'+ changes speed live')
    await pg.clock.run_for(5*60000);S=await G();said=await pg.evaluate("window.__said")
    check(S['cdraft']['plan']['i']==1 and S['cdraft']['segs'][-1]['gr']==8 and any('incline 8 percent' in x for x in said),'plan auto-advances with a voice cue')
    await c('[data-act=cFinish]');await c('[data-act=cSave]');await pg.clock.run_for(400);S=await G();e=S['cardio'][-1]
    check(e.get('segs') and e['kcal']>0,'saved with segments and summed calories (%s)'%e.get('kcal'))
    # GPS walk keeps GPS behaviour (no treadmill segments)
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=walk]');t=await modal()
    check('Outdoors (GPS)' in t and 'Starting speed' not in t,'outdoor GPS walk unchanged')
    await c('[data-act=cGps][data-id="0"]');t=await modal();check('Starting speed' in t,'treadmill walk gets speed/incline controls');await c('#modal [data-act=close]')
    # HIIT section
    t=await pg.locator('main').inner_text();check('HIIT' in t and 'Weights' in t,'Train has its own HIIT section')
    await c('main [data-act=hiit]');t=await modal()
    check(all(n in t for n in INT+CIRC) and 'Quick start' in t,'HIIT screen: 8 routines, 6 circuits, Quick start')
    check(await pg.locator('#modal .htile svg.mvart').count()>=15,'routine tiles have pictures')
    check('Have Coach build' not in t,'no Claude-only Coach button in the public version')
    await c('[data-act=hOpen][data-id=homefull]');t=await modal();check('Wall sit' in t and await pg.locator('#modal .hmv svg, #modal .hmv img').count()>=6,'circuit detail with move pictures')
    await c('[data-act=hStart][data-id=homefull]')
    for k in ['fever','pain','dizzy']:await c(f'[data-act=hQ][data-id="{k}:0"]')
    await c('[data-act=hGo]');await pg.clock.run_for(3*60000+800);t=await pg.locator('main').inner_text()
    check('WORK' in t and 'Fast chair rise' in t,'HIIT runs: WORK + move')
    await pg.clock.run_for(30*60000);await c('[data-act=cFinish]');await c('[data-act=cSave]');await pg.clock.run_for(400);S=await G()
    check(S['cardio'][-1]['type']=='hiit','HIIT saved to history')
    await c('[data-act=nav][data-id=train]');await c('main [data-act=hiit]');await c('[data-act=hQuick]')
    for m in ['knee','squat']:await c(f'[data-act=qsTog][data-id={m}]')
    await pg.locator('#qsName').fill('Test mix');await c('[data-act=qsSave]');S=await G()
    check(any(t['n']=='Test mix' for t in S.get('hiitTpl',[])),'Quick start session saved')
    check(not errs,'no page errors %s'%errs)
    await b.close()
  print('RESULT','ALL PASS' if not FAIL else 'FAIL %d'%len(FAIL));print('ERRORS',FAIL)
  sys.exit(1 if FAIL else 0)
asyncio.run(main())
