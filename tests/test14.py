import asyncio,sys,os,re
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';FAIL=[]
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
async def main():
  F=os.path.abspath(sys.argv[1]);src=open(F,encoding='utf-8').read()
  # P2 version checker parses full semver
  rx=re.search(r"h\.match\(/(.*?)/\)",src).group(1).replace('\\\\','\\');ver=re.search(r"const APP_VER='([^']+)'",src).group(1)
  m=re.search(rx.replace('(?:','(?:'),src);check(m and m.group(1)==ver,f'update checker reads full version ({m.group(1) if m else None} == {ver})')
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={'width':375,'height':740});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('file://'+F);c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(300)
    base="S.intake={age:60,sex:'f',ft:5,inch:4,wt:140,days:3,where:'gym',exp:'some',active:true,symptoms:false,heart:false,kidney:false};"
    # P1 no PR across a pause via lap fallback
    h=804.672
    r=await pg.evaluate(f"fastestMile(null,[{{ms:200000,m:{h},seg:0}},{{ms:400000,m:{2*h},seg:1,cut:true}}])");check(r is None,'half mile before + half mile after a pause is NOT a mile PR')
    r=await pg.evaluate(f"fastestMile(null,[{{ms:200000,m:{h},seg:0}},{{ms:400000,m:{2*h},seg:0}}])");check(r is not None and round(r/1000)==400,'two halves in the same segment still count')
    r=await pg.evaluate(f"fastestMile([[29.4,-98.5,0],[29.4072,-98.5,200000],[29.4073,-98.5,200100,1],[29.4145,-98.5,400000]],[{{ms:200000,m:{h},seg:0}},{{ms:400000,m:{2*h},seg:1,cut:true}}])");check(r is None,'GPS session: lap fallback never bypasses segment breaks')
    # P2 route segments
    n=await pg.evaluate("(routeSvg([[29.4,-98.5],[29.401,-98.5],[29.402,-98.501,1],[29.403,-98.501]],100,60).match(/<polyline/g)||[]).length");check(n==2,'route draws separate segments across a pause (2 lines)')
    # P2 COPD target validation
    await put(base+"S.intake.copd=true")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=intake]');await c('[data-act=iqNext]');await c('[data-act=iqNext]')
    await c('#main details summary') if await pg.locator('#main details:not([open]) summary').count() else None
    await pg.fill('[data-iq=spo2Target]','70');await c('[data-act=iqNext]');await c('[data-act=iqFinish][data-id=""]');await pg.wait_for_timeout(300)
    st=await G();check(st['intake'].get('spo2Target') in (None,''),'invalid oxygen target (70%) is rejected')
    await put(base+"S.intake.copd=true;S.intake.spo2Target='70'")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]');await c('[data-act=rdE][data-id="3"]');await pg.fill('[data-rd=spo2]','89');await c('[data-act=rdGo]')
    t=await pg.locator('#modal').inner_text();check('below' not in t,'a stored out-of-range target falls back to 88% (89% is allowed)')
    if await pg.locator('#modal [data-act=close]').count(): await c('#modal [data-act=close]')
    if (await G())['draft']: await put("S.draft=null")
    # P2 osteoporosis captures real restrictions
    await put(base+"S.intake.osteo=true;S.intake.osteoPT=true;S.intake.oNoOverhead=true;S.intake.oMaxLb='50';S.intake.oNoImpact=true;S.intake.oNote='no lunges'")
    r=await pg.evaluate("(()=>{const r=rules();return{b:[...r.banned],mx:r.maxLb,n:r.notes.join(' ')}})()")
    check('overhead' in r['b'] and r['mx']==50 and 'no lunges' in r['n'],'clinician limits applied (no overhead, 50 lb max, note shown)')
    t=await pg.evaluate("cardioAdvice().tag.run?cardioAdvice().tag.run.why:''");check('no impact' in t.lower(),'no-impact limit flags running')
    await put(base+"S.intake.osteo=true;S.intake.osteoPT=true")
    n=await pg.evaluate("rules().notes.join(' ')");check('none are entered yet' in n,'acknowledged-but-empty limits are called out, not implied')
    check(not errs,f'no page errors {errs[:3]}');await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL);sys.exit(1 if FAIL else 0)
asyncio.run(main())
