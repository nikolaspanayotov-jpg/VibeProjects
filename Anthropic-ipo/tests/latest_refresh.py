"""Verify the final prospectus, debut arithmetic and accessible source handoffs."""
from pathlib import Path
import json
import os
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get('ANTHROPIC_TEST_URL', 'http://127.0.0.1:8824/')
OUT = ROOT/'tests'/'screenshots'
OUT.mkdir(exist_ok=True)
results = []

def record(name):
    results.append({'check': name, 'result': 'passed'})

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':390, 'height':1000})
    errors, requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: requests.append(r.url))
    page.goto(URL, wait_until='networkidle')
    data = json.loads(page.locator('#source-preview-data').text_content())
    assert data['source-a-cover']['date']=='2026-11-19'
    assert data['source-a-amendment2']['date']=='2026-11-10'
    assert data['source-a-ipo-fwp']['date']=='2026-11-12'
    for id in ['source-a-cover','source-a-shares','source-a-offering','source-a-financials']:
        assert '000162828026074944/anthropicpbc-424b4.htm' in page.locator('#'+id+' > a').get_attribute('href')
    expect(page.locator('.status-panel')).to_contain_text('$83.00')
    expect(page.locator('#offering-terms')).to_contain_text('contingent on IPO closing')
    expect(page.locator('#index-demand')).to_contain_text('effective 1 December')
    expect(page.locator('#repricing-costs')).to_contain_text('£1,264')
    expect(page.locator('#ipo-debut')).to_contain_text(f'+{(97.17 / 83 - 1) * 100:.1f}%')
    expect(page.locator('#ipo-debut')).to_contain_text(f'−{(1 - 97.17 / 111.50) * 100:.1f}%')
    expect(page.locator('#ipo-debut')).to_contain_text(f'${(97.17 - 83) * 20:.2f}')
    assert data['source-ant-premarket']['date']=='2026-11-20'
    record('First-session return denominators, UK price, prospectus dates and premarket observation are distinct')

    page.locator('#share-supply details').evaluate('e=>e.open=true')
    values=page.locator('#share-supply tbody tr').evaluate_all('es=>es.map(e=>[...e.querySelectorAll("td")].map(t=>t.textContent))')
    assert values==[['315m','—','315m'],['174m','129m','303m'],['203m','151m','353m'],['1.5bn','269m','1.7bn'],['2.7bn','336m','3.0bn']]
    expect(page.locator('#share-supply')).to_contain_text('independently rounded')
    expect(page.locator('#new-financing-exposures')).to_contain_text('do not add $3.4bn')
    expect(page.locator('#new-financing-exposures')).to_contain_text('$3.7bn')
    expect(page.locator('#strategic-ownership')).to_contain_text('28.0%')
    expect(page.locator('#strategic-ownership')).to_contain_text('not their voting power')
    record('Amended A/N release cohorts preserve filed rounding and conversion scope; compensation and ownership scopes remain explicit')

    row=page.locator('#post-ipo-outlook table').last.locator('tr').filter(has_text='Middle')
    midpoint=275*6/18.137587873
    expect(row).to_contain_text(f'${midpoint:.2f}')
    expect(row).to_contain_text(f'{(midpoint / 97.17 - 1) * 100:+.1f}%')
    expect(page.locator('#post-ipo-outlook')).to_contain_text(f'${midpoint / 1.1:.2f}')
    expect(page.locator('#uk-cost-consideration')).to_have_text('$1,660.00 for the shares')
    expect(page.locator('#uk-auto-extra')).to_have_text('≈ £0.40')
    expect(page.locator('#uk-manual-extra')).to_have_text('£1.60')
    page.locator('#entry-reference').fill('105')
    expect(page.locator('#entry-reference-rows')).to_contain_text('+$440.00')
    expect(page.locator('#position-plan')).to_contain_text('no more than $78 initially')
    record('Close-relative scenario and dilution arithmetic reconcile; FX examples and historical entry limits use their own basis')

    for id in ['source-a-pricing','source-ant-open','source-ant-close','source-ant-premarket','source-ant-uk','source-msci19','source-ant-analysts']:
        link=page.locator('a.source-link[href="#'+id+'"]').first
        link.evaluate("e=>{for(let p=e.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true}")
        link.click()
        expect(page.locator('#source-preview-kind')).to_have_text(data[id]['kind'])
        page.keyboard.press('Escape')
        assert link.evaluate('e=>e===document.activeElement')
    record('New official and reported evidence opens with the correct provenance and restores keyboard focus')

    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
    for width,label in [(390,'mobile'),(1440,'desktop')]:
        page.set_viewport_size({'width':width,'height':1000})
        for target in ['what-changed','ipo-debut','repricing-costs','post-ipo-outlook','share-supply','index-demand']:
            page.locator('#'+target).evaluate("e=>e.scrollIntoView({block:'start'})")
            page.screenshot(path=str(OUT/f'nov20-{label}-{target}.png'))
    page.set_viewport_size({'width':390,'height':1000})
    page.add_style_tag(content='html{font-size:125%}')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    nojs=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':1000}).new_page()
    nojs.goto(URL)
    expect(nojs.locator('#repricing-costs')).to_contain_text('£1,264')
    nojs.locator('#share-supply summary').click()
    expect(nojs.locator('#share-supply')).to_contain_text('353m')
    assert not errors, errors
    assert all(u.startswith(URL) for u in requests), requests
    record('New panels reflow at 320/390/768/1440px and enlarged text; source content and price table survive without JavaScript; no external runtime requests or page errors')
    browser.close()

(ROOT/'tests/latest-refresh-results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
