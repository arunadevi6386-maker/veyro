"""End-to-end contracts for trusted tools, private context, and real artifacts."""
import io
import json
import math
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image
from pypdf import PdfReader
from services.response_tools import validate_tool, evaluate_expression, validate_answers
from services.structured_responses import validate_response_components
from services.pdf_generation import create_pdf, detect_pdf_intent, inline_pdf_content, PDFGenerationError
from services.request_deduplication import RequestReceipts
from services.model_router import ProviderCooldown
from services.ai import ProviderTextStream


def fence(value):
    return '```veyro\n' + json.dumps(value, ensure_ascii=False) + '\n```'


def calculator():
    return {'version':1, 'type':'calculator', 'title':'Loan explorer', 'chart':True,
        'fields':[
            {'id':'principal','label':'Principal','kind':'number','min':0,'max':10000000,'step':1000,'value':100000},
            {'id':'rate','label':'Annual rate','kind':'slider','min':0,'max':30,'step':.5,'value':12},
            {'id':'months','label':'Months','kind':'number','min':1,'max':1200,'step':1,'value':12},
        ], 'outputs':[
            {'id':'payment','label':'Monthly EMI','unit':'INR','expression':{'op':'emi','args':[{'input':n} for n in ('principal','rate','months')]}},
            {'id':'total','label':'Total repayment','unit':'INR','expression':{'op':'multiply','args':[{'input':'payment'},{'input':'months'}]}},
            {'id':'interest','label':'Total interest','unit':'INR','expression':{'op':'subtract','args':[{'input':'total'},{'input':'principal'}]}},
        ]}


def form():
    return {'version':1, 'type':'form', 'title':'Plan details','submit_label':'Next', 'fields':[
        {'id':'name','label':'Project name','kind':'text','required':True},
        {'id':'pages','label':'Pages','kind':'number','min':1,'max':30,'step':1,'value':3},
        {'id':'features','label':'Features','kind':'multiselect','options':[{'id':'gallery','label':'Gallery'},{'id':'contact','label':'Contact'}]},
        {'id':'public','label':'Public preview','kind':'checkbox'},
    ]}


@pytest.mark.parametrize('annual,months,expected', [(0,12,100000/12),(12,12,8884.878867834168),(6,360,599.5505251527569)])
def test_emi_and_linked_totals(annual, months, expected):
    tool = validate_tool(calculator())
    values = {'principal':100000,'rate':annual,'months':months}
    for output in tool['outputs']:
        values[output['id']] = evaluate_expression(output['expression'], values)
    assert values['payment'] == pytest.approx(expected)
    assert values['interest'] == pytest.approx(values['payment']*months-100000)


@pytest.mark.parametrize('expression', ["alert(1)", {'op':'eval','args':[1,2]}, {'input':'secret'}, {'op':'divide','args':[1]}, {'op':[],'args':[1,2]}])
def test_untrusted_calculation_is_rejected(expression):
    tool = calculator(); tool['outputs'][0]['expression'] = expression
    assert 'could not be displayed' in validate_response_components(fence(tool))


@pytest.mark.parametrize('expr', [{'op':'divide','args':[1,0]}, {'op':'power','args':[100,1200]}, {'op':'emi','args':[100,-1,10]}, {'op':'emi','args':[100,1,0]}])
def test_math_errors_are_explicit(expr):
    with pytest.raises(ValueError): evaluate_expression(expr, {})


def test_form_partial_answers_and_unknown_choices():
    group = validate_tool(form())
    assert validate_answers(group, {'name':'Atlas'}) == {'name':'Atlas'}
    for bad in ({}, {'name':'Atlas','features':['hacked']}, {'name':'Atlas','pages':float('inf')}, {'name':'Atlas','public':'yes'}, {'name':'Atlas','unknown':'value'}):
        with pytest.raises(ValueError): validate_answers(group, bad)


def test_nested_expression_budget():
    tool = calculator(); expression = 1
    for _ in range(20): expression = {'op':'add','args':[1,expression]}
    tool['outputs'][0]['expression'] = expression
    assert 'could not be displayed' in validate_response_components(fence(tool))


def test_graph_and_scatter_validate_dimensions_and_grounding():
    graph = {'version':1,'type':'diagram','title':'Branch','layout':'hierarchy', 'nodes':[{'id':'a','label':'Start'},{'id':'b','label':'Review'},{'id':'c','label':'Revise'}], 'edges':[{'from':'a','to':'b'},{'from':'b','to':'c'}]}
    assert 'could not' not in validate_response_components(fence(graph))
    graph['edges'][0]['to'] = 'missing'
    assert 'could not' in validate_response_components(fence(graph))
    chart = {'version':1,'type':'chart','chart_type':'scatter','labels':['A','B'],'x_values':[1,2], 'values':[10,20]}
    assert 'could not' not in validate_response_components(fence(chart), evidence_text='1 2 10 20')
    assert 'could not' in validate_response_components(fence(chart), evidence_text='1 2 10')


def test_request_receipts_prevent_duplicate_work_and_cross_account_reuse():
    receipts = RequestReceipts()
    assert receipts.begin(1,'uuid','payload') == (True,None)
    assert receipts.begin(1,'uuid','payload') == (False,None)
    assert receipts.begin(2,'uuid','payload') == (True,None)
    with pytest.raises(ValueError): receipts.begin(1,'uuid','different')
    receipts.finish((1,'uuid'), {'reply':'one artifact'})
    assert receipts.begin(1,'uuid','payload') == (False, {'reply':'one artifact'})


def test_rate_limit_first_failure_retry_after_daily_and_auth_quarantine():
    clock = [0]; cooldown = ProviderCooldown(clock=lambda: clock[0])
    cooldown.record_rate_limit('gemini','preview',120,'daily')
    clock[0] = 3600
    assert not cooldown.is_available('gemini','preview')
    assert cooldown.is_available('gemini','fast')
    cooldown.record_authentication_failure('openrouter')
    assert not cooldown.is_available('openrouter','any-model')


def test_public_media_rejects_internal_and_credential_urls():
    from services.reference_media import public_https
    for url in ('file:///etc/passwd','http://example.com/a.png','https://user:pass@example.com/a.png','https://localhost/a.png','https://127.0.0.1/a.png','https://[::1]/a.png'):
        with pytest.raises(ValueError): public_https(url)
    with patch('services.reference_media.socket.getaddrinfo', return_value=[(2,1,6,'',('169.254.169.254',443))]):
        with pytest.raises(ValueError): public_https('https://public.example/a.png')


def test_hindi_mixed_pdf_tables_and_pages(tmp_path):
    content = '# जल चक्र / Water Cycle\n\nकृषि, शिक्षा, दृष्टि, प्रक्रिया और विज्ञान।\n\n<!-- pagebreak -->\n\n## Summary\n\n| चरण | State |\n| --- | --- |\n| वाष्पीकरण | Vapor |\n| संघनन | Clouds |'
    metadata = create_pdf(tmp_path, 1, content)
    path = tmp_path / metadata['storage_key']
    reader = PdfReader(path, strict=True)
    assert len(reader.pages) == 2
    assert 'Summary' in reader.pages[1].extract_text()
    assert path.read_bytes().startswith(b'%PDF-')
    assert inline_pdf_content('Create a PDF: Time: 12:30') == 'Time: 12:30'
    assert detect_pdf_intent('जल चक्र की पीडीएफ बनाइए')
    assert not detect_pdf_intent('Do not create a PDF')


@pytest.fixture
def owned_client(browser_owner, tmp_path, monkeypatch):
    from app import app
    from database import create_conversation
    monkeypatch.setitem(app.config,'GENERATED_FILES_ROOT',str(tmp_path/'pdf'))
    monkeypatch.setitem(app.config,'MESSAGE_ATTACHMENTS_ROOT',str(tmp_path/'images'))
    monkeypatch.setattr('app.enforce_limit', lambda *a: None)
    client = app.test_client(); conversation = create_conversation(browser_owner,'Intelligence QA')
    with client.session_transaction() as session:
        session['user_id'] = browser_owner; session['role'] = 'user'; session['conversation_id'] = conversation
    return client, conversation


def test_streamed_pdf_creates_download_and_duplicate_request_returns_same_file(owned_client, monkeypatch):
    from app import app
    client, conversation = owned_client
    calls = []
    def stream(*a, **kw):
        calls.append(kw)
        return ProviderTextStream('test','fixture',iter(['# Real document\n\nOne page.']))
    monkeypatch.setattr('app.stream_text',stream)
    request = {'message':'Create a PDF about testing','chat_stream':'true','client_request_id':str(uuid.uuid4())}
    response = client.post('/ask',data=request)
    final = json.loads(response.get_data(as_text=True).splitlines()[-1])
    assert final['type'] == 'final' and len(final['generated_files']) == 1
    file = final['generated_files'][0]
    with client.get(file['url']+'?download=1') as download:
        assert download.status_code == 200 and download.mimetype == 'application/pdf'
        assert PdfReader(io.BytesIO(download.data)).pages
        assert 'attachment;' in download.headers['Content-Disposition']
    replay = client.post('/ask',data=request).get_json()
    assert replay['generated_files'] == final['generated_files'] and len(calls) == 1
    assert client.get(f'/conversation/{conversation}').get_json()[-1]['generated_files'] == final['generated_files']
    with app.test_client().get(file['url']) as unauthenticated:
        assert unauthenticated.status_code == 401


def test_pdf_stream_failure_has_specific_error_no_false_card(owned_client, monkeypatch):
    client, _ = owned_client
    monkeypatch.setattr('app.stream_text',lambda *a,**kw:ProviderTextStream('test','fixture',iter(['# Content'])))
    def fail(*a,**kw): raise PDFGenerationError('pdf_generation_failed','PDF could not be saved.',500)
    monkeypatch.setattr('app.create_pdf',fail)
    frames = [json.loads(line) for line in client.post('/ask',data={'message':'Create a PDF','chat_stream':'true'}).get_data(as_text=True).splitlines()]
    assert frames[-1]['error_code'] == 'pdf_generation_failed'
    assert not any(f.get('generated_files') for f in frames)


def test_form_submission_continues_once_with_owned_values_and_restores(owned_client, monkeypatch):
    from database import save_message
    client, conversation = owned_client
    source = fence(validate_tool(form())); message_id = save_message(conversation, 'assistant', source)
    if not message_id:
        from database import load_message_records
        message_id = load_message_records(conversation)[-1]['id']
    seen = []
    def complete(messages,**kw): seen.append(messages); return 'Atlas will have a Gallery.'
    monkeypatch.setattr('app.complete_text',complete)
    data = {'conversation_id':conversation,'option_selection':json.dumps({'message_id':message_id,'values':{'name':'Atlas','features':['gallery']}})}
    response = client.post('/ask',data=data)
    assert response.status_code == 200
    assert 'Gallery' in seen[0][-1]['content']
    assert client.post('/ask',data=data).status_code == 409
    history = client.get(f'/conversation/{conversation}').get_json()
    assert history[-2]['selected_context']['values']['name'] == 'Atlas'


def test_image_followup_resends_actual_stored_bytes_and_context(owned_client, monkeypatch):
    client, _ = owned_client
    picture = io.BytesIO(); Image.new('RGB',(100,80),'blue').save(picture,format='PNG')
    calls = []
    def describe(prompt, attachments):
        calls.append((prompt, attachments))
        return [{'positions':(0,),'display_name':'sample.png','text':'A blue rectangle.'}] if attachments else []
    monkeypatch.setattr('app.describe_images', describe)
    first = client.post('/ask',data={'message':'Inspect the image','attachments':(io.BytesIO(picture.getvalue()),'sample.png')})
    assert first.status_code == 200
    second = client.post('/ask',data={'message':'What is the colour in that image?','effective_mode':'smart'})
    assert second.status_code == 200
    assert calls[1][1][0].image_base64 == calls[0][1][0].image_base64
    assert 'A blue rectangle.' in calls[1][0]


def test_document_followup_retains_private_content(owned_client, monkeypatch):
    client, conversation = owned_client
    prompts = []
    def complete(messages,**kw): prompts.append(messages); return 'The marker is ACORN-934.'
    monkeypatch.setattr('app.complete_text',complete)
    assert client.post('/ask',data={'message':'Read this','attachments':(io.BytesIO(b'Hidden document marker ACORN-934'),'notes.txt')}).status_code == 200
    assert client.post('/ask',data={'message':'Repeat the document marker'}).status_code == 200
    assert any('Hidden document marker ACORN-934' in m['content'] for m in prompts[-1])
    assert 'Hidden document marker' not in str(client.get(f'/conversation/{conversation}').get_json())
