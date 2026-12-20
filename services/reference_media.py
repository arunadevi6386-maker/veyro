"""Retrieve real reference images using the configured Tavily integration.

Only provider-returned HTTPS URLs are fetched. DNS is resolved and pinned to a
public IP, TLS is verified for the original hostname, redirects are revalidated,
and decoded media is normalized before private conversation storage.
"""
import base64
import ipaddress
import socket
from urllib.parse import urlsplit, urljoin
import certifi
import urllib3

from services.internet import client
from services.ai import prepare_vision_image
from services.input_protection import ValidatedAttachment

MAX_BYTES = 3 * 1024 * 1024


def public_https(url):
    if not isinstance(url, str) or len(url) > 2048:
        raise ValueError('Invalid media URL.')
    parsed = urlsplit(url)
    try:
        port = parsed.port
    except ValueError as error:
        raise ValueError('Unsupported media URL.') from error
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or port not in (None, 443):
        raise ValueError('Unsupported media URL.')
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)}
    except (OSError, socket.gaierror) as error:
        raise ValueError('Media host could not be resolved.') from error
    if not addresses or any(not ipaddress.ip_address(ip).is_global for ip in addresses):
        raise ValueError('Private media addresses are not supported.')
    return parsed, sorted(addresses)[0]


def fetch_image(url):
    for _ in range(3):
        parsed, address = public_https(url)
        pool = urllib3.HTTPSConnectionPool(address, port=443, server_hostname=parsed.hostname,
                                          assert_hostname=parsed.hostname, cert_reqs='CERT_REQUIRED', ca_certs=certifi.where(),
                                          timeout=urllib3.Timeout(connect=4, read=5), retries=False)
        response = None
        try:
            path = parsed.path or '/'
            if parsed.query: path += '?' + parsed.query
            response = pool.request('GET', path, headers={'Host': parsed.hostname, 'User-Agent': 'Veyro-Reference/1.0'},
                                    preload_content=False, redirect=False)
            if response.status in (301, 302, 303, 307, 308):
                url = urljoin(url, response.headers.get('Location', ''))
                continue
            if response.status != 200: raise ValueError('Image unavailable.')
            mime = response.headers.get('Content-Type', '').split(';')[0].lower()
            if mime not in ('image/png', 'image/jpeg', 'image/webp', 'image/gif'): raise ValueError('Unsupported image content.')
            data = response.read(MAX_BYTES+1, decode_content=False)
            if len(data) > MAX_BYTES: raise ValueError('Reference image exceeds size limit.')
            return prepare_vision_image(data, mime), url
        finally:
            if response is not None: response.close()
            pool.close()
    raise ValueError('Too many media redirects.')


def retrieve_reference_images(query):
    if not isinstance(query, str) or not 2 <= len(query.strip()) <= 180:
        raise ValueError('Invalid reference query.')
    search = client.search(query=query.strip(), search_depth='basic', max_results=3,
                           include_images=True, include_image_descriptions=True)
    result = []
    for item in (search.get('images') or [])[:4]:
        url = item.get('url') if isinstance(item, dict) else item
        try:
            prepared, source_url = fetch_image(url)
        except (ValueError, OSError, urllib3.exceptions.HTTPError):
            continue
        caption = str(item.get('description') or query)[:220] if isinstance(item, dict) else query
        attachment = ValidatedAttachment(position=len(result), kind='image', display_name='Reference image.jpg',
                                         mime_type='image/jpeg', size=len(base64.b64decode(prepared['image_base64'])),
                                         image_base64=prepared['image_base64'], image_mime_type='image/jpeg')
        result.append({'attachment': attachment, 'source_url': source_url, 'caption': caption})
        if len(result) == 3: break
    return result
