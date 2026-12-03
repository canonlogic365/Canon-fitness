import os
import asyncio,sys,json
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
    # 1 missing measurements blocks nutrition
    await c('#fab');await c('[data-act=close]')
    await c('[data-act=nav][data-id=fuel]');await c('[data-act=nSetup]')
    print('missing flag:',(await pg.locator('#modal .flag').first.inner_text())[:60]);await c('[data-act=nsSave]');print('setup blocked', not (await G())['nutr'].get('setup'))
    await c('#modal [data-act=close]')
    # 2 kidney: protein from care team
    await put("S.intake={age:50,wt:200,ft:5,inch:10,sex:'m',days:5,where:'gym',active:true,symptoms:false,heart:false,kidney:true};S.cleared=true")
    await c('[data-act=nav][data-id=fuel]');await c('[data-act=nSetup]');print('kidney input',await pg.locator('#nsPC').count());await pg.fill('#nsPC','60');await c('[data-act=nsSave]')
    print('kidney protein target',(await G())['nutr']['targets']['p'])
    # 3 clearance: kidney+not active => clear? test with cleared false
    await put("S.cleared=false;S.intake.active=false")
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]')
    print('gate:',await pg.locator('#modal h2').inner_text());await c('#modal [data-act=close]')
    await c('[data-act=nav][data-id=more]');await c('[data-act=cleared]');print('confirm:',await pg.locator('#modal h2').inner_text());await c('[data-act=ok]');print('cleared',(await G())['cleared'])
    # 4 hybrid plan built for 5 days
    await put("S.intake.active=true");await c('[data-act=nav][data-id=more]');await c('#main [data-act=intake]')
    for _ in range(3): await c('[data-act=iqNext]')
    await c('[data-act=iqFinish][data-id=plan]');st=await G();print('5-day plan',[x['name'] for x in st['plans'] if x['split']=='My Canon Plan'])
    # 5 progression: incomplete + big jump
    await put("""S.sessions=[];S.recs={};S.draft={id:'d',name:'T',started:new Date().toISOString(),units:'lb',notes:'',flag:false,exercises:[
      {name:'Lat pulldown',convention:'stack',target:'8–12',sets:[{load:'100',reps:'12',rir:'3',done:true},{load:'',reps:'',rir:'',done:false},{load:'',reps:'',rir:'',done:false}]},
      {name:'Dumbbell lateral raise',convention:'per hand',target:'12–15',sets:[{load:'15',reps:'15',rir:'3',done:true},{load:'15',reps:'15',rir:'3',done:true}]},
      {name:'Push-up',convention:'bodyweight',target:'8–12',sets:[{load:'',reps:'12',rir:'3',done:true}]}]}""")
    await c('[data-act=nav][data-id=train]');await c('.livebar [data-act=finish]');await c('[data-act=saveWorkout]')
    st=await G();print('incomplete:',st['recs']['Lat pulldown']['status'],'|',st['recs']['Lat pulldown']['note'])
    print('big jump:',st['recs']['Dumbbell lateral raise']['status'],'|',st['recs']['Dumbbell lateral raise']['note'])
    print('summary volume line:',[l for l in (await pg.locator('#modal').inner_text()).split('\n') if l.strip()][4:8]);await c('#modal [data-act=close]')
    # 6 equipment + checkin cut
    today=await pg.evaluate("new Date().toISOString()")
    await put(f"S.profile.equip='dumbbells';S.checkins=[{{id:'c',time:'{today}',sleep:'5',energy:2,sore:4,stress:3,notes:''}}];S.snooze=null")
    print('alerts',await pg.locator('.alert b').all_inner_texts())
    await c('[data-act=nav][data-id=train]');await c('#main [data-act=start]')
    if await pg.locator('[data-act=rdGo]').count(): await c('[data-act=rdE][data-id="3"]');await c('[data-act=rdGo]')
    st=await G();print('equip swapped',[(e['name'],len(e['sets'])) for e in st['draft']['exercises']]);print('notes',st['draft']['notes2'])
    await c('.livebar [data-act=finish]');await c('[data-act=discard]');await c('[data-act=ok]')
    # 7 not today
    await put("S.profile.equip='full'");await c('[data-act=nav][data-id=home]');await c('[data-act=notToday]');await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v10_nottoday.png');await c('[data-act=snooze]')
    print('snoozed card:',await pg.locator('.nextup h1').inner_text());await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v10_home.png',full_page=True)
    # 8 cues
    await c('[data-act=nav][data-id=train]');await c('[data-act=blank]');await pg.wait_for_timeout(150)
    if await pg.locator('[data-act=rdGo]').count(): await c('[data-act=rdE][data-id="3"]');await c('[data-act=rdGo]')
    await put("S.draft.exercises=[{name:'Romanian deadlift',convention:'total',target:'8–12',sets:[{load:'',reps:'',rir:'',done:false}]}]")
    await c('[data-act=nav][data-id=train]');await c('[data-act=cues]');print('cues:',(await pg.locator('#modal').inner_text()).replace('\n',' | ')[:260]);print('yt href',await pg.locator('#modal a').get_attribute('href'))
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v10_cues.png');await c('#modal [data-act=close]');await c('.livebar [data-act=finish]');await c('[data-act=discard]');await c('[data-act=ok]')
    # 9 records parse via paste
    await c('[data-act=nav][data-id=more]');await c('#main [data-act=records]');await c('#modal summary')
    await pg.fill('#recTxt','Patient seen for follow-up. Assessment: Essential hypertension. Type 2 diabetes mellitus. Meds: metoprolol 25 mg, glipizide 5 mg. BP 168/102. Hemoglobin A1c 7.4 %. eGFR 52 mL/min. Platelets 210 K/uL. Hemoglobin 13.1 g/dL. LDL 131 mg/dL')
    await c('[data-act=recParse]');print('records:',(await pg.locator('#modal').inner_text()).replace('\n',' | ')[:700]);await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/v10_records.png',full_page=True)
    await c('[data-act=recApply]');st=await G();print('tab intake?',await pg.locator('.steps').count(),'labs',st.get('labs'))
    print('iq kidney/htn/t2d/betab/insulin',await pg.evaluate("[...document.querySelectorAll('.opt .on')].map(x=>x.textContent).join(',')"))
    print('scrollWidth',await pg.evaluate('document.documentElement.scrollWidth'));print('ERRORS',errs);await b.close()
asyncio.run(main())
