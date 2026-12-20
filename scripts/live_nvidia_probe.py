import json
import time
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
load_dotenv('.env', encoding='utf-8-sig')
from services import ai
from services.model_router import TEXT_GENERAL, TEXT_REASONING

ai._MODEL_ROUTER.cooldown.record_authentication_failure('openrouter')
ai._MODEL_ROUTER.cooldown.record_rate_limit('gemini', 'gemini-3-flash-preview', 3600, 'daily')
results = {}
for name, stage, prompt in (
    ('normal', TEXT_GENERAL, 'Answer in one sentence: what is evaporation?'),
    ('smart', TEXT_REASONING, 'Compare evaporation and condensation in two sentences.'),
    ('think', TEXT_REASONING, 'Solve: if 3 tanks hold 12 liters each, how many liters? Give the result and a short summary.'),
    ('research', TEXT_REASONING, 'Synthesize this supplied evidence: source A says water cycles continuously. Answer in one sentence.'),
):
    started = time.monotonic()
    try:
        result = ai.complete_text(
            [{'role': 'system', 'content': 'Answer directly; no hidden reasoning.'}, {'role': 'user', 'content': prompt}],
            temperature=.2, max_tokens=256, request_class=stage,
        )
        results[name] = {'success': True, 'elapsed': round(time.monotonic() - started, 2),
                         'provider': ai.last_result_metadata().get('provider'), 'reply': result[:500]}
    except Exception as error:
        results[name] = {'success': False, 'elapsed': round(time.monotonic() - started, 2),
                         'error': type(error).__name__, 'provider': getattr(error, 'provider', None),
                         'status': getattr(error, 'status_code', None), 'retry_after': getattr(error, 'retry_after', None)}
Path('artifacts/ui-validation/ai-intelligence-core-functionality/live-nvidia-probe.json').write_text(
    json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8',
)
print(json.dumps(results, ensure_ascii=False))
