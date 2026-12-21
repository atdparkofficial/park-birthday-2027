#!/usr/bin/env python3
"""Build only public, anonymization-filtered attendee roster for GitHub Pages.
Never read/write payment, phone, timestamp, admin notes or other private fields.
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

OUT = Path(sys.argv[1])
OPEN_AT = datetime(2026, 12, 25, 19, 0, tzinfo=timezone(timedelta(hours=7)))
now = datetime.now(timezone.utc)
empty = {"published": False, "people": [], "updatedAt": None}

def save(data):
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')

# IMPORTANT: never fetch private data before publication window begins.
if now < OPEN_AT:
    save(empty)
    print('Before publication window: empty roster published.')
    sys.exit(0)

url = os.environ.get('PARK_ROSTER_API_URL', '').strip()
if not url or not url.startswith('https://script.google.com/macros/s/') or '?format=roster' not in url:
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
    if not isinstance(name,str) or not (1 <= len(name) <= 120) or any(ch in name for ch in '<>{}\n\r'):
        raise ValueError('Invalid name')
    if type(seat) is not int or not 1 <= seat <= 56 or seat in seats:
        raise ValueError('Invalid / duplicate seat')
    seats.add(seat)
    people.append({'name':name.strip(), 'seat':seat})
people.sort(key=lambda p:p['seat'])
save({'published':True,'people':people,'updatedAt':data.get('updatedAt') if isinstance(data.get('updatedAt'), str) else None})
print(f'Published {len(people)} approved attendees; private data omitted.')
