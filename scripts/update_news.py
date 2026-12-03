"""Refresh the public news feed from publisher feeds and the USDA report index."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from lxml import etree, html

SITE = Path(__file__).resolve().parents[1] / 'site'
TAIPEI = ZoneInfo('Asia/Taipei')
PREFIX = 'window.FLOW_NEWS_AUTO = '
SPLASH = 'https://splash247.com/category/sector/dry-cargo/feed/'
HELLENIC = 'https://www.hellenicshippingnews.com/feed/'
WORLDSTEEL = 'https://worldsteel.org/feed/'
USDA = 'https://www.ams.usda.gov/services/transportation-analysis/gtr'
SOURCES = (
    ('Splash 247', SPLASH),
    ('Hellenic Shipping News', HELLENIC),
    ('世界鋼鐵協會', WORLDSTEEL),
    ('USDA AMS', USDA),
)
TOPICS = (
    ('companies', r'\b(?:Wisdom Marine|U-Ming Marine|U-Ming Shipping|China Navigation Corporation of Taiwan|Taiwan Navigation|Sincere Navigation|Shih Wei Navigation|Franbo)\b'),
    ('iron', r'\b(?:iron ore|simandou|crude steel|steel demand|steel short range outlook|steel statistical yearbook|port hedland)\b'),
    ('grain', r'\b(?:grains?|soybeans?|maize|wheat|corn|oilseeds?|wasde)\b'),
    ('freight', r'\b(?:dry bulk|dry cargo|bulk carriers?|bulk trade|bulkers?|capesizes?|supramaxes?|baltic dry index|baltic capesize index)\b'),
)
TOPICS = tuple((key, re.compile(pattern, re.I)) for key, pattern in TOPICS)
LIMIT = 48
DAYS = 30


def download(url):
    request = Request(url, headers={'User-Agent': 'BulkFlowNews/1.0',
                                    'Accept': 'application/rss+xml, application/xml, text/html;q=0.9'})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=12) as response:
                data = response.read(2_000_001)
                if len(data) > 2_000_000:
                    raise ValueError('Response exceeds 2 MB')
                return data
        except (TimeoutError, URLError) as error:
            if attempt or isinstance(error, HTTPError) and error.code not in (429, 500, 502, 503, 504):
                raise
            sleep(2)


def article_url(url, base):
    parts = urlsplit(urljoin(base, url))
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password:
        raise ValueError('Invalid article link')
    query = [(name, value) for name, value in parse_qsl(parts.query, keep_blank_values=True)
             if not name.lower().startswith('utm_')]
    return parts._replace(fragment='', query=urlencode(query)).geturl()


def plain_text(value):
    return ' '.join(html.fragment_fromstring(value or ' ', create_parent=True).text_content().split())


def parse_rss(data, name, url):
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    nodes = etree.fromstring(data, parser=parser).findall('./channel/item')
    if not nodes:
        raise ValueError('No RSS articles were found')
    entries = []
    readable_metadata = 0
    for node in nodes:
        title = plain_text(node.findtext('title'))
        raw_url = node.findtext('link', '').strip()
        try:
            if not title or not raw_url:
                continue
            link = article_url(raw_url, url)
            stamp = parsedate_to_datetime(node.findtext('pubDate', ''))
            published = stamp.astimezone(TAIPEI).date() if stamp.tzinfo else stamp.date()
        except (ValueError, TypeError, OverflowError):
            continue
        readable_metadata += 1
        category = next((key for key, pattern in TOPICS if pattern.search(title)), None)
        if category is None:
            continue
        description = plain_text(node.findtext('description'))
        words = description.split()
        excerpt = ' '.join(words[:18])
        entries.append(dict(
            published=published.isoformat(), category=category, source=name,
            title=title, summary=(excerpt + '…' if len(words) > 18 else excerpt)[:220], url=link,
        ))
    if not readable_metadata:
        raise ValueError('No articles had valid titles, publication dates and links')
    return entries


def parse_usda(data, name, url):
    entries = []
    for href in html.fromstring(data).xpath('//a/@href'):
        match = re.search(r'/GTR(\d{8})\.pdf(?:[?#].*)?$', href, re.I)
        if not match:
            continue
        day = datetime.strptime(match[1], '%m%d%Y').date()
        entries.append(dict(
            published=day.isoformat(), category='grain', source=name,
            title=f'美國農業部穀物運輸週報 · {day:%Y/%m/%d}',
            summary='週報收錄美國穀物運輸量及費率，涵蓋海運、駁船、鐵路與卡車。可由原文查閱最新海運報價。',
            url=article_url(href, url),
        ))
    if not entries:
        raise ValueError('No dated Grain Transportation Report link was found')
    return entries


def fetch(source):
    name, url = source
    try:
        parser = parse_usda if url == USDA else parse_rss
        return name, parser(download(url), name, url), None
    except (OSError, ValueError, etree.LxmlError) as error:
        return name, [], f'{type(error).__name__}: {error}'


def cache_bytes(payload):
    return (PREFIX + json.dumps(payload, ensure_ascii=False, indent=2) + ';\n').encode()


def read_cache(path):
    text = path.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError('Invalid news feed cache format')
    payload = json.loads(text[len(PREFIX):-1])
    for item in payload['items']:
        date.fromisoformat(item['published'])
        article_url(item['url'], '')
    return payload


def merge(previous, results, today):
    if all(error for _, _, error in results):
        return previous
    cutoff = (today - timedelta(days=DAYS)).isoformat()
    end = today.isoformat()
    items = {item['url']: item for item in previous['items']}
    for _, articles, _ in results:
        for item in articles:
            if cutoff <= item['published'] <= end:
                items[item['url']] = item
    items = [item for item in items.values() if cutoff <= item['published'] <= end]
    items.sort(key=lambda item: (item['published'], item['url']), reverse=True)
    return dict(checked=end, items=items[:LIMIT])


def atomic_write(path, data):
    staged = path.with_suffix(path.suffix + '.tmp')
    staged.write_bytes(data)
    staged.replace(path)


def update(site, check_only):
    cache = site / 'news-feed.js'
    index = site / 'index.html'
    previous = read_cache(cache)
    now = datetime.now(TAIPEI).date()
    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        results = list(pool.map(fetch, SOURCES))
    payload = merge(previous, results, now)
    for name, articles, error in results:
        print(f'{name}: {error or f"{len(articles)} matching entries"}', flush=True)
    prior_urls = {item['url'] for item in previous['items']}
    new_count = sum(item['url'] not in prior_urls for item in payload['items'])
    failed = sum(bool(error) for _, _, error in results)
    status = ('來源全數失敗，保留原有新聞' if failed == len(results)
              else f'新增 {new_count} 則，有效新聞 {len(payload["items"])} 則')
    lines = ['## 新聞來源查核', '', status, '', '| 來源 | 結果 |', '| --- | --- |']
    for name, articles, error in results:
        result = f'失敗 · {error.partition(":")[0]}' if error else f'完成 · {len(articles)} 則符合主題'
        lines.append(f'| {name} | {result} |')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as summary:
            summary.write('\n'.join(lines) + '\n')
    print(status)
    if check_only or payload == previous:
        return
    content = cache_bytes(payload)
    digest = sha256(content).hexdigest()[:12]
    markup, changes = re.subn(r'(?<=src=")news-feed\.js(?:\?v=[a-f0-9]+)?(?=")',
                              f'news-feed.js?v={digest}', index.read_text(encoding='utf-8'))
    if changes != 1:
        raise ValueError('Expected one news-feed.js reference in site/index.html')
    atomic_write(cache, content)
    atomic_write(index, markup.encode())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true', help='Check live sources without changing site files.')
    parser.add_argument('--site', type=Path, default=SITE)
    args = parser.parse_args()
    update(args.site, args.check_only)
