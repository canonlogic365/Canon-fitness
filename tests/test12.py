import asyncio,sys,os,datetime
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';FAIL=[]
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
async def main():
  F=os.path.abspath(sys.argv[1]);root=os.path.dirname(F)
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={'width':375,'height':740});await ctx.grant_permissions(['clipboard-read','clipboard-write'])
    pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('file://'+F);c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(250)
    base="S.intake={age:40,sex:'m',ft:5,inch:10,wt:200,days:4,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};"
    # B: default cardio target
    await put(base);check(await pg.evaluate("cardioAdvice().week")==150,'healthy profile: weekly cardio target = 150')
    await put(base+"S.intake.mecfs=true");check(await pg.evaluate("cardioAdvice().week")==0,'ME/CFS: no cardio target (intentional)')
    # A: Health dates
    old=(datetime.date.today()-datetime.timedelta(days=10));oldS=old.strftime('%b %-d, %Y')+' at 7:05 AM';oldK=old.isoformat()
    stale=(datetime.date.today()-datetime.timedelta(days=30)).strftime('%b %-d, %Y')+' at 6:00 AM'
    await put(base)
    await pg.evaluate(f"navigator.clipboard.writeText('steps=6000\\nweight=201.4\\nweightDate={oldS}\\nrhr=61\\nrhrDate={stale}')")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=health]');await c('[data-act=hkPaste]');await pg.wait_for_timeout(400);st=await G()
    today=datetime.date.today().isoformat()
    check(st['weights'].get(oldK)==201.4 and today not in st['weights'],f'old weigh-in saved under its real date ({oldK}), not today')
    check(st['hk'].get('rhr') in (None,) ,'resting HR older than 14 days is skipped')
    await put(base+"S.weights={};S.hk={last:null,steps:{},sleep:{},rhr:null}");await pg.evaluate("navigator.clipboard.writeText('steps=7000 weight=199')")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=health]');await c('[data-act=hkPaste]');await pg.wait_for_timeout(400);st=await G()
    check(not st['weights'],'weight with no measurement date is not logged as today')
    check(7000 in st['hk']['steps'].values(),'steps still import (they are today’s total)')
    t=await pg.evaluate("document.querySelector('#sheet')?document.querySelector('#sheet').innerText:''")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=health]');await c('#modal details summary');t=await pg.locator('#modal').inner_text();check('weightDate=' in t and 'Start Date' in t,'Shortcut instructions include measurement dates')
    await c('#modal [data-act=close]')
    # C1: COPD prescribed target
    await put(base+"S.intake.copd=true;S.intake.spo2Target='92'")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]');await c('[data-act=rdE][data-id="3"]');await pg.fill('[data-rd=spo2]','90');await c('[data-act=rdGo]')
    t=await pg.locator('#modal').inner_text();check('92%' in t and 'Do not change your oxygen settings' in t,'COPD: uses care-team target (92%) and never advises changing oxygen')
    await c('#modal [data-act=close]')
    # C2: osteoporosis individualization
    await put(base+"S.intake.osteo=true;S.intake.vfx=true;S.intake.osteoPT=true")
    r=await pg.evaluate("(()=>{const r=rules();return{b:[...r.banned],ju:r.jumpU,n:r.notes.join(' ')}})()")
    check('spinal' in r['b'] and 'flexion' in r['b'] and r['ju']<=0.0125,'spine fracture: no loaded spine/rounding, smaller jumps')
    check('follow their advice' in r['n'] and 'physio' in r['n'],'clinician limits take priority; physio plan advised')
    # D: every demo image exists in the repo
    import json,re;src=open(F,encoding='utf-8').read();m=re.search(r'const DEMO=(\{.*?\});\n',src,re.S);paths=[i for v in json.loads(m.group(1)).values() for i in v['i']]
    missing=[x for x in paths if not os.path.exists(os.path.join(root,'demos',x))]
    if os.path.exists(os.path.join(root,'demos')): check(not missing,f'all {len(set(paths))} demo images present in repo {missing[:3]}')
    else: print('SKIP demo image check (no demos/ folder next to this build)')
    check(not errs,f'no page errors {errs[:3]}');await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL);sys.exit(1 if FAIL else 0)
asyncio.run(main())
