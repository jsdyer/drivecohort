"""Drive lookup, source-backed quarters, local-file privacy and mobile at a project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def report(temp):
    doc=dict(json_format_version=[1,0],model_name='ST12000NM0007',serial_number='SERIAL-ONLY-IN-READER',temperature={'current':temp},nvme_smart_health_information_log={'percentage_used':temp})
    return {'name':'disk.json','mimeType':'application/json','buffer':json.dumps(doc).encode()}

def check_contrast(page):
    # Check actual computed colours, including the selected bar and its track.
    ratios=page.evaluate("""() => {
      const luminance=colour=>{
        const rgb=colour.match(/[0-9]+/g).slice(0,3).map(Number).map(value=>{
          const c=value/255;
          return c<=.04045 ? c/12.92 : ((c+.055)/1.055)**2.4;
        });
        return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];
      };
      const ratio=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
      const bg=node=>{
        const colour=getComputedStyle(node).backgroundColor;
        return colour==='rgba(0, 0, 0, 0)'?bg(node.parentElement):luminance(colour);
      };
      const text=['.lead','#search','#lookup button','#quarter','#afr','.stat span',
                  '#rowSource a','#rates button[aria-pressed=true]','#rates button[aria-pressed=false]',
                  '#trends .selected th','#trends a','#method p','.files label'];
      const scores=text.map(selector=>{
        const node=document.querySelector(selector);
        return [selector,ratio(luminance(getComputedStyle(node).color),bg(node)),4.5];
      });
      for (const fill of document.querySelectorAll('#rates .track span')) {
        scores.push(['rate bar',ratio(bg(fill),bg(fill.parentElement)),3]);
      }
      return scores;
    }""")
    for name,ratio,minimum in ratios:
        assert ratio>=minimum,(name,ratio,minimum)


def main():
    screenshots=ROOT/'browser-checks'
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        shutil.copytree(ROOT/'dist',Path(directory)/'drivecohort')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=directory))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
                page=browser.new_page(viewport={'width':1280,'height':960})
                errors=[]
                page.on('pageerror',lambda e: errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}/drivecohort/')
                expect(page.locator('#modelname')).to_have_text('ST12000NM0007')
                expect(page.locator('#chartModel')).to_contain_text('ST12000NM0007')
                assert page.locator('.plate img').evaluate('async img=>{await img.decode();return img.naturalWidth>0}')
                check_contrast(page)
                page.emulate_media(media='print')
                expect(page.locator('#history')).to_be_visible()
                assert page.locator('html').evaluate("e=>getComputedStyle(e).backgroundColor")== 'rgb(255, 255, 255)'
                page.emulate_media(media='screen')
                page.locator('#browseLabel').click()
                page.select_option('#population','extra')
                page.fill('#fragment','Samsung SSD 850 EVO')
                page.locator('#catalogue button').first.click()
                expect(page.locator('#inventory')).to_contain_text('Failure flags')
                expect(page.locator('#history')).to_be_hidden()
                page.goto(page.locator('#inventory a').first.evaluate('a=>a.href'))
                expect(page.locator('#modelname')).to_contain_text('Samsung SSD 850 EVO')
                page.fill('#search','ST12000NM0007')
                page.locator('#search').press('Enter')
                page.locator('#quarter').select_option('2025-Q2')
                expect(page.locator('#afr')).to_have_text('3.58%')
                expect(page.locator('#pooled')).to_contain_text('combined AFR')
                expect(page.locator('#days')).to_have_text('91,801')
                expect(page.locator('#drives')).to_have_text('1,014')
                expect(page.locator('#failures')).to_have_text('9')
                assert page.locator('#rowSource a').first.get_attribute('href').startswith('https://www.backblaze.com/')
                share=page.locator('#rowSource a').last.evaluate('a=>a.href')
                assert share.endswith('?model=ST12000NM0007&quarter=2025-Q2#fleet')
                page.goto(share)
                expect(page.locator('#afr')).to_have_text('3.58%')
                page.locator('#rates button[value="2025-Q1"]').click()
                expect(page.locator('#afr')).to_have_text('9.47%')
                expect(page.locator('#rates [aria-pressed=true]')).to_contain_text('9.47%')
                expect(page.locator('#trends [aria-current=true]')).to_contain_text('9.47%')
                page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
                page.locator('#search').fill('MG08ACA16TEY')
                page.locator('#search').press('Enter')
                expect(page.locator('#modelname')).to_have_text('MG08ACA16TEY')
                page.locator('#search').fill('<unknown>')
                page.locator('#search').press('Enter')
                expect(page.locator('#empty')).to_contain_text('No matching cohort')
                requests=[]
                page.on('request',lambda r:requests.append(r.url))
                page.locator('#file0').set_input_files(report(33))
                page.locator('#file1').set_input_files(report(35))
                expect(page.locator('#reportTable')).to_contain_text('+2 °C')
                expect(page.locator('#reportTable')).to_contain_text('+2 percentage points')
                expect(page.locator('#reportMsg')).to_contain_text('identity matches locally')
                assert 'SERIAL-ONLY-IN-READER' not in page.locator('body').inner_text()
                missing=report(36)
                doc=json.loads(missing['buffer'])
                del doc['serial_number']
                missing['buffer']=json.dumps(doc).encode()
                page.locator('#file1').set_input_files(missing)
                expect(page.locator('#sameDisk')).to_be_visible()
                expect(page.locator('#reportTable')).to_be_empty()
                page.locator('#sameDisk').check()
                expect(page.locator('#reportTable')).to_contain_text('+3 °C')
                page.locator('#file0').set_input_files(report(30))
                expect(page.locator('#sameDisk')).not_to_be_checked()
                expect(page.locator('#reportTable')).to_be_empty()
                assert page.url == share
                assert not requests,requests
                page.locator('#clear').click()
                expect(page.locator('#reportTable')).to_be_empty()
                page.set_viewport_size({'width':320,'height':780})
                page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
                overflows=page.evaluate('''[...document.querySelectorAll('body *')].filter(el =>
                  !el.closest('.overflow') && el.getBoundingClientRect().right > innerWidth + 1
                ).map(el => [el.tagName,el.id,el.className,Math.round(el.getBoundingClientRect().right)])''')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),overflows
                page.goto(f'http://127.0.0.1:{server.server_port}/drivecohort/models/')
                expect(page.locator('h1')).to_have_text('Drive model directory')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                for width in (320, 1280):
                    page.set_viewport_size({'width': width, 'height': 850})
                    for model in ('ST16000NM001G', 'MG08ACA16TEY', 'MG08ACA16TE', 'WUH721816ALE6L4'):
                        page.locator(f'.profiles a[href="./{model.lower()}/"]').click()
                        expect(page.locator('h1')).to_have_text(f'{model} failure rate')
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        expect(page.locator('.chart a.focus')).to_be_visible()
                        if width == 320 and model == 'MG08ACA16TEY':
                            page.locator('.chart a.focus').click()
                            expect(page.locator('#modelname')).to_have_text(model)
                            expect(page.locator('#quarter')).to_have_value('2025-Q3')
                            expect(page.locator('#afr')).to_have_text('16.95%')
                            page.locator('nav a[href="./models/"]').click()
                        else:
                            page.get_by_role('link', name='All models', exact=True).click()
                root=f'http://127.0.0.1:{server.server_port}/drivecohort/'
                for width in (320, 780, 1280):
                    page.set_viewport_size({'width':width,'height':850})
                    page.goto(root+'?pair=2025-Q1&view=rate#matchup')
                    expect(page.locator('#matchup-answer')).to_contain_text('11.8 times')
                    expect(page.locator('.slot-value b')).to_have_text(['25.95','2.19'])
                    page.locator('#matchup').screenshot(path=str(screenshots/f'comparison-{width}.png'))
                    page.locator('[data-view=count]').press('Enter')
                    expect(page.locator('.slot-value b')).to_have_text(['24','26'])
                    page.locator('[data-view=time]').press('Space')
                    expect(page.locator('.slot-value b')).to_have_text(['92,483','1,186,197'])
                    page.locator('[data-view=rate]').click()
                    page.locator('#pair-quarters button').filter(has_text='Q3 2026').click()
                    expect(page.locator('#matchup-answer')).to_contain_text('9.4 times')
                    page.locator('#pair-method summary').click()
                    expect(page.locator('#pair-calculation')).to_contain_text('8.59%')
                    assert page.locator('#pair-table').get_attribute('href').endswith('#tablepress-106')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    page.locator('.slot-title a').last.click()
                    expect(page.locator('#modelname')).to_have_text('ST12000NM001G')
                    expect(page.locator('#quarter')).to_have_value('2026-Q3')
                    expect(page.locator('#afr')).to_have_text('0.91%')
                    page.locator('#pair-picker summary').click()
                    page.locator('#pair-reset').click()
                    page.select_option('#pair-left','HMS5C4040ALE640')
                    page.select_option('#pair-right','HMS5C4040BLE640')
                    expect(page.locator('#pair-quarters button').nth(1)).to_be_disabled()
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    page.goto(page.locator('#pair-share').evaluate('a=>a.href'))
                    expect(page.locator('.slot-value b')).to_have_text(['0.00','0.93'])
                    expect(page.locator('#pair-reason')).to_contain_text('zero risk')
                    page.goto(root+'?pair=9999-Q9#matchup')
                    expect(page.locator('#pair-warning')).to_be_visible()
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown()
if __name__=='__main__': main()
