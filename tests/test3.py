import os
import asyncio,sys,json
from playwright.async_api import async_playwright
SEED="""
(()=>{const now=Date.now(),D=864e5,s=[];
const ws=new Date();ws.setHours(0,0,0,0);ws.setDate(ws.getDate()-((ws.getDay()+6)%7));
// weeks back 1..6: 3 sessions each, except week 3 (missed -> freeze)
for(let w=2;w<=7;w++){if(w===5)continue;for(let k=0;k<3;k++){const d=new Date(ws.getTime()-w*7*D+ (k*2+1)*D);s.push({id:'s'+w+k,name:'Home Upper',started:d.toISOString(),ended:new Date(d.getTime()+36e5).toISOString(),units:'lb',exercises:[{name:'Smith machine bench press',sets:[{load:100,reps:10,rir:''}]}]})}}
const st={v:2,profile:{units:'lb',rest:90,rir:false,wake:false,goal:'',phase:''},plans:[{id:'p1',name:'Home Upper',split:'My Canon Plan',exercises:[{name:'Smith machine bench press',setCount:3,target:'8–12'},{name:'One-arm dumbbell row',setCount:3,target:'8–12'},{name:'Face pull',setCount:2,target:'12–15'},{name:'Dumbbell curl',setCount:2,target:'8–12'},{name:'Rope triceps pushdown',setCount:2,target:'8–12'}]}],sessions:s,checkins:[{id:'c1',time:new Date().toISOString(),sleep:'7.5',steps:'9000',energy:4}],draft:null,timer:null,mobility:{},intake:{age:40,wt:200,ft:5,inch:10,days:3,where:'home',active:true,symptoms:false,heart:false},habits:[],hlog:{},reviews:[],recs:{},stalls:{},pain:{},cycleStart:null,deloadUntil:null,cleared:false};
localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(st))})()
"""
async def main(path):
  async with async_playwright() as p:
    b=await p.chromium.launch()
    pg=await b.new_page(viewport={'width':375,'height':740},has_touch=True,is_mobile=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    await pg.goto('file://'+path); await pg.evaluate(SEED); await pg.reload()
    c=lambda sel:pg.locator(sel).first.click()
    st=lambda: pg.evaluate("JSON.parse(localStorage.getItem('canon-fitness-pro-v2'))")
    print('streak text', await pg.locator('.strip .stat').first.inner_text(), 'missedTwice card', await pg.locator('text=Pick it back up').count())
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/h1.png',full_page=True)
    await c('[data-act=habitSetup]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/h2.png',full_page=True)
    await pg.check('[data-hk=water]')
    print('flag >3', await pg.locator('#sheet .flag').count())
    await pg.uncheck('[data-hk=water]')
    await pg.fill('[data-hcue=protein]','After I start dinner prep')
    await c('[data-act=habitSave]')
    s=await st(); print('habits', [(h['key'],h['cue'],h['target']) for h in s['habits']])
    await c('[data-act=habitTog]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/h3.png',full_page=True)
    print('protein today', await pg.locator('.habit.on').count(), '(sleep+steps auto from check-in expected)')
    await c('[data-act=miniStart]'); await c('[data-act=rdE][data-id="4"]'); await c('[data-act=rdGo]')
    d=(await st())['draft']; print('mini', d['name'], [len(e['sets']) for e in d['exercises']])
    await pg.fill('[data-f=load][data-e="0"][data-s="0"]','100'); await pg.fill('[data-f=reps][data-e="0"][data-s="0"]','10'); await c('[data-act=toggle][data-id="0:0"]')
    await c('.livebar [data-act=finish]'); await c('[data-act=saveWorkout]'); print('summary', await pg.locator('#modal').inner_text()); await c('#modal [data-act=close]')
    await c('[data-act=nav][data-id=home]')
    # force review due by setting review day to today
    await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('canon-fitness-pro-v2'));s.profile.reviewDay=new Date().getDay();localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(s))})()"); await pg.reload()
    print('review card', await pg.locator('[data-act=review]').count())
    await c('[data-act=review]')
    await c('[data-act=rvB][data-id=Energy]')
    await pg.select_option('#rvH', index=1)
    await pg.fill('#rvCue','After I drop the kids off, I walk 20 min')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/h4.png',full_page=True)
    await c('[data-act=reviewSave]')
    s=await st(); print('review', s['reviews'][-1]['score'], s['reviews'][-1]['blocker'], [h['cue'] for h in s['habits']])
    print('review card gone', await pg.locator('[data-act=review]').count()==0)
    await c('[data-act=nav][data-id=progress]'); await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/h5.png',full_page=True)
    await c('[data-act=nav][data-id=more]'); await pg.select_option('[data-set=planDays]','4')
    s=await st(); print('planDays', s['profile'].get('planDays'))
    print('scrollWidth', await pg.evaluate("document.documentElement.scrollWidth"))
    print('ERRORS',errs)
    await b.close()
asyncio.run(main(sys.argv[1]))
