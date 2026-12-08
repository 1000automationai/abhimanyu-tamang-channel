"""Real screenshots of the tools/websites shown in 'screen' scenes."""
import hashlib
import os

from playwright.sync_api import sync_playwright

from . import config


def capture(urls):
    """Returns {url: 'screens/<file>.png'} for pages that loaded."""
    out_dir = os.path.join(config.PUBLIC_DIR, "screens")
    os.makedirs(out_dir, exist_ok=True)
    done = {}
    if not urls:
        return done
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                  user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                             "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        for url in urls:
            name = hashlib.md5(url.encode()).hexdigest()[:12] + ".png"
            path = os.path.join(out_dir, name)
            try:
                page = ctx.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(3500)
                # close common cookie banners
                for label in ("Accept all", "Accept", "I agree", "Got it", "Reject all"):
                    try:
                        page.get_by_role("button", name=label).first.click(timeout=800)
                        break
                    except Exception:  # noqa: BLE001
                        pass
                page.screenshot(path=path)
                if os.path.getsize(path) > 15000:
                    done[url] = f"screens/{name}"
                page.close()
            except Exception as e:  # noqa: BLE001
                print(f"[screens] failed {url}: {e}")
        browser.close()
    print(f"[screens] captured {len(done)}/{len(urls)}")
    return done
