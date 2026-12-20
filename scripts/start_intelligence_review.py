"""Loopback-only review app with disposable data and existing authorized providers."""
import json
import os
from pathlib import Path
import secrets
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dotenv import load_dotenv
load_dotenv(ROOT/'.env',encoding='utf-8-sig')
evidence = ROOT/'artifacts/ui-validation/ai-intelligence-core-functionality'
workspace = Path(json.loads((evidence/'live-verification.json').read_text(encoding='utf-8'))['workspace'])
os.environ.update(DATABASE_URL='',DATABASE_PATH=str(workspace/'review.db'),SECRET_KEY=secrets.token_urlsafe(32),
                  VEYRO_DISABLE_SMART_TITLE_BACKGROUND='1',VEYRO_LOAD_TEST_MODE='0',ADMIN_EMAIL='',ADMIN_PASSWORD='')
from app import app
from services.ai import _MODEL_ROUTER
from database import get_user_by_email
from flask import session,redirect
app.config.update(GENERATED_FILES_ROOT=str(workspace/'pdfs'),MESSAGE_ATTACHMENTS_ROOT=str(workspace/'images'))
_MODEL_ROUTER.cooldown.record_authentication_failure('openrouter')
_MODEL_ROUTER.cooldown.record_unavailable_model('nvidia','meta/llama-3.2-90b-vision-instruct')
_MODEL_ROUTER.cooldown.record_rate_limit('gemini','gemini-3-flash-preview',16709,'daily')
@app.get('/local-review')
def local_review():
    # This route exists only in this loopback disposable QA process.
    session.clear(); session['user_id']=get_user_by_email('intelligence-live@example.com')['id']; session['role']='user'
    return redirect('/')
if __name__ == '__main__':
    print('LOCAL_REVIEW_READY http://127.0.0.1:5163/local-review',flush=True)
    app.run(host='127.0.0.1',port=5163,debug=False,use_reloader=False,threaded=True)
