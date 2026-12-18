"""Exercise the station's real cover in Chromium, without starting a game or taking a seat.

Requires Playwright for Python. Pass --chromium if not using Playwright's browser.
Only the real static station files are loaded. Test actual playback separately.
"""
import argparse
import importlib
from pathlib import Path


def check(browser, web, touch=False):
    size = {'width': 375, 'height': 700} if touch else {'width': 1440, 'height': 810}
    page = browser.new_page(viewport=size, has_touch=touch, is_mobile=touch)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://localhost/'
    files = {url: web / 'coast.html'}
    files.update({url + name: web / name for name in ('badge.svg', 'sound.js', 'field.js', 'field.css')})
    page.route('**/*', lambda r: r.fulfill(path=files[r.request.url]) if r.request.url in files else r.abort())
    page.goto(url)
    settings = page.get_by_role('button', name='Settings', exact=True)
    assert settings.is_visible(), 'no Settings button on the cover'
    settings.tap() if touch else settings.click()
    dialog = page.get_by_role('dialog', name='Settings')
    assert dialog.is_visible() and not page.locator('body.in').count()
    volume = dialog.get_by_role('slider', name='Volume', exact=True)
    assert volume.input_value() == '100'
    volume.press('Home')
    assert volume.input_value() == '0'
    page.keyboard.press('m')
    assert volume.input_value() == '100'
    volume.press('ArrowLeft')
    assert volume.input_value() == '99'
    look = dialog.get_by_role('slider', name='Look sensitivity', exact=True)
    assert look.is_visible(), 'no look sensitivity in Settings'
    assert look.input_value() == '100'
    for key, value in [('End', '300'), ('Home', '25'), ('ArrowRight', '30')]:
        look.press(key)
        assert look.input_value() == value
    assert look.get_attribute('aria-valuetext') == '0.30×'
    page.keyboard.press('Escape')
    assert not dialog.is_visible() and settings.evaluate('e => document.activeElement === e')
    page.get_by_role('button', name='Mute sound').click()
    page.reload()
    page.get_by_role('button', name='Enable sound').click()
    settings.click()
    assert volume.input_value() == '99', 'muting should remember the previous level across reload'
    assert look.input_value() == '30'
    dialog.get_by_role('button', name='Reset defaults').click()
    assert volume.input_value() == look.input_value() == '100'
    dialog.get_by_role('button', name='Done').click()
    assert not dialog.is_visible() and not errors, errors
    page.keyboard.press('o')
    assert dialog.is_visible()
    page.keyboard.press('o')
    assert not dialog.is_visible()
    phones = [(390, 844), (375, 700), (320, 568), (430, 932), (844, 390), (667, 375), (568, 320), (768, 1024)]
    for w, h in (phones if touch else [(1280, 800), (1440, 900)]):
        page.set_viewport_size({'width': w, 'height': h})
        settings.click()
        if w <= 520:
            box = dialog.bounding_box()
            assert box['x'] >= 15 and abs(w - box['width'] - 2*box['x']) <= 1, 'uneven phone sheet margins'
            assert 15 <= h - box['height'] - box['y'] <= 18, 'phone controls should be within thumb reach'
        assert dialog.evaluate('''d => d.scrollWidth === d.clientWidth && d.scrollHeight === d.clientHeight &&
            [...d.querySelectorAll('button,input')].every(e => {
                const r=e.getBoundingClientRect();
                return r.height>=44 && r.width>=44 && r.top>=0 && r.left>=0 && r.bottom<=innerHeight &&
                    r.right<=innerWidth && e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            })'''), (w, h)
        page.keyboard.press('Escape')
    page.evaluate('''() => localStorage.setItem('lemuria.settings.v1',
        JSON.stringify({volume: 10000, audible: -1, sensitivity: 'fast'}))''')
    page.reload()
    settings.click()
    assert look.input_value() == volume.input_value() == '100'
    page.add_init_script('Object.defineProperty(window, "localStorage", {get(){throw new DOMException()}})')
    page.reload()
    settings.click()
    look.press('Home')
    assert look.input_value() == '25' and not errors, errors
    page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium')
    parser.add_argument('--web', type=Path, default=Path(__file__).resolve().parents[1] / 'relay/web')
    args = parser.parse_args()
    assert (args.web / 'coast.html').is_file()
    with importlib.import_module('playwright.sync_api').sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, args=['--disable-gpu'])
        for touch in (False, True):
            check(browser, args.web, touch)
        browser.close()
    print('Station preferences: desktop and touch passed. No session or speaker used.')


if __name__ == '__main__':
    main()
