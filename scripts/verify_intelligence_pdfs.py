"""Generate and render the six required actual PDF samples."""
import io
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from services.pdf_generation import create_pdf
from PIL import Image, ImageDraw
from pypdf import PdfReader
import pymupdf

out = ROOT/'artifacts/ui-validation/ai-intelligence-core-functionality/pdf-samples'
out.mkdir(parents=True,exist_ok=True)
picture = Image.new('RGB',(600,260),'#f2f5f9'); draw = ImageDraw.Draw(picture)
draw.rectangle((30,50,180,180),fill='#345b85'); draw.text((230,80),'ORCHID 742',fill='black',font_size=36)
buffer = io.BytesIO(); picture.save(buffer,format='PNG')
image_id = 'sampleimage0123456789abcdef'
def fence(value): return '```veyro\n'+json.dumps(value,ensure_ascii=False)+'\n```'
chart = {'version':1,'type':'chart','chart_type':'bar','title':'Provided monthly counts','labels':['Jan','Feb','Mar'],'values':[10,20,15]}
samples = {
    'english': '# Project Notes\n\n## Purpose\nA readable local document with paragraphs and lists.\n\n- Review the proposal\n- Record the decision\n- Confirm the next step',
    'hindi': '# जल चक्र\n\n## प्रक्रिया का परिचय\nसूर्य की गर्मी से पानी भाप बनकर ऊपर उठता है। ठंडी हवा में भाप संघनित होकर बादल बनाती है।\n\n## देवनागरी परीक्षण\nकृषि, शिक्षा, दृष्टि, क्षत्रिय, श्रद्धा, प्रज्ञा, हिंदी और विज्ञान।\n\n- वाष्पीकरण\n- संघनन\n- वर्षा',
    'mixed': '# Learning Notes / अध्ययन नोट्स\n\n## Water / जल\nWater is essential for life. जल जीवन के लिए आवश्यक है।\n\nPractice, observation and reflection support learning. अभ्यास, निरीक्षण और चिंतन सीखने में सहायता करते हैं।',
    'tables': '# Measurement Table\n\n| Month / महीना | Count / संख्या |\n| --- | --- |\n| January / जनवरी | 10 |\n| February / फरवरी | 20 |\n| March / मार्च | 15 |',
    'visuals': '# Visual Evidence\n\n'+fence(chart)+'\n\n'+fence({'version':1,'type':'visual','kind':'image','attachment_id':image_id,'alt':'Blue rectangle and ORCHID 742','caption':'Controlled local image used for verification.'})+'\n\n'+fence({'version':1,'type':'diagram','title':'Review flow','layout':'flow','nodes':[{'id':'a','label':'Draft'},{'id':'b','label':'Review'}],'edges':[{'from':'a','to':'b'}]}),
    'multipage': '# Field Guide\n\n'+ '\n\n<!-- pagebreak -->\n\n'.join('## Section '+str(i)+'\n\n'+('Careful observation makes the record useful. स्पष्ट जानकारी और सही संदर्भ आवश्यक हैं।\n\n'*6) for i in range(1,4)),
}
results = {}
for name, source in samples.items():
    meta = create_pdf(out/'private',1,source,media={image_id:buffer.getvalue()})
    path = out/f'{name}.pdf'; path.write_bytes((out/'private'/meta['storage_key']).read_bytes())
    reader = PdfReader(path,strict=True)
    document = pymupdf.open(path)
    for page in document:
        page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(out/f'{name}-page-{page.number+1}.png')
    results[name] = {'path':str(path),'bytes':path.stat().st_size,'pages':len(reader.pages),
                     'text_characters':[len(p.extract_text() or '') for p in reader.pages]}
    document.close()
(out/'verification.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
