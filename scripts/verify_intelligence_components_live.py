"""Small live acceptance probe for the post-fix interactive/reference paths."""
import json, os, secrets, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv
load_dotenv(ROOT / '.env', encoding='utf-8-sig')
workspace = Path(tempfile.mkdtemp(prefix='veyro-components-live-'))
os.environ.update(DATABASE_URL='', DATABASE_PATH=str(workspace / 'review.db'), SECRET_KEY=secrets.token_urlsafe(32),
                  VEYRO_DISABLE_SMART_TITLE_BACKGROUND='1', VEYRO_LOAD_TEST_MODE='0', ADMIN_EMAIL='', ADMIN_PASSWORD='')
from app import app
from database import create_user, get_user_by_email
from services import ai
app.config.update(GENERATED_FILES_ROOT=str(workspace / 'pdfs'), MESSAGE_ATTACHMENTS_ROOT=str(workspace / 'images'))
create_user('Components live QA', 'components-live@example.com', secrets.token_urlsafe(24))
owner = get_user_by_email('components-live@example.com')['id']
client = app.test_client()
with client.session_transaction() as session:
    session['user_id'] = owner; session['role'] = 'user'
ai._MODEL_ROUTER.cooldown.record_authentication_failure('openrouter')
ai._MODEL_ROUTER.cooldown.record_unavailable_model('nvidia', 'meta/llama-3.2-90b-vision-instruct')

def ask(message):
    response = client.post('/ask', data={'message': message, 'effective_mode': 'fast', 'response_mode': 'fast', 'chat_stream': 'true'})
    frames = [json.loads(line) for line in response.get_data(as_text=True).splitlines() if line.strip()]
    final = next((frame for frame in reversed(frames) if frame.get('type') == 'final'), {})
    return {'http_status': response.status_code, 'success': bool(final), 'reply': final.get('reply', ''),
            'generated_files': final.get('generated_files', []), 'frames': len(frames)}

results = {'workspace': str(workspace), 'calculator': ask('Make an interactive EMI calculator with principal 100000, annual rate 12 percent, duration 12 months, monthly EMI, total repayment and total interest.'),
           'references': ask('Show real reference images of the Eiffel Tower with source attribution.')}
(ROOT / 'artifacts/ui-validation/ai-intelligence-core-functionality/live-components-verification.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({key: {'success': value['success'], 'http_status': value['http_status']} for key, value in results.items() if key != 'workspace'}))
