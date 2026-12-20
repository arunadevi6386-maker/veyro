"""Quota-conscious live acceptance requests with isolated local application data."""
import io
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv
load_dotenv(ROOT / '.env', encoding='utf-8-sig')
workspace = Path(tempfile.mkdtemp(prefix='veyro-intelligence-live-'))
os.environ.update(DATABASE_URL='', DATABASE_PATH=str(workspace / 'review.db'),
                  SECRET_KEY=secrets.token_urlsafe(32), VEYRO_DISABLE_SMART_TITLE_BACKGROUND='1',
                  VEYRO_LOAD_TEST_MODE='0', ADMIN_EMAIL='', ADMIN_PASSWORD='')
from app import app
from database import create_user, get_user_by_email
from services import ai
from services.provider_errors import ProviderRateLimitError
from services.pdf_generation import create_pdf
from PIL import Image, ImageDraw

out = ROOT / 'artifacts/ui-validation/ai-intelligence-core-functionality'
app.config.update(GENERATED_FILES_ROOT=str(workspace / 'pdfs'), MESSAGE_ATTACHMENTS_ROOT=str(workspace / 'images'))
create_user('Local live QA', 'intelligence-live@example.com', secrets.token_urlsafe(24))
owner = get_user_by_email('intelligence-live@example.com')['id']
client = app.test_client()
with client.session_transaction() as session:
    session['user_id'] = owner; session['role'] = 'user'
# Already confirmed in the real Edge reproduction. Do not spend requests on them again.
ai._MODEL_ROUTER.cooldown.record_authentication_failure('openrouter')
ai._MODEL_ROUTER.cooldown.record_unavailable_model('nvidia', 'meta/llama-3.2-90b-vision-instruct')
results = {'workspace': str(workspace), 'modes': {}, 'provider_failures': []}
original_log = ai._log_provider_failure
def log(provider, stage, status_code, error, **kw):
    results['provider_failures'].append({'provider':provider, 'stage':stage, 'status':status_code,
        'category':getattr(error, 'quota_category', None), 'retry_after':getattr(error, 'retry_after', None),
        'model':kw.get('model')})
    original_log(provider, stage, status_code, error, **kw)
ai._log_provider_failure = log

def request(mode, message, **data):
    started = time.monotonic()
    response = client.post('/ask', data={'message':message, 'effective_mode':mode, 'response_mode': mode if mode in ('fast','normal','smart') else 'normal', 'chat_stream':'true', **data})
    raw = response.get_data(as_text=True)
    frames = [json.loads(line) for line in raw.splitlines() if line.strip()] if response.mimetype == 'application/x-ndjson' else [response.get_json()]
    return {'http_status': response.status_code, 'seconds': round(time.monotonic()-started,2), 'frames':frames,
            'streamed':any(f.get('type')=='delta' for f in frames), 'success': any(f.get('type')=='final' or f.get('assistant_message_id') for f in frames)}

try:
    for mode in ('fast','normal','smart','think','deep_research'):
        text = ('Research the water cycle using official scientific sources and cite them. ' if mode == 'deep_research' else '') + 'Explain the water cycle briefly in English and Hindi. Remember the label MAPLE 528 for my next question.'
        result = request(mode, text)
        results['modes'][mode] = result
        if result['success']:
            result['context'] = request(mode, 'What label did I ask you to remember? Give just the label.')
        (out / 'live-verification.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    picture = Image.new('RGB', (720, 360), 'white'); draw = ImageDraw.Draw(picture)
    draw.rectangle((40, 60, 200, 220), fill='blue'); draw.text((260, 110), 'ORCHID 742', fill='black', font_size=44)
    buffer = io.BytesIO(); picture.save(buffer, format='PNG')
    results['vision'] = request('fast', 'Read the exact text and describe the shape and colour. हिंदी में भी बताइए।', attachments=(io.BytesIO(buffer.getvalue()), 'sample.png'))
    if results['vision']['success']:
        results['vision_followup'] = request('fast', 'What is written to the right of the blue shape in my image?')
    results['pdf'] = request('fast', 'Create a PDF explaining evaporation, condensation and precipitation in English and Hindi. Use three headings and a table.')
    results['structured'] = request('fast', 'Help choose a website direction with three selectable options and a Next action. Also show a factual bar chart: January 10, February 20, March 15.')
    results['calculator'] = request('fast', 'Make an interactive EMI calculator with adjustable principal 100000, annual rate 12 percent, duration 12 months, monthly EMI, total repayment, total interest and a linked output chart.')
    results['references'] = request('fast', 'Show real reference images of the Eiffel Tower, with source attribution.')
finally:
    (out / 'live-verification.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({mode: {'success':r['success'], 'streamed':r['streamed'], 'seconds':r['seconds']} for mode,r in results['modes'].items()}))
