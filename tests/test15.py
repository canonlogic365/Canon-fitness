import asyncio,sys,os
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';FAIL=[];SH=os.environ.get('SHOTS','/tmp')
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
async def main():
  F=os.path.abspath(sys.argv[1])
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':375,'height':740});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('file://'+F);c=lambda s:pg.locator(s).first.click()
    G=lambda: pg.evaluate(f"JSON.parse(localStorage.getItem('{K}'))")
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s'));(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(300)
    draft="S.plans=[{id:'p1',name:'Lower A',split:'Mine',exercises:[{name:'Barbell back squat',convention:'total',setCount:3,target:'6–8'},{name:'Leg extension',convention:'stack',setCount:3,target:'10–15'}]}];S.draft={id:'d',name:'Lower A',planId:'p1',started:new Date().toISOString(),units:'lb',notes:'',flag:false,exercises:[{name:'Barbell back squat',convention:'total',target:'6–8',sets:[{load:'185',reps:'8',rir:'2',done:true},{load:'185',reps:'7',rir:'2',done:true},{load:'185',reps:'',rir:'',done:false}]},{name:'Leg extension',convention:'stack',target:'10–15',sets:[{load:'',reps:'',rir:'',done:false},{load:'',reps:'',rir:'',done:false}]}]};S.recs={'Leg press':{load:'270',status:'up'}};"
    await put(draft);await c('[data-act=nav][data-id=train]')
    check(await pg.locator('[data-act=swapOpen]').count()==2,'swap button visible on every exercise card')
    await c('[data-act=swapOpen][data-id="0"]');t=await pg.locator('#modal').inner_text()
    check('Best swaps for you' in t and 'Same movement' in t,'smart suggestions with reasons')
    check('2 logged sets stay saved' in t,'warns that logged sets are kept')
    names=await pg.locator('#modal .swaprow b').all_inner_texts();check('Leg extension' not in names and 'Barbell back squat' not in names,'never suggests the same lift or one already in the workout')
    await c('[data-act=swapWhy][data-id="0:busy"]');t2=await pg.locator('#modal').inner_text();check('different equipment' in t2,'"Equipment busy" favors other equipment')
    await pg.screenshot(path=SH+'/v15_swap.png')
    i=names.index('Leg press') if 'Leg press' in names else 0
    await pg.locator('#modal .swaprow').filter(has_text='Leg press').first.click() if 'Leg press' in names else await pg.locator('#modal .swaprow').first.click()
    await pg.wait_for_timeout(200);st=await G();ex=st['draft']['exercises']
    check(ex[0]['name']=='Barbell back squat' and len(ex[0]['sets'])==2 and all(s['done'] for s in ex[0]['sets']),'logged squat sets preserved')
    check(ex[1].get('swappedFrom')=='Barbell back squat' and len(ex[1]['sets'])==1,'new exercise gets the remaining set')
    if ex[1]['name']=='Leg press': check(ex[1]['sets'][0]['load']=='270','load pre-filled from your recommendation')
    check(st['plans'][0]['exercises'][0]['name']=='Barbell back squat','plan unchanged by default')
    # swap untouched exercise + update plan
    await c('[data-act=swapOpen][data-id="2"]');await pg.check('#swapPlan');await pg.locator('#modal .swaprow').first.click();await pg.wait_for_timeout(200);st=await G()
    new=st['draft']['exercises'][2]['name'];check(new!='Leg extension' and len(st['draft']['exercises'])==3,'untouched exercise is replaced in place')
    check(st['plans'][0]['exercises'][1]['name']==new,'"Also use it in my plan" updates the plan')
    # knee pain: hurt ranks chain swaps
    await put("S.intake={age:45,sex:'m',ft:5,inch:10,wt:200,days:3,where:'gym',active:true,symptoms:false,heart:false,kidney:false,knee:true};"+draft.replace("Barbell back squat","Smith machine squat"))
    await c('[data-act=nav][data-id=train]');await c('[data-act=swapOpen][data-id="0"]');await c('[data-act=swapWhy][data-id="0:hurt"]');t=await pg.locator('#modal').inner_text()
    first=(await pg.locator('#modal .swaprow b').all_inner_texts())[:2];print('hurt picks',first)
    check('Joint-friendlier option' in t and 'Log pain' in t,'"It hurts" puts joint-friendly swaps first + pain log')
    # equipment mode respected
    await put("S.profile.equip='dumbbells';"+draft);await c('[data-act=nav][data-id=train]');await c('[data-act=swapOpen][data-id="0"]')
    eqs=await pg.locator('#modal .swaprow small').all_inner_texts();check(all(('Dumbbells' in x or 'Bodyweight' in x or 'Band' in x) for x in eqs) and eqs,'dumbbells-only mode filters swaps')
    # search-all still works and keeps sets
    await c('[data-act=swapLive]');await pg.wait_for_timeout(200);await pg.locator('#libRes [data-act=pick]').first.click();await pg.wait_for_timeout(200);st=await G()
    check(len(st['draft']['exercises'][0]['sets'])==2,'search-all swap also keeps logged sets')
    check(not errs,f'no page errors {errs[:3]}');await b.close()
  print('RESULT',('FAIL '+str(len(FAIL))) if FAIL else 'ALL PASS');print('ERRORS',[] if not FAIL else FAIL);sys.exit(1 if FAIL else 0)
asyncio.run(main())
