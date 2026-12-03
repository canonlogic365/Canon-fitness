import asyncio,sys,os
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';SH=os.environ.get('SHOTS','/tmp')
FAIL=[]
def check(cond,msg):
  print(('PASS ' if cond else 'FAIL ')+msg)
  if not cond: FAIL.append(msg)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':375,'height':740});errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'fonts.g' not in m.text and errs.append(m.text))
    await pg.goto('file://'+os.path.abspath(sys.argv[1]));c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(250)
    base="S.intake={age:45,sex:'f',ft:5,inch:5,wt:160,days:4,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};S.cleared=false;"
    # v1.0 labs migration
    await put(base+"S.labs={bp:'150/95',a1c:'6.1',date:'2026-11-20T10:00:00Z'}")
    st=await G();check('items' in st['labs'] and st['labs']['items']['bp']['v']=='150/95','v1.0 labs migrate into items')
    # intake shows More conditions
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=intake]');await c('[data-act=iqNext]');await c('[data-act=iqNext]')
    await c('#main details summary');n=await pg.locator('#main details [data-act=iqTog]').count();check(n>=13,f'more-conditions chips shown ({n})')
    for k in ['osteo','copd','mood']: await c(f'[data-act=iqTog][data-id={k}]')
    await c('[data-act=iqTog][data-id=osteo]') if False else None
    check(await pg.locator('[data-iqc=vfx]').count()==1,'spine-fracture follow-up appears for osteoporosis')
    await c('[data-act=iqNext]');t=await pg.locator('#main').inner_text()
    check('crunches' in t and 'Breathing check' in t,'rules list shows osteo + COPD rules')
    await c('[data-act=iqFinish][data-id=plan]');st=await G()
    names=[e['name'] for pl in st['plans'] if pl['split']=='My Canon Plan' for d in [pl] for e in d['exercises']]
    check(not any(x in names for x in ['Cable crunch','Reverse crunch']),'no crunches in osteoporosis plan')
    # explain sheet covers new conditions
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=explain]');t=await pg.locator('#modal').inner_text()
    check('COPD' in t and 'Osteoporosis' in t and 'Depression or anxiety' in t,'explain lists new conditions')
    await c('#modal details summary');t=await pg.locator('#modal').inner_text();check('Strong, Steady and Straight' in t or 'Pulmonary rehab' in t,'explain shows research text')
    await c('#modal [data-act=close]')
    # COPD SpO2 lock
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=start]')
    await c('[data-act=rdE][data-id="3"]');await pg.fill('[data-rd=spo2]','86');await c('[data-act=rdGo]')
    check('88%' in await pg.locator('#modal').inner_text(),'SpO2 under 88 locks the session');await c('#modal [data-act=close]')
    # heart: active+asymptomatic => go light, symptom lock
    await put(base+"S.intake.heart=true;S.intake.active=true;S.labs=null")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]')
    t=await pg.locator('#modal').inner_text();check('Get cleared first' not in t,'active heart patient is not hard-blocked (ACSM)')
    check(await pg.locator('[data-act=rdSet][data-id="chest:1"]').count()==1,'heart symptom question shown')
    await c('[data-act=rdE][data-id="3"]');await c('[data-act=rdSet][data-id="chest:1"]');await c('[data-act=rdGo]')
    check('911' in await pg.locator('#modal').inner_text(),'chest symptom locks with 911 advice');await c('#modal [data-act=close]')
    await put(base+"S.intake.heart=true;S.intake.active=false")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]');check('Get cleared first' in await pg.locator('#modal').inner_text(),'inactive heart patient must get cleared');await c('#modal [data-act=close]')
    # T1D glucose
    await put(base+"S.intake.t1d=true;S.cleared=true;S.clearedFor=JSON.stringify(['active','symptoms','heart','kidney','t2d','t1d','stroke','pad','cancer','cancerPhase','preg'].map(k=>S.intake[k]??null))")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]');await c('[data-act=rdE][data-id="3"]');await pg.fill('[data-rd=glu]','380');await c('[data-act=rdGo]')
    check('ketones' in await pg.locator('#modal').inner_text(),'T1D 380 mg/dL locks pending ketones');await c('#modal [data-act=close]')
    # ME/CFS pacing
    await put(base+"S.intake.mecfs=true")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]');await c('[data-act=rdE][data-id="2"]');await c('[data-act=rdGo]')
    check('Pacing' in await pg.locator('#modal').inner_text() or 'pacing' in await pg.locator('#modal').inner_text(),'ME/CFS low energy = rest day');await c('#modal [data-act=close]')
    # kidney: stale target cleared after profile change
    await put(base+"S.nutr={setup:true,goal:'maintain',targets:{kcal:2200,p:160,f:70,c:250},act:1.375,exp:2200}")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=intake]');await c('[data-act=iqNext]');await c('[data-act=iqSet][data-id="kidney:1"]');await c('[data-act=iqNext]');await c('[data-act=iqNext]');await c('[data-act=iqFinish][data-id=""]')
    st=await G();check(st['nutr']['targets']['p'] is None,'kidney change clears old protein target')
    # records: lab-only findings unticked + unit conversion
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=records]');await c('#modal summary')
    await pg.fill('#recTxt','Results 10/02/2026: HbA1c 53 mmol/mol. eGFR 55. Hemoglobin 121 g/L. Platelets 210,000 /uL. Glucose 6.1 mmol/L.')
    await c('[data-act=recParse]');t=await pg.locator('#modal').inner_text()
    sel=await pg.evaluate("Object.fromEntries([...document.querySelectorAll('[data-recsel]')].map(x=>[x.dataset.recsel,x.checked]))")
    check(sel.get('kidney') is False and sel.get('t2d') is False,f'lab-only findings left unticked {sel}')
    check('7.0' in t and '12.1' in t and '210' in t and '110' in t,'units converted (A1c 7.0%, Hgb 12.1, plt 210, glucose 110)')
    await pg.screenshot(path=SH+'/v12_records.png',full_page=True);await c('#modal [data-act=close]')
    # visuals
    await c('[data-act=nav][data-id=home]');await pg.screenshot(path=SH+'/v12_home.png')
    check(await pg.evaluate('document.documentElement.scrollWidth')<=375,'no horizontal scroll')
    check(not errs,f'no page errors {errs}');await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL)
  sys.exit(1 if FAIL else 0)
asyncio.run(main())
