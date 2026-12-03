import os
import asyncio,sys,json
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':375,'height':740});errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'fonts.g' not in m.text and errs.append(m.text))
    await pg.goto('file://'+os.path.abspath(sys.argv[1]));c=lambda s:pg.locator(s).first.click()
    # seed: 3 past bench sessions over 3 weeks of 3x/week -> streak 3, also habits/nutrition
    await pg.evaluate("""()=>{const S=JSON.parse(localStorage.getItem('canon-fitness-pro-v2'));const now=Date.now(),D=864e5;S.sessions=[];
     for(let w=4;w>=1;w--)for(let k=0;k<3;k++){const t=new Date(now-(w*7-k*2)*D);const iso=t.toISOString();S.sessions.push({id:'s'+w+k,name:'Upper A',started:new Date(t-36e5).toISOString(),ended:iso,units:'lb',exercises:[{name:'Smith machine bench press',sets:[{load:String(95+(4-w)*5),reps:'10',rir:'2'},{load:'95',reps:'10',rir:'2'}]},{name:'Lat pulldown',sets:[{load:'100',reps:'12',rir:'2'}]}]})}
     S.profile.planDays=3;localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(S))}""")
    await pg.reload();await pg.wait_for_timeout(400)
    print('tabs',await pg.locator('#nav button').all_inner_texts())
    print('rings',await pg.locator('.ringbtn').all_inner_texts())
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v9_home.png',full_page=True)
    await c('#fab');print('fab sheet',await pg.locator('#modal').inner_text());await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v9_fab.png')
    await c('[data-act=fabWeight]');await pg.fill('#fwIn','182');await c('[data-act=fabWSave]')
    print('weight',await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('canon-fitness-pro-v2')).weights)"))
    # quick workout with PR
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]')
    print('fab hidden live',await pg.locator('#fab').is_hidden())
    await pg.evaluate("""()=>{const S=JSON.parse(localStorage.getItem('canon-fitness-pro-v2'));S.draft.exercises=[{name:'Smith machine bench press',target:'8-12',sets:[{load:'140',reps:'10',rir:'1',done:false},{load:'',reps:'',rir:'',done:false}]}];localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(S))}""");await pg.reload();await pg.wait_for_timeout(300)
    await c('[data-act=toggle][data-id="0:0"]');await pg.wait_for_timeout(150)
    print('celebrate',await pg.locator('.celebrate').inner_text(),'| prtag',await pg.locator('.prtag').count())
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v9_pr.png')
    await pg.wait_for_timeout(2400)
    await c('.livebar [data-act=finish]');await c('[data-act=saveWorkout]');await pg.wait_for_timeout(500)
    print('summary:',(await pg.locator('#modal').inner_text()).replace('\n',' | '))
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v9_summary.png')
    print('miles',await pg.evaluate("JSON.parse(localStorage.getItem('canon-fitness-pro-v2')).miles"))
    await pg.wait_for_timeout(2400);await c('#modal [data-act=close]')
    await c('[data-act=nav][data-id=progress]');await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v9_progress.png',full_page=True)
    await pg.select_option('#liftSel','Lat pulldown');print('sel',await pg.locator('#liftSel').input_value())
    print('mbar',await pg.locator('.mbar').all_inner_texts())
    await c('[data-act=nav][data-id=more]');print('me has coach',await pg.locator('text=Make it adaptive').count())
    await c('[data-act=nav][data-id=home]');await c('[data-act=nav][data-id=recover]');print('recover',await pg.locator('h2').first.inner_text())
    print('scrollWidth',await pg.evaluate('document.documentElement.scrollWidth'));print('ERRORS',errs);await b.close()
asyncio.run(main())
