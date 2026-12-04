# v1.6 Ask Coach: Claude API is mocked (no real key, no cost).
import asyncio,sys,os,json
from playwright.async_api import async_playwright
K='canon-fitness-pro-v2';FAIL=[];SH=os.environ.get('SHOTS','/tmp')
FAKE='sk-ant-api03-TESTKEY-not-real-0000'
def check(c,m):
  print(('PASS ' if c else 'FAIL ')+m)
  if not c: FAIL.append(m)
def sse(text,inp=3200,out=120,cr=0,stop='end_turn'):
  # like the real API on Sonnet 5.5: a thinking block (text omitted) comes first, then the answer
  ev=[{'type':'message_start','message':{'usage':{'input_tokens':inp,'cache_read_input_tokens':cr,'cache_creation_input_tokens':0,'output_tokens':1}}},
      {'type':'content_block_start','index':0,'content_block':{'type':'thinking','thinking':''}},{'type':'content_block_delta','index':0,'delta':{'type':'signature_delta','signature':'abc'}},{'type':'content_block_stop','index':0}]
  if text:
    ev.append({'type':'content_block_start','index':1,'content_block':{'type':'text','text':''}})
    for i in range(0,len(text),18):ev.append({'type':'content_block_delta','index':1,'delta':{'type':'text_delta','text':text[i:i+18]}})
    ev.append({'type':'content_block_stop','index':1})
  ev+= [{'type':'message_delta','delta':{'stop_reason':stop},'usage':{'output_tokens':out}},{'type':'message_stop'}]
  return ''.join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in ev)
async def main():
  F=os.path.abspath(sys.argv[1])
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':375,'height':740});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    reqs=[];mode={'status':200,'text':'**Research:** squat volume is fine.\n- **In practice:** add a back-off set.\n- Your last squat: 185×8, 185×7.'}
    async def handle(route):
      r=route.request;reqs.append({'h':r.headers,'b':json.loads(r.post_data or '{}')})
      if mode['status']!=200:await route.fulfill(status=mode['status'],content_type='application/json',body=json.dumps({'type':'error','error':{'type':'authentication_error','message':'invalid x-api-key'}}),headers={'access-control-allow-origin':'*'});return
      await route.fulfill(status=200,content_type='text/event-stream',body=sse(mode['text'],out=mode.get('out',120),stop=mode.get('stop','end_turn')),headers={'access-control-allow-origin':'*'})
    await pg.route('https://api.anthropic.com/**',handle)
    await pg.goto('file://'+F);c=lambda s:pg.locator(s).first.click()
    async def put(js):
      await pg.evaluate("(js)=>{const S=JSON.parse(localStorage.getItem('%s')||'null')||fresh();(new Function('S',js))(S);localStorage.setItem('%s',JSON.stringify(S))}"%(K,K),js);await pg.reload();await pg.wait_for_timeout(300)
    await put("S.plans=[{id:'p1',name:'Lower A',split:'Mine',exercises:[{name:'Barbell back squat',convention:'total',setCount:3,target:'6–8'}]}];S.sessions=[{id:'s1',name:'Lower A',started:'2026-12-01T17:00:00Z',ended:'2026-12-01T18:00:00Z',units:'lb',notes:'knee a bit achy',flag:false,exercises:[{name:'Barbell back squat',convention:'total',sets:[{load:'185',reps:'8',done:true},{load:'185',reps:'7',done:true}]}]}];S.checkins=[{date:'2026-12-03',sleep:6,soreness:3,stress:2}];S.weights={'2026-12-02':201.4};")
    check(await pg.locator('.coachrow').count()==1,'home shows Ask Coach row')
    check('Set up your AI coach' in await pg.locator('.coachrow').inner_text(),'row prompts setup when no key')
    await c('.coachrow');t=await pg.locator('#modal').inner_text()
    check('Set up Ask Coach' in t and 'console.anthropic.com' in t,'no key: opens setup with instructions')
    await pg.fill('#aiKeyIn','hello123');await c('[data-act=coachSave]');await pg.wait_for_timeout(200)
    check(await pg.evaluate("localStorage.getItem('cfp-ai-key')") is None,'rejects a value that is not a Claude key')
    await pg.fill('#aiKeyIn',FAKE);await c('[data-act=coachSave]');await pg.wait_for_timeout(800)
    check(await pg.evaluate("localStorage.getItem('cfp-ai-key')")==FAKE,'key saved on device')
    check('Connected' in await pg.locator('#toast').inner_text() or await pg.locator('.askc').count()==1,'save + test connection succeeds')
    st=await pg.evaluate(f"localStorage.getItem('{K}')");check(FAKE not in st,'key is NOT inside the app data / backups')
    h=reqs[-1]['h'];check(h.get('x-api-key')==FAKE and h.get('anthropic-dangerous-direct-browser-access')=='true' and h.get('anthropic-version')=='2023-06-01','correct API headers')
    check(reqs[-1]['b']['model']=='claude-sonnet-5-5','default model Sonnet 5.5')
    # ask a quick question
    await pg.wait_for_timeout(200)
    if await pg.locator('.askc').count()==0:await c('[data-act=close]');await c('.coachrow')
    await c('[data-act=coachQ][data-id="1"]');await pg.wait_for_timeout(900)
    body=reqs[-1]['b'];sysTxt=' '.join(x['text'] for x in body['system'])
    check('185' in sysTxt and 'Barbell back squat' in sysTxt and 'knee a bit achy' in sysTxt,'context includes real workouts, loads and notes')
    check('Research' in sysTxt and 'not a doctor' in sysTxt and '911' in sysTxt,'system prompt: research vs practice + medical guardrails')
    check(any(x.get('cache_control') for x in body['system']),'prompt caching enabled on the data block')
    check(body['messages'][-1]['content'].startswith('Look at my recent workouts'),'quick prompt sent as the question')
    check(body['max_tokens']>=4000 and body.get('output_config',{}).get('effort')=='medium','Sonnet: room for thinking + answer (max_tokens 4000, effort medium)')
    log=await pg.locator('#coachLog').inner_text();check('back-off set' in log and 'Research:' in log,'streamed answer rendered')
    th=await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai-thread'))");check(len(th)==2 and th[1]['role']=='assistant','thread saved (question + answer)')
    meta=await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai'))");check(meta['msgs']>=1 and 0<meta['spent']<0.05,f"cost tracked (${meta['spent']:.4f})")
    await pg.screenshot(path=SH+'/v16_coach.png')
    # follow-up via Enter key keeps history
    await pg.fill('#coachIn','And for my knee?');await pg.press('#coachIn','Enter');await pg.wait_for_timeout(900)
    msgs=reqs[-1]['b']['messages'];check(len(msgs)==3 and msgs[-1]['content']=='And for my knee?','Enter sends; follow-up includes chat history')
    # API error: friendly message, question restored, thread untouched
    mode['status']=401;n0=len(await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai-thread'))"))
    await pg.fill('#coachIn','test error');await c('[data-act=coachSend]');await pg.wait_for_timeout(700)
    check('rejected' in await pg.locator('.cb.err').inner_text(),'401 shows a plain-English error')
    check(await pg.input_value('#coachIn')=='test error','failed question stays in the box')
    check(len(await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai-thread'))"))==n0,'failed question not saved to the thread')
    await pg.screenshot(path=SH+'/v16_err.png');mode['status']=200
    # thinking used the whole budget, no text: clear message, no empty answer saved, question kept, cost still counted
    mode.update(text='',stop='max_tokens',out=4000);n0=len(await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai-thread'))"));sp0=(await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai'))"))['spent']
    await pg.fill('#coachIn','Given my knee and blood pressure, should I squat today?');await c('[data-act=coachSend]');await pg.wait_for_timeout(700)
    t=await pg.locator('.cb.err').inner_text();check('ran out of room' in t,'thinking-only reply shows a clear message (not "(no answer)")')
    check(await pg.input_value('#coachIn')=='Given my knee and blood pressure, should I squat today?','question kept in the box for retry')
    th=await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai-thread'))");check(len(th)==n0 and all(x['content']!='(no answer)' for x in th),'no empty answer saved to the chat')
    check((await pg.evaluate("JSON.parse(localStorage.getItem('cfp-ai'))"))['spent']>sp0,'cost counter still counts the billed thinking')
    # partial answer cut off: keep it, label it
    mode.update(text='Short version: yes, but cap at RPE 7 and',stop='max_tokens',out=4000)
    await c('[data-act=coachSend]');await pg.wait_for_timeout(700)
    check('cut off' in await pg.locator('#coachLog').inner_text(),'cut-off answer is kept and labelled')
    mode.update(text='Refused.',stop='refusal');mode['text']='';await pg.fill('#coachIn','x');await c('[data-act=coachSend]');await pg.wait_for_timeout(600)
    check('couldn\u2019t answer' in await pg.locator('.cb.err').inner_text(),'refusal shows a plain message')
    mode.update(text='OK.',stop='end_turn',out=50)
    # model switch
    await c('[data-act=coachSet]');await pg.select_option('#aiModel','claude-haiku-5-5');await c('[data-act=coachSave]');await pg.wait_for_timeout(300)
    await pg.fill('#coachIn','quick one');await c('[data-act=coachSend]');await pg.wait_for_timeout(700)
    check(reqs[-1]['b']['model']=='claude-haiku-5-5','model switch to Haiku 5.5 applies')
    check(reqs[-1]['b'].get('thinking',{}).get('type')=='disabled' and reqs[-1]['b']['max_tokens']<=1500,'Haiku: thinking off (fast, cheap)')
    await c('[data-act=coachNew]');check('Ask about your training' in await pg.locator('#coachLog').inner_text(),'New chat clears the thread')
    # backup export never contains the key
    await c('[data-act=close]');bk=await pg.evaluate(f"localStorage.getItem('{K}')");check(FAKE not in bk,'backup (copyBackup = saved app data) has no key')
    # remove key
    await c('.coachrow');await c('[data-act=coachSet]');await c('[data-act=coachForget]');await c('[data-act=ok]');await pg.wait_for_timeout(200)
    check(await pg.evaluate("localStorage.getItem('cfp-ai-key')") is None,'remove key deletes it from the device')
    # FAB entry point
    await pg.reload();await pg.wait_for_timeout(300)
    check(await pg.evaluate("fabSheet(),document.querySelectorAll('#modal [data-act=coach]').length")==1,'Ask Coach in the + menu')
    print('ERRORS',errs);await b.close()
  sys.exit(1 if FAIL else 0)
asyncio.run(main())
