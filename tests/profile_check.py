from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']); page=b.new_page(viewport={'width':390,'height':844}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((root/'public/index.html').read_text());page.locator('#search').fill('Angelo Vanhoni');page.locator('[data-person]').click();assert page.locator('#profile').evaluate('(e)=>e.open');assert '120' in page.locator('.profile-kpis').inner_text();assert page.locator('#profileContent .evidence-item').count()>0
 for w in (360,390,768,1024,1440,1920):
  page.set_viewport_size({'width':w,'height':900});page.wait_for_timeout(30);d=page.locator('#profile').evaluate('(e)=>({scroll:e.scrollWidth,client:e.clientWidth})');assert d['scroll']<=d['client']+1,(w,d)
  for summary in page.locator('#profileContent details summary').all():
   if not summary.evaluate('(e)=>e.parentElement.open'):summary.click()
  d=page.locator('#profile').evaluate('(e)=>({scroll:e.scrollWidth,client:e.clientWidth})');assert d['scroll']<=d['client']+1,(w,d)
  for summary in page.locator('#profileContent details summary').all():
   if summary.evaluate('(e)=>e.parentElement.open'):summary.click()
 page.set_viewport_size({'width':390,'height':844});page.locator('#profile').evaluate('(e)=>e.scrollTop=0');page.screenshot(path='/mnt/data/Fiscaliza_Curitiba_V09_Perfil_Mobile.png');page.set_viewport_size({'width':1440,'height':960});page.locator('#profile').evaluate('(e)=>e.scrollTop=0');page.screenshot(path='/mnt/data/Fiscaliza_Curitiba_V09_Perfil.png');page.locator('#close').click();page.locator('#evSearch').fill('Vanhoni');assert 'de ' in page.locator('#evCount').inner_text();assert page.locator('#evList .evidence-item').count()>0;page.locator('#evKind').select_option('vote');assert page.locator('#evList .evidence-item').count()>0;page.locator('#evSearch').fill('');page.locator('#evKind').select_option('');page.locator('#evMore').click();assert page.locator('#evList .evidence-item').count()==16;assert not errors,errors; print('Perfil, detalhes, filtros, paginação e largura em 6 resoluções: OK');b.close()
