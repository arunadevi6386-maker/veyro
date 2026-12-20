"""Real Microsoft Edge controls, mobile layout, persistence and upload integration."""
import io
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from PIL import Image
from playwright.sync_api import expect
from database import create_conversation, save_message
from services.response_tools import validate_tool
from tests.test_ai_intelligence_core import calculator, form, fence

OUT = Path('artifacts/ui-validation/ai-intelligence-core-functionality/screenshots')


def capture(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=OUT / (name + '.png'))


def open_response(ui, owner, text):
    page, client, errors = ui
    conversation = create_conversation(owner, 'Intelligence controls')
    # Load saved conversations from the desktop shell, then exercise the
    # mobile layout after the persisted state is active.
    page.set_viewport_size({'width': 1280, 'height': 900})
    save_message(conversation, 'assistant', text)
    page.reload()
    if page.locator('#mobileMenuBtn').is_visible():
        page.locator('#mobileMenuBtn').click()
    page.get_by_text('Intelligence controls',exact=True).click()
    page.wait_for_function('id => Number(activeConversationId) === id',arg=conversation)
    return page, client, errors, conversation


@pytest.mark.parametrize('width,height',[(1440,900),(390,844)])
def test_calculator_form_preview_diagram_and_table(ui, browser_owner, monkeypatch, width, height):
    graph = {'version':1,'type':'diagram','title':'Publishing process','layout':'hierarchy', 'nodes':[{'id':'a','label':'Draft'},{'id':'b','label':'Review'},{'id':'c','label':'Publish'}],'edges':[{'from':'a','to':'b'},{'from':'b','to':'c','label':'Approved'}]}
    table = {'version':1,'type':'table','title':'Provided data','columns':['Month','Count'],'rows':[['Jan',10],['Feb',20]]}
    preview = {'version':1,'type':'preview','title':'Headline preview','fields':[{'id':'headline','label':'Headline','kind':'text','value':'Hello'}],'template':'Preview: {headline}'}
    body = '\n'.join(fence(validate_tool(v)) for v in (calculator(), form(), preview, graph, table))
    page, client, errors, conversation = open_response(ui,browser_owner,body)
    page.set_viewport_size({'width':width,'height':height})
    tool = page.locator('.veyro-tool-calculator')
    expect(tool.locator('[data-output-id=payment]')).to_contain_text('8,884.88')
    calls = []
    page.on('request',lambda req: calls.append(req.url) if req.url.endswith('/ask') else None)
    tool.get_by_label('Annual rate',exact=False).fill('0')
    expect(tool.locator('[data-output-id=payment]')).to_contain_text('8,333.33')
    expect(tool.locator('[data-output-id=interest]')).to_contain_text('0 INR')
    assert not calls
    tool.scroll_into_view_if_needed(); capture(page,f'calculator-{width}')
    tool.get_by_label('Months',exact=True).fill('0')
    expect(tool.locator('span[role=status]')).to_contain_text('outside its range')
    tool.get_by_label('Months',exact=True).fill('12')
    preview_control = page.locator('.veyro-tool-preview').get_by_label('Headline',exact=True)
    preview_control.fill('<img src=x onerror=alert(1)>')
    expect(page.locator('.veyro-tool-preview .veyro-tool-results')).to_have_text('Preview: <img src=x onerror=alert(1)>')
    assert page.locator('.veyro-tool-preview img').count() == 0
    page.locator('.veyro-tool-diagram').scroll_into_view_if_needed(); capture(page,f'diagram-table-{width}')
    assert page.locator('#chat').evaluate('el => el.scrollWidth <= el.clientWidth')
    entry = page.locator('.veyro-tool-form')
    entry.get_by_label('Project name',exact=False).fill('Atlas')
    entry.get_by_label('Features',exact=True).select_option(['gallery','contact'])
    entry.get_by_label('Public preview',exact=True).check()
    entry.scroll_into_view_if_needed(); capture(page,f'form-{width}')
    monkeypatch.setattr('app.stream_text',lambda *a,**k: __import__('services.ai',fromlist=['ProviderTextStream']).ProviderTextStream('test','fixture',iter(['Atlas includes Gallery and Contact.'])))
    entry.get_by_role('button',name='Next').click()
    expect(entry.get_by_role('status')).to_have_text('Selection submitted')
    expect(page.locator('#chat')).to_contain_text('Atlas includes Gallery and Contact.')
    # Restore the desktop shell before reloading so the persisted-conversation
    # assertion does not depend on a closed mobile drawer from the prior step.
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.reload()
    page.get_by_text('Intelligence controls',exact=True).click()
    expect(page.locator('.veyro-tool-form').get_by_label('Project name',exact=False)).to_have_value('Atlas')
    expect(page.locator('.veyro-tool-form').get_by_label('Public preview',exact=True)).to_be_checked()
    expect(page.locator('.veyro-tool-form').get_by_role('status')).to_have_text('Selection submitted')
    capture(page,f'conversation-restored-{width}')
    assert not errors


@pytest.mark.parametrize('composer',['normal','compact','typewriter'])
def test_image_send_and_owned_history_in_each_composer(ui, monkeypatch, composer):
    page, client, errors = ui
    page.evaluate("mode => { userPreferences.composer_mode = mode === 'typewriter' ? 'normal' : mode; userPreferences.typewriter_enabled = mode === 'typewriter'; renderInterfacePreferences(); }",composer)
    calls = []
    def describe(prompt, attachments):
        calls.append(attachments)
        return [{'positions':(0,), 'display_name':'sample.webp','text':'The controlled fixture contains a blue rectangle.'}]
    monkeypatch.setattr('app.describe_images',describe)
    picture = io.BytesIO(); Image.new('RGB',(240,140),'blue').save(picture,format='WEBP')
    page.locator('#imageInput').set_input_files({'name':'sample.webp','mimeType':'image/webp','buffer':picture.getvalue()})
    page.locator('#message').fill('Describe this image')
    page.locator('#sendBtn').click()
    expect(page.locator('#chat')).to_contain_text('controlled fixture contains a blue rectangle',timeout=15000)
    assert len(calls) == 1 and calls[0][0].image_base64
    capture(page,f'image-sent-{composer}')
    assert not errors


def test_scatter_and_custom_options(ui,browser_owner,monkeypatch):
    options = {'version':1,'type':'options','title':'Choose direction','mode':'multiple','custom_input':True,'submit_label':'Next','options':[{'id':'a','label':'First'},{'id':'b','label':'Second'}]}
    scatter = {'version':1,'type':'chart','chart_type':'scatter','title':'Measured points','labels':['A','B','C'],'x_values':[1,5,10],'values':[10,20,30]}
    page,_,errors,_ = open_response(ui,browser_owner,fence(options)+'\n'+fence(scatter))
    expect(page.locator('.veyro-chart-scatter')).to_be_visible()
    monkeypatch.setattr('app.stream_text',lambda *a,**k: __import__('services.ai',fromlist=['ProviderTextStream']).ProviderTextStream('test','fixture',iter(['Continuing with your custom direction.'])))
    entry = page.locator('.veyro-response-options')
    entry.get_by_label('Your own answer',exact=False).fill('A peaceful monochrome portfolio')
    entry.get_by_role('button',name='Next').click()
    expect(entry.get_by_role('status')).to_have_text('Selection submitted')
    assert not errors
