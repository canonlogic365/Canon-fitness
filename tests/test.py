import os
import asyncio,sys
from playwright.async_api import async_playwright
async def main(path):
  async with async_playwright() as p:
    b=await p.chromium.launch()
    pg=await b.new_page(viewport={'width':375,'height':740},has_touch=True,is_mobile=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    await pg.add_init_script("window.confirm=()=>{throw new Error('confirm used')};window.alert=()=>{throw new Error('alert used')}")
    await pg.goto('file://'+path)
    c=lambda sel:pg.locator(sel).first.click()
    await c('[data-act=nav][data-id=train]')
    await c('[data-act=split][data-id=home]'); await c('[data-act=loadSplit]')
    await c('[data-act=start]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s1.png',full_page=False)
    await pg.fill('[data-f=load][data-e="0"][data-s="0"]','135'); await pg.fill('[data-f=reps][data-e="0"][data-s="0"]','8')
    await c('[data-act=toggle][data-id="0:0"]')
    await c('[data-act=toggle][data-id="0:1"]')  # uses placeholder
    print('timer visible', await pg.is_visible('#timer'))
    print('set2', await pg.input_value('[data-f=load][data-e="0"][data-s="1"]'), await pg.input_value('[data-f=reps][data-e="0"][data-s="1"]'))
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s2.png')
    await c('[data-act=swapOpen][data-id="1"]'); await pg.locator('#modal .swaprow').first.click(); await pg.wait_for_timeout(200)
    await c('.livebar [data-act=nav][data-id=home]')
    print('banner', await pg.is_visible('.resume'))
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s3.png')
    await c('.resume [data-act=nav]')
    await c('.livebar [data-act=finish]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s4.png')
    await c('[data-act=saveWorkout]'); print('summary', await pg.locator('#modal').inner_text()); await c('#modal [data-act=close]')
    print('sessions', await pg.evaluate("JSON.parse(localStorage.getItem('canon-fitness-pro-v2')).sessions.length"))
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s5.png',full_page=True)
    # discard flow
    await c('[data-act=nav][data-id=train]'); await c('[data-act=blank]'); await c('[data-act=finish]'); await c('[data-act=discard]'); await c('[data-act=ok]')
    print('draft after discard', await pg.evaluate("JSON.parse(localStorage.getItem('canon-fitness-pro-v2')).draft"))
    for t in ['progress','more','fuel','home']:
      await c(f'[data-act=nav][data-id={t}]')
    await c('[data-act=nav][data-id=recover]'); await c('[data-act=ci][data-id="energy:4"]'); await pg.fill('[data-ci=sleep]','7'); await c('[data-act=checkin]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s6.png')
    await c('[data-act=nav][data-id=home]'); await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/s7.png')
    w=await pg.evaluate("document.documentElement.scrollWidth"); print('scrollWidth',w)
    print('ERRORS',errs)
    await b.close()
asyncio.run(main(sys.argv[1]))
