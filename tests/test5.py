import os
import asyncio,sys,json
from playwright.async_api import async_playwright
USDA={"foods":[{"description":"Chicken, broilers or fryers, breast, meat only, cooked, roasted","dataType":"SR Legacy","foodNutrients":[{"nutrientNumber":"203","nutrientName":"Protein","value":31.0,"unitName":"G"},{"nutrientNumber":"204","nutrientName":"Total lipid (fat)","value":3.57,"unitName":"G"},{"nutrientNumber":"205","nutrientName":"Carbohydrate, by difference","value":0,"unitName":"G"},{"nutrientNumber":"208","nutrientName":"Energy","value":165,"unitName":"KCAL"}]}]}
OFFS={"hits":[{"code":"123"},{"code":"0123456789012"}],"products":[{"code":"123","product_name":"Greek Yogurt Plain","brands":"Fage","serving_quantity":170,"serving_size":"170 g","nutriments":{"energy-kcal_100g":59,"proteins_100g":10,"carbohydrates_100g":3.6,"fat_100g":0.4}}]}
OFFP={"status":1,"product":{"code":"0123456789012","product_name":"Protein Bar","brands":"Quest","serving_quantity":60,"serving_size":"1 bar (60 g)","nutriments":{"energy-kcal_100g":330,"proteins_100g":33,"carbohydrates_100g":38,"fat_100g":13}}}
SEED="""(()=>{const st={v:2,profile:{units:'lb',rest:90},plans:[],sessions:[],checkins:[],draft:null,timer:null,mobility:{},intake:{age:40,wt:200,ft:5,inch:10,sex:'m',days:3},nutr:{setup:true,goal:'lose',rate:.0075,proteinMode:'research',exp:2500,targets:{kcal:1800,p:180,f:50,c:150,rate:-.0075}},foods:[],flog:{},weights:{},habits:[],hlog:{},reviews:[],recs:{},stalls:{},pain:{}};localStorage.setItem('canon-fitness-pro-v2',JSON.stringify(st))})()"""
async def main(path):
  async with async_playwright() as p:
    b=await p.chromium.launch()
    ctx=await b.new_context(viewport={'width':375,'height':740},has_touch=True,is_mobile=True)
    pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    hdr={'Access-Control-Allow-Origin':'*','content-type':'application/json'}
    await pg.route('https://api.nal.usda.gov/**',lambda r:r.fulfill(status=200,headers=hdr,body=json.dumps(USDA)))
    await pg.route('https://search.openfoodfacts.org/**',lambda r:r.fulfill(status=200,headers=hdr,body=json.dumps(OFFS)))
    await pg.route('https://world.openfoodfacts.org/api/**',lambda r:r.fulfill(status=200,headers=hdr,body=json.dumps(OFFP)))
    await pg.route('https://unpkg.com/**',lambda r:r.abort())
    await pg.goto('file://'+path); await pg.evaluate(SEED); await pg.reload()
    c=lambda sel:pg.locator(sel).first.click()
    st=lambda: pg.evaluate("JSON.parse(localStorage.getItem('canon-fitness-pro-v2'))")
    await c('[data-act=nav][data-id=fuel]'); await c('[data-act=fSearch]')
    await pg.fill('#fqIn','chicken'); await pg.press('#fqIn','Enter'); await pg.wait_for_timeout(400)
    print('results', await pg.locator('[data-act=fqPick]').count())
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/f1.png',full_page=True)
    await c('[data-act=fqPick][data-id="0"]'); await c('[data-act=amSet][data-id="113"]')
    await pg.screenshot(path=os.environ.get('SHOTS','/tmp')+'/f2.png',full_page=True)
    await c('[data-act=amLog]')
    s=await st(); k=sorted(s['flog'])[-1]; print('logged', s['flog'][k])
    # barcode manual
    await c('[data-act=scan]'); await pg.wait_for_timeout(300)
    print('scan msg', await pg.locator('#scanMsg').inner_text())
    await pg.fill('#bcIn','0123456789012'); await c('[data-act=bcGo]'); await pg.wait_for_timeout(300)
    print('amount title', await pg.locator('#sheet h2').inner_text())
    await pg.fill('#amG','60'); await pg.check('#amSave'); await c('[data-act=amLog]')
    s=await st(); print('bar logged', s['flog'][k][-1], 'saved foods', len(s['foods']))
    # offline path
    await pg.unroute('https://api.nal.usda.gov/**'); await pg.unroute('https://search.openfoodfacts.org/**')
    await pg.route('https://api.nal.usda.gov/**',lambda r:r.abort()); await pg.route('https://world.openfoodfacts.org/**',lambda r:r.abort())
    await c('[data-act=fSearch]'); await pg.fill('#fqIn','rice'); await c('[data-act=fqGo]'); await pg.wait_for_timeout(300)
    print('offline msg', await pg.locator('#sheet .flag').inner_text())
    print('scrollWidth', await pg.evaluate("document.documentElement.scrollWidth"))
    print('ERRORS',errs)
    await b.close()
asyncio.run(main(sys.argv[1]))
