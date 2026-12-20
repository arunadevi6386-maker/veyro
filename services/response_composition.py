"""Trusted tool execution after schema validation, before final persistence."""
import json
import re
from services.structured_responses import _fenced_parts
from services.message_attachment_storage import store_message_images


def resolve_reference_components(reply, storage_root, user_id):
    parts, retrieved, stored, searched = [], [], {}, False
    for label, original, body in _fenced_parts(reply):
        if label not in ('veyro', 'veyro-ui', 'rich-response') or body is None:
            parts.append(original); continue
        try:
            value = json.loads(body)
        except ValueError:
            parts.append(original); continue
        if not isinstance(value, dict) or value.get('type') != 'media_search':
            parts.append(original); continue
        if searched:
            parts.append('Only one reference search is supported per response.\n'); continue
        searched = True
        from services.reference_media import retrieve_reference_images
        try:
            retrieved = retrieve_reference_images(value['query'])
        except Exception:
            retrieved = []
        if not retrieved:
            parts.append('Reference images could not be retrieved. No image was generated.\n'); continue
        stored = store_message_images(storage_root, user_id, [item['attachment'] for item in retrieved])
        for index, item in enumerate(retrieved):
            visual = {'version': 1, 'type': 'visual', 'kind': 'image', 'attachment_id': stored[index]['id'],
                      'alt': item['caption'], 'caption': item['caption'], 'source_url': item['source_url']}
            parts.append('```veyro\n' + json.dumps(visual, ensure_ascii=False) + '\n```\n')
    text = ''.join(parts).strip()
    if retrieved:
        # A successful trusted result supersedes an ungrounded provider claim
        # that the requested search could not run. Keep the verified visuals.
        text = re.sub(r'(?im)^.*(?:cannot|can.t|unable|nahi|नहीं).*(?:images|pictures|चित्र|search|खोज).*$', '', text)
    return text.strip(), [item['attachment'] for item in retrieved], stored
