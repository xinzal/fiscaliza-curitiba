from playwright.sync_api import sync_playwright
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'public/index.html'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']); page=b.new_page(accept_downloads=True); errs=[];page.on('pageerror',lambda e:errs.append(str(e))); page.set_content(p.read_text());page.wait_for_selector('.person'); print('cards',page.locator('.person').count()); assert page.locator('.person').count()==38
 page.locator('#search').fill('Amalia');assert page.locator('.person').count()==1;page.locator('[data-person]').click();assert page.locator('#profile').evaluate('(e)=>e.open');page.locator('#close').click();page.locator('#search').fill('');page.locator('#status').select_option('all');assert page.locator('.person').count()==44
 page.locator('#period').select_option('2026-S1');assert '2026-S1' in page.locator('#count').inner_text();page.locator('#consolidatedPeriod').select_option('2026-S1');assert '405' in page.locator('#consolidated').inner_text();page.locator('#c').select_option(index=3);page.locator('#d').select_option(index=4);assert page.locator('#compare thead th').count()==5
 with page.expect_download() as dl:page.locator('#exportCompare').click()
 assert dl.value.suggested_filename.endswith('.csv');print('comparador e CSV OK')
 for w in (360,390,768,1024,1440,1920):
  page.set_viewport_size({'width':w,'height':900});page.wait_for_timeout(50); sizes=page.evaluate('({scroll:document.documentElement.scrollWidth,inner:innerWidth})'); print(w,sizes);assert sizes['scroll']<=w+1
 assert not errs,errs
 page.set_viewport_size({'width':1440,'height':1000});page.set_content(p.read_text());page.screenshot(path=str(p.parent.parent/'preview-local.png'));b.close()
