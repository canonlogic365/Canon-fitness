import os
import asyncio,sys
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':375,'height':740});errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'fonts.g' not in m.text and errs.append(m.text))
    await pg.goto('file://'+os.path.abspath(sys.argv[1]));c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(250)
    # negation + family history + dates
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=records]');await c('#modal summary')
    await pg.fill('#recTxt','Visit 03/14/2026. PMH: Essential hypertension. No history of cancer. Denies diabetes. Family history: mother with breast cancer. Labs 03/10/2026: eGFR 48 mL/min, Platelets 180, Hemoglobin A1c 5.9 %. BP 142/88.')
    await c('[data-act=recParse]');txt=await pg.locator('#modal').inner_text();print('records:',txt.replace('\n',' | ')[:900])
    print('checked flags',await pg.evaluate("[...document.querySelectorAll('[data-recsel]')].map(x=>x.dataset.recsel+':'+x.checked).join(',')"))
    await c('[data-act=recApply]')
    print('labs',(await G()).get('labs'));print('step text',(await pg.locator('#main h2').first.inner_text()))
    for k in ['active:1','symptoms:0','heart:0']: await c(f'[data-act=iqSet][data-id="{k}"]')
    print('kidney preset on?',await pg.locator('[data-act=iqSet][data-id="kidney:1"].on').count())
    if not await pg.locator('[data-act=iqSet][data-id="kidney:1"].on').count(): await c('[data-act=iqSet][data-id="kidney:1"]')
    for _ in range(2): await c('[data-act=iqNext]')
    await c('[data-act=iqFinish][data-id=plan]')
    # explain sheet
    await put("S.intake.age=58;S.intake.sex='m';S.intake.ft=5;S.intake.inch=10;S.intake.wt=230;S.intake.active=true;S.intake.symptoms=false;S.intake.heart=false;S.intake.t2d=true;S.intake.days=5")
    print('alert',await pg.locator('.alert b').all_inner_texts())
    await c('[data-act=explainSeen]');t=await pg.locator('#modal').inner_text();print('explain:',t.replace('\n',' | ')[:1100])
    await c('#modal details summary');await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v11_explain.png',full_page=True)
    await c('[data-act=docCopy]');await pg.wait_for_timeout(200);print('doc sheet',await pg.locator('#modal textarea').count(),'toast',await pg.locator('.toast').count())
    if await pg.locator('#modal textarea').count(): print((await pg.locator('#modal textarea').input_value())[:500])
    # clearance reset when answers change
    await put("S.cleared=true;S.clearedFor=JSON.stringify(['active','symptoms','heart','kidney','t2d','cancer','cancerPhase','preg'].map(k=>S.intake[k]??null))")
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=intake]');await c('[data-act=iqNext]');await c('[data-act=iqSet][data-id="heart:1"]');await c('[data-act=iqNext]');await c('[data-act=iqNext]');await c('[data-act=iqFinish][data-id=plan]')
    print('cleared after change',(await G())['cleared'])
    # kidney protein null
    await put("S.nutr={setup:true,goal:'maintain',targets:{kcal:2400,p:180,f:70,c:300},act:1.375,exp:2400}")
    st=await G();print('kidney stale p ->',st['nutr']['targets']['p']);await c('[data-act=nav][data-id=fuel]');print('fuel hint',(await pg.locator('#main .hint').first.inner_text())[:90])
    print('home ring',await pg.locator('.ringbtn').nth(1).inner_text() if await pg.locator('.ringbtn').count() else 'n/a')
    # big increment: reps hi+3
    await put("""S.recs={};S.draft={id:'d',name:'T',started:new Date().toISOString(),units:'lb',notes:'',flag:false,exercises:[{name:'Dumbbell lateral raise',convention:'per hand',target:'12–15',sets:[{load:'15',reps:'18',rir:'3',done:true},{load:'15',reps:'18',rir:'3',done:true}]}]}""")
    await c('[data-act=nav][data-id=train]');await c('.livebar [data-act=finish]');await c('[data-act=saveWorkout]');st=await G();print('outgrown:',st['recs']['Dumbbell lateral raise'])
    print('scrollWidth',await pg.evaluate('document.documentElement.scrollWidth'));print('ERRORS',errs);await b.close()
asyncio.run(main())
