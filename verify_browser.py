"""Browser regression for the offline production page. Run with python verify_browser.py."""
import json
import os
import re
import struct
import math


from playwright.sync_api import expect, sync_playwright
from ledger import ARCHIVE, ROOT, analyse, render


def verify(page):
    loc = page.locator
    errors, failed = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.on('requestfailed', lambda request: failed.append(request.url))
    archive = json.loads(ARCHIVE.read_bytes())
    # Exercise the production shell with pinned data even after the live default changes.
    page.goto(os.getenv('POOL_LEDGER_PREVIEW') or (ROOT/'index.html').as_uri(), wait_until='networkidle')
    expect(loc('h1')).not_to_be_empty()
    if not (ROOT/'snapshot-live.json').exists():
        expect(loc('h1')).to_contain_text('11 of 17')
        expect(loc('[data-case][aria-current=true]')).to_have_count(1)
        expect(loc('#share')).to_have_attribute('href',re.compile('edition=archive'))
    def desktop_fit():
        page.evaluate('window.scrollTo(0,0)')
        expect(loc('#bars .row')).to_have_count(5)
        bottom = loc('#bars .row').last.bounding_box()
        bottom = bottom['y']+bottom['height']
        assert bottom <= 900 and loc('.console').bounding_box()['y'] >= 900
        print('Fifth driver bottom:',round(bottom),'px')

    origin = page.evaluate('performance.timeOrigin')
    for day, words in [('26','Total volume fell'),('10','USD turnover fell'),('23','Two more pools')]:
        loc(f'[data-case="2026-11-{day}"]').click()
        expect(loc('h1')).to_contain_text(words)
        desktop_fit()
    page.evaluate("location.hash='day=2026-11-26&unit=USD'")
    expect(loc('#change')).to_have_text('−$64.76M')
    expect(loc('#tryOmit')).to_have_text('Remove Manifest USDG/USDC →')
    expect(loc('#leftNote')).to_have_text('11 rising · 6 falling')
    expect(loc('#rightValue')).to_have_text('+$13.59M')
    expect(loc('#bars .row').first).to_contain_text('Manifest')
    loc('#tryOmit').click()
    expect(loc('#rightSide')).to_have_class(re.compile('active'))
    expect(loc('#tryOmit')).to_have_text('Restore all 17 pools ←')
    expect(loc('#change')).to_have_text('+$13.59M')
    omitted_link = loc('#share').get_attribute('href')
    loc('#tryOmit').click()
    expect(loc('#change')).to_have_text('−$64.76M')
    loc('[data-filter=nonstable]').click()
    expect(loc('#change')).to_have_text('+$14.94M')
    expect(loc('#all tr')).to_have_count(14)
    expect(loc('#tryOmit')).to_be_hidden()
    expect(loc('#middleMetric')).to_be_visible()
    assert 'filter=nonstable' in page.url
    loc('[data-unit=SOL]').click()
    expect(loc('#change')).to_have_text('+218.79K SOL')
    loc('[data-case="2026-11-10"]').click()
    expect(loc('#leftValue')).to_have_text('−$217.70K')
    expect(loc('#rightValue')).to_have_text('+19,013 SOL')
    loc('[data-filter=all]').click()
    expect(loc('#leftValue')).to_have_text('−$1.23M')
    expect(loc('#rightValue')).to_have_text('+8,309 SOL')
    loc('#tryOmit').click()
    expect(loc('#tryOmit')).to_have_text('View in USD ←')
    expect(loc('#rightSide')).to_have_class(re.compile('active'))
    loc('#tryOmit').click()
    expect(loc('#leftSide')).to_have_class(re.compile('active'))
    loc('#share').click()
    expect(loc('#feedback')).to_have_text('View link copied.')
    assert page.evaluate('navigator.clipboard.readText()').endswith(loc('#share').get_attribute('href'))
    loc('#copy').click()
    expect(loc('#feedback')).to_contain_text('copied')
    copied = page.evaluate('navigator.clipboard.readText()')
    assert '+8,309 SOL' in copied and 'edition=archive' in copied
    with page.expect_download() as png:
        loc('#png').click()
    content = png.value.path().read_bytes()
    assert content.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>II',content[16:24])==(1200,675)
    print('Downloaded',png.value.suggested_filename, '1200 x 675,',len(content),'bytes')
    with page.expect_download() as csv:
        loc('#csv').click()
    assert len(csv.value.path().read_text(encoding='utf-8').splitlines()) == 1+29*17
    loc('[data-case="2026-11-23"]').click()
    expect(loc('#deck')).to_contain_text('SOL-equivalent change still reverses')
    expect(loc('#leftValue')).to_have_text('+$2.90M')
    expect(loc('#rightValue')).to_have_text('+$5.17M')
    loc('#tryOmit').click()
    expect(loc('#leftValue')).to_have_text('−$647.89K')
    expect(loc('#rightValue')).to_have_text('+$5.17M')
    loc('#tryOmit').click()
    loc('.day[aria-label^="2026-11-11"]').click()
    expect(loc('#viewing')).to_have_text('Viewing 2026-11-11')
    expect(loc('[data-case][aria-current=true]')).to_have_count(0)
    for day in ['10','12','23']:
        bar=loc(f'.day[aria-label^="2026-11-{day}"]')
        bar.hover()
        expect(loc('#chartTip')).to_contain_text(f'2026-11-{day}')
        bar.focus()
        expect(loc('#chartTip')).to_contain_text('one-pool reversal')
        assert bar.locator('i').bounding_box()['height'] >= 2 and bar.bounding_box()['width'] >= 22
    # Cross-check every chart selection through the URL against independent Python sums.
    report = analyse(archive)
    for i, date in enumerate(report['dates'][1:], 1):
        day = date[:10]
        for category in ['all','nonstable']:
            rows = [r for r in report['rows'] if category=='all' or not r['stable']]
            for unit in ['USD','SOL']:
                fragment = f'day={day}&edition=archive&unit={unit}&filter={category}'
                result = page.evaluate('''async hash => {
                    if(location.hash.slice(1)!==hash) {
                      const event=new Promise(done=>window.addEventListener('hashchange',done,{once:true}));
                      location.hash=hash; await event;
                    }
                    const selected=document.querySelector('.day[aria-pressed="true"]');
                    return [selected.getAttribute('aria-label'),document.querySelectorAll('#all tr').length];
                }''',fragment)
                changes=[r[unit][i]-r[unit][i-1] for r in rows]
                net=math.fsum(changes)
                reversal=any(net*(net-x)<0 for x in changes)
                assert result[1]==len(rows) and result[0].startswith(day)
                assert f'{abs(net):,.2f}' in result[0] and ('−' in result[0])==(net<0)
                assert ('no one-pool reversal' not in result[0])==reversal
    print('112 archive date/unit/filter views agree with Python.')
    assert page.evaluate('performance.timeOrigin') == origin
    page.set_viewport_size({'width':390,'height':844})
    loc('[data-case="2026-11-26"]').click()
    loc('[data-filter=all]').click()
    page.evaluate('window.scrollTo(0,0)')
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert loc('#leftSide').bounding_box()['y'] < loc('#tryOmit').bounding_box()['y'] < loc('#rightSide').bounding_box()['y']
    for elem in ['header','.stories']:
        rect=loc(elem).bounding_box()
        assert rect['y']+rect['height'] < 844
    addresses={p['address'] for p in archive['pools']}
    links=loc('a[href]').evaluate_all('(as)=>as.map(a=>a.getAttribute("href"))')
    assert all(a.rsplit('/',1)[-1] in addresses for a in links if 'geckoterminal.com/solana/pools/' in a)
    # This uses only the final three real days; all pinned dates lie outside that window.
    page.route('**/rolled.html',lambda route:route.fulfill(body=render(dict(archive,days=3),archive),content_type='text/html'))
    page.goto('http://127.0.0.1/rolled.html')
    expect(loc('.day')).to_have_count(2)
    for day,net in [('26','−$64.76M'),('10','−$1.23M'),('23','+$2.90M')]:
        page.evaluate('(d)=>location.hash="day=2026-11-"+d+"&unit=USD"',day)
        expect(loc('#change')).to_have_text(net)
        expect(loc('#edition')).to_contain_text('Pinned archive')
        expect(loc('.day')).to_have_count(28)
    page.evaluate('(h)=>location.hash=h',omitted_link)
    expect(loc('#change')).to_have_text('+$13.59M')
    loc('#backLive').click()
    expect(loc('.day')).to_have_count(2)
    print('Console/page errors:',errors,'Failed page resource requests:',failed)
    assert not errors and not failed


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL') or None,headless=True)
        context = browser.new_context(viewport={'width':1280,'height':900},permissions=['clipboard-read','clipboard-write'])
        verify(context.new_page())
        browser.close()
        print('Browser regression passed.')
