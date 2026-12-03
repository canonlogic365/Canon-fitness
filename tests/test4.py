import os
import asyncio,sys,json
from playwright.async_api import async_playwright
SEED="""(()=>{const D=864e5,dk=d=>{const x=new Date(d);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};
const st={v:2,profile:{units:'lb',rest:90,rir:false,wake:false},plans:[],sessions:[],checkins:[],draft:null,timer:null,mobility:{},intake:{age:40,wt:200,ft:5,inch:10,sex:'m',days:3,where:'home',active:true,symptoms:false,heart:false,kidney:false},nutr:{setup:false},foods:[],flog:{},weights:{},habits:[{id:'h1',key:'protein',cue:'x',target:5,started:new Date().toISOString()}],hlog:{},reviews:[],recs:{},stalls:{},pain:{},cycleStart:null,deloadUntil:null,cleared:false};
// 20 days history: eat 2300/day, weight drops ~0.15 lb/day with noise
for(let i=20;i>=1;i--){const k=dk(Date.now()-i*D);st.flog[k]=[{name:'Day',kcal:2300,p:180,c:200,f:80}];st.weights[k]=+(203-0.15*(20-i)+(Math.sin(i)*1.2)).toFixed(1)}
localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(st))})()"""
async def main(path):
  async with async_playwright() as p:
    b=await p.chromium.launch()
    pg=await b.new_page(viewport={'width':375,'height':740},has_touch=True,is_mobile=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    await pg.goto('file://'+path); await pg.evaluate(SEED); await pg.reload()
    c=lambda sel:pg.locator(sel).first.click()
    st=lambda: pg.evaluate("JSON.parse(localStorage.getItem('canon-fitness-pro-v2'))")
    await c('[data-act=nav][data-id=fuel]'); await c('[data-act=nSetup]')
    await c('[data-act=nsSet][data-id="screen:no"]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/n1.png',full_page=True)
    await c('[data-act=nsSave]')
    s=await st(); print('setup', s['nutr']['exp'], s['nutr']['targets'])
    await c('[data-act=nQuick]'); await pg.fill('#qN','Chicken bowl'); await pg.fill('#qK','650'); await pg.fill('#qP','55'); await pg.check('#qS'); await c('[data-act=qGo]')
    await c('[data-act=nFoods]'); await c('[data-act=fAdd]')
    await pg.fill('#wIn','199.4'); await c('[data-act=wSave]')
    s=await st(); print('today log', len(s['flog'][list(sorted(s['flog']))[-1]]), 'foods', len(s['foods']))
    # force check-in due
    await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('canon-fitness-pro-v2'));s.nutr.lastCheck='2020-01-01';localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(s))})()"); await pg.reload()
    await c('[data-act=nav][data-id=fuel]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/n2.png',full_page=True)
    await c('[data-act=nCheck]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/n3.png',full_page=True)
    await c('[data-act=nApply]')
    s=await st(); print('after check', s['nutr']['exp'], s['nutr']['targets'])
    await c('[data-act=nCopy]')
    s=await st(); print('copy ok', len(s['flog'][sorted(s['flog'])[-1]]))
    # protein habit auto
    await c('[data-act=nav][data-id=home]'); print('protein habit on', await pg.locator('.habit.on').count())
    # no-numbers + pregnancy lock
    await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('canon-fitness-pro-v2'));s.intake.sex='f';s.intake.preg='pregnant';s.intake.pregWeek=20;localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(s))})()"); await pg.reload()
    await c('[data-act=nav][data-id=fuel]'); await c('[data-act=nSetup]'); await c('[data-act=nsSet][data-id="screen:yes"]')
    print('helpline shown', await pg.locator('text=866-662-1235').count())
    await c('[data-act=nsSave]'); s=await st(); print('preg targets', s['nutr']['targets'], 'noNumbers', s['nutr']['noNumbers'])
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/n4.png',full_page=True)
    print('calories hidden', await pg.locator('text=Calories').count()==0)
    print('scrollWidth', await pg.evaluate("document.documentElement.scrollWidth"))
    print('ERRORS',errs)
    await b.close()
asyncio.run(main(sys.argv[1]))
