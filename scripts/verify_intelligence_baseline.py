"""Reproduce owner defects in real Edge; disposable data, existing live credentials."""
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv
load_dotenv(ROOT / '.env')
workspace = Path(tempfile.mkdtemp(prefix='veyro-intelligence-baseline-'))
os.environ.update(DATABASE_URL='', DATABASE_PATH=str(workspace / 'review.db'),
                  SECRET_KEY=secrets.token_urlsafe(32), VEYRO_DISABLE_SMART_TITLE_BACKGROUND='1',
                  VEYRO_LOAD_TEST_MODE='0', ADMIN_EMAIL='', ADMIN_PASSWORD='')
from app import app
from database import create_user, get_user_by_email
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

out = ROOT / 'artifacts/ui-validation/ai-intelligence-core-functionality'
(out / 'screenshots').mkdir(parents=True, exist_ok=True)
app.config.update(GENERATED_FILES_ROOT=str(workspace / 'pdfs'), MESSAGE_ATTACHMENTS_ROOT=str(workspace / 'images'))
create_user('Local QA', 'intelligence-baseline@example.com', secrets.token_urlsafe(24))
owner = get_user_by_email('intelligence-baseline@example.com')['id']
client = app.test_client()
with client.session_transaction() as session:
    session['user_id'] = owner
    session['role'] = 'user'
server = make_server('127.0.0.1', 0, app, threaded=True)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
url = f'http://127.0.0.1:{server.server_port}'
fixture = workspace / 'sample.png'
picture = Image.new('RGB', (640, 320), 'white')
draw = ImageDraw.Draw(picture)
draw.rectangle((30, 50, 200, 200), fill='blue')
draw.text((250, 90), 'ORCHID 742', fill='black', font_size=40)
picture.save(fixture)
results = {}
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 900})
        context.add_cookies([{'name': app.config['SESSION_COOKIE_NAME'], 'value': client.get_cookie(app.config['SESSION_COOKIE_NAME']).value, 'url': url}])
        page = context.new_page()
        page.goto(url)
        page.wait_for_function("typeof userPreferences !== 'undefined' && !savingSettings.size")
        page.locator('#imageInput').set_input_files(str(fixture))
        page.locator('#message').fill('Read the unique text and describe the shape and its colour in this image.')
        page.screenshot(path=out / 'screenshots/baseline-image-preview.png')
        with page.expect_response(lambda r: r.url.endswith('/ask'), timeout=180000) as pending:
            page.locator('#message').press('Enter')
        response = pending.value
        results['image'] = {'status': response.status, 'body': response.json()}
        page.wait_for_function('!askInFlight', timeout=180000)
        page.screenshot(path=out / 'screenshots/baseline-image-result.png')
        # A new document request has no inline source and follows the UI streaming route.
        # Failed uploads deliberately remain in the draft. Reload clears that draft.
        page.reload()
        page.wait_for_function("typeof userPreferences !== 'undefined' && !savingSettings.size")
        page.evaluate("setResponseMode('fast')")
        page.locator('#message').fill('Create a PDF about the water cycle in English and Hindi with three short sections.')
        with page.expect_response(lambda r: r.url.endswith('/ask'), timeout=180000) as pending:
            page.locator('#message').press('Enter')
        response = pending.value
        results['pdf'] = {'status': response.status, 'content_type': response.headers.get('content-type'), 'body': response.text()}
        page.wait_for_function('!askInFlight', timeout=180000)
        page.screenshot(path=out / 'screenshots/baseline-pdf-result.png')
        results['browser'] = browser.version
        browser.close()
finally:
    server.shutdown()
    thread.join(timeout=5)
    (out / 'baseline-reproduction.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: {'status': v.get('status')} if isinstance(v, dict) else v for k, v in results.items()}))
