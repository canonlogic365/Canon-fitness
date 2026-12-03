import asyncio,sys,os
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';SH=os.environ.get('SHOTS','/tmp');FAIL=[]
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={'width':375,'height':740});await ctx.grant_permissions(['clipboard-read','clipboard-write'])
    pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'fonts.g' not in m.text and 'canonlogic365.github.io' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
    await pg.goto('file://'+os.path.abspath(sys.argv[1]));c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(250)
    base="S.intake={age:40,sex:'m',ft:5,inch:10,wt:200,days:4,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};"
    await put(base)
    # background silhouettes per tab
    bg=await pg.evaluate("getComputedStyle(document.body,'::before').backgroundImage.slice(0,30)");check('svg' in bg,'home has silhouette background')
    # Health import via clipboard
    await pg.evaluate("navigator.clipboard.writeText('steps=8,432 weight=198.6 lb weightDate='+new Date().toISOString()+' rhr=58')")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=health]');t=await pg.locator('#modal').inner_text();check('Find Health Samples' in t,'Health setup steps shown')
    await c('[data-act=hkPaste]');await pg.wait_for_timeout(300);st=await G()
    k=await pg.evaluate("dkey(new Date())") if False else None
    check(8432 in st['hk']['steps'].values() and st['hk']['rhr']==58,'clipboard import: steps + resting HR')
    check(198.6 in st['weights'].values(),'clipboard import: weight')
    r=await pg.evaluate("(()=>{const f=new Function('return parseHealth')();return f('Steps: 1200\\nWeight=90 kg\\nresting heart rate: 70\\nsleep=7.5')})()") if False else None
    await c('[data-act=nav][data-id=home]');t=await pg.locator('#main').inner_text();check('8,432' in t,'Today shows synced steps')
    # cardio coach: knee + obese -> joint tags; zones
    await put(base+"S.intake.knee=true;S.profile.rhr=60")
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');t=await pg.locator('#modal').inner_text()
    check('Easy on the joints' in t and 'Higher joint impact' in t,'knee pain: bike/elliptical recommended, run flagged')
    await pg.screenshot(path=SH+'/v13_cardio_pick.png')
    await c('[data-act=cPick][data-id=incline]');t=await pg.locator('#modal').inner_text()
    # age 40: max 180, rhr 60 -> mod 108-131
    check('108' in t and '131' in t,'Karvonen moderate zone 108–131 bpm for age 40 / RHR 60')
    check('METs at this setting' in t and 'kcal' in t,'incline walk uses ACSM equation + kcal estimate')
    await pg.screenshot(path=SH+'/v13_cardio_plan.png')
    await c('[data-act=cZone][data-id=vig]');t=await pg.locator('#modal').inner_text();check('1 minute hard' in t,'vigorous = interval plan')
    await c('[data-act=cMin][data-id="20"]');await c('[data-act=cStart]');await pg.wait_for_timeout(700)
    t=await pg.locator('#main').inner_text();check('Warm-up' in t,'live cardio shows interval phase');check(await pg.locator('#fab').is_hidden(),'FAB hidden during cardio')
    await pg.screenshot(path=SH+'/v13_cardio_live.png')
    await pg.reload();await pg.wait_for_timeout(300);check('Cardio' in await pg.locator('#main').inner_text(),'cardio survives reload')
    await c('[data-act=cFinish]');await pg.fill('#cfHR','142');await c('[data-act=cRpe][data-id="6"]');await c('[data-act=cSave]');st=await G()
    check(len(st['cardio'])==1 and st['cardio'][0]['avgHR']==142 and st['cdraft'] is None,'cardio saved with HR')
    # heart: no HR zones, no vigorous
    await put(base+"S.intake.heart=true;S.cleared=true")
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');await c('[data-act=cPick][data-id=bike]');t=await pg.locator('#modal').inner_text()
    print('HEART>>',t[:600]);check('Talk test' in t and 'Vigorous effort is off' in t,'heart: talk test, no vigorous option')
    await c('#modal [data-act=close]')
    # PAD interval walking
    await put(base+"S.intake.pad=true;S.cleared=true")
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=cardio]');t=await pg.locator('#modal').inner_text();check('Walking is the treatment for PAD' in t,'PAD: walking recommended')
    await c('[data-act=cPick][data-id=walk]');await c('[data-act=cStart]');await pg.wait_for_timeout(300);await c('[data-act=cPad]');t=await pg.locator('#main').inner_text();check('Resting' in t,'PAD rest toggle');await c('[data-act=cPad]')
    await c('[data-act=cCancel]');await c('[data-act=ok]')
    # ME/CFS: pacing
    await put(base+"S.intake.mecfs=true")
    await c('[data-act=nav][data-id=train]');t=await pg.locator('#main').inner_text();check('Pacing mode' in t,'ME/CFS: no cardio target')
    # demos in cue sheet + thumbnail
    await put(base+"S.draft={id:'d',name:'T',started:new Date().toISOString(),units:'lb',notes:'',flag:false,exercises:[{name:'Barbell back squat',convention:'total',target:'6–8',sets:[{load:'',reps:'',rir:'',done:false}]}]}")
    await c('[data-act=nav][data-id=train]');check(await pg.locator('.exthumb').count()==1,'exercise card has demo thumbnail')
    await c('.exthumb');t=await pg.locator('#modal').inner_text();check('Start' in t and 'Step by step' in t and 'Coach cues' in t,'cue sheet has demo, steps, cues')
    src1=await pg.locator('#demoImg').get_attribute('src');await pg.wait_for_timeout(1500);src2=await pg.locator('#demoImg').get_attribute('src');check(src1!=src2,'demo flips between start and end')
    await pg.screenshot(path=SH+'/v13_demo.png');await c('#modal [data-act=close]')
    check(await pg.evaluate('document.documentElement.scrollWidth')<=375,'no horizontal scroll');check(not errs,f'no page errors {errs[:3]}')
    await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL);sys.exit(1 if FAIL else 0)
asyncio.run(main())
