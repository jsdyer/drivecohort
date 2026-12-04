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
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown()
if __name__=='__main__': main()
