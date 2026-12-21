#!/usr/bin/env python3
"""Build only the public attendee roster for GitHub Pages.
Only the allowed public name and seat fields and generation time are written.
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

OUT = Path(sys.argv[1])
OPEN_AT = datetime(2026, 12, 25, 19, 0, tzinfo=timezone(timedelta(hours=7)))
now = datetime.now(timezone.utc)
empty = {"published": False, "people": [], "updatedAt": None}

def save(data):
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')

if now < OPEN_AT:
    save(empty)
    print('Before publication window: empty roster published.')
    sys.exit(0)

url = os.environ.get('PARK_ROSTER_API_URL', '').strip()
parsed = urlsplit(url)
if (parsed.scheme != 'https' or parsed.netloc != 'script.google.com'
    or not parsed.path.startswith('/macros/s/') or not parsed.path.endswith('/exec')
    or parse_qs(parsed.query).get('format') != ['roster']):
    raise SystemExit('Configure Actions secret PARK_ROSTER_API_URL with public /exec?format=roster URL.')

request = urllib.request.Request(url, headers={'User-Agent':'PARK-Public-Roster-GitHub-Action/1.0', 'Accept':'application/json'})
with urllib.request.urlopen(request, timeout=25) as resp:
    raw = resp.read(200_000)
    if len(raw) >= 200_000:
        raise ValueError('API response larger than expected')
    data = json.loads(raw)
if not isinstance(data, dict) or data.get('published') is not True or not isinstance(data.get('people'), list):
    raise ValueError('API did not confirm publication; refusing to replace existing deployed roster')
if len(data['people']) > 56:
    raise ValueError('More than 56 records returned')
people=[]
seats=set()
for person in data['people']:
    if not isinstance(person, dict): raise ValueError('Malformed record')
    name=person.get('name'); seat=person.get('seat')
    if not isinstance(name,str):
        raise ValueError('Invalid name')
    name=name.strip()
    if not (1 <= len(name) <= 120) or any(ch in name for ch in '<>{}\n\r'):
        raise ValueError('Invalid name')
    if type(seat) is not int or not 1 <= seat <= 56 or seat in seats:
        raise ValueError('Invalid / duplicate seat')
    seats.add(seat)
    people.append({'name':name, 'seat':seat})
people.sort(key=lambda p:p['seat'])
updated_at=data.get('updatedAt')
if updated_at is not None:
    if not isinstance(updated_at,str):
        raise ValueError('Invalid updatedAt')
    try:
        parsed_time=datetime.strptime(updated_at,'%d/%m/%Y %H:%M')
        if parsed_time.strftime('%d/%m/%Y %H:%M') != updated_at:
            raise ValueError('Noncanonical time')
    except ValueError as exc:
        raise ValueError('Invalid updatedAt') from exc
save({'published':True,'people':people,'updatedAt':updated_at})
print(f'Published {len(people)} approved attendees; private data omitted.')
