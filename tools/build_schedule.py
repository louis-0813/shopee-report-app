#!/usr/bin/env python3
"""把一週班表寫進 App 用的 schedule.json 和行事曆訂閱用的 schedule.ics。

用法：python3 tools/build_schedule.py week.json

week.json 格式（只放本人的班，不放姓名）：
{
  "week_start": "2026-12-07",            # 週一
  "region": "鳳山",
  "redistribute": ["清湖", "文化"],       # 班表表頭「包裹重新分配門市」
  "no_ndd": ["八德", "文化"],             # 班表表頭「沒有隔日到貨門市」
  "shifts": [
    {"date": "2026-12-07", "off": true, "label": ""},
    {"date": "2026-12-08", "off": true, "label": "指休"},
    {"date": "2026-12-09", "start": "18:30", "end": "21:30", "branches": ["文福", "文化"]}
  ],
  "extra": [                              # 選填：這週以外臨時加的班
    {"date": "2026-12-06", "start": "18:30", "end": "21:30", "branches": ["文福", "文化"]}
  ]
}

所有時間都是台灣時間。行事曆保留最近 10 週的班，訂閱的 iPhone 會自動更新。
"""
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPE = timezone(timedelta(hours=8))
KEEP_DAYS = 70
WEEKDAY = '一二三四五六日'


def check_branches(b, where):
    """分店要是不含空白的簡稱清單，例如 ["文福", "文化"]，不能寫成 "文福/文化" 這種字串"""
    if not isinstance(b, list) or not b:
        fail(f'{where} 的 branches 要是分店簡稱的清單，例如 ["文福", "文化"]')
    for x in b:
        if not isinstance(x, str) or not x.strip() or re.search(r'[\s/、,]', x):
            fail(f'{where} 的分店「{x}」格式不對，要是不含空白和斜線的簡稱')


def fail(msg):
    sys.exit(f'錯誤：{msg}')


def check(week):
    try:
        start = date.fromisoformat(week['week_start'])
    except (KeyError, ValueError):
        fail('week_start 要是 YYYY-MM-DD')
    if start.weekday() != 0:
        fail('week_start 要是週一')
    shifts = week.get('shifts')
    if not isinstance(shifts, list) or len(shifts) != 7:
        fail('shifts 要剛好 7 天')
    for i, s in enumerate(shifts):
        want = (start + timedelta(days=i)).isoformat()
        if s.get('date') != want:
            fail(f'第 {i + 1} 天的 date 應該是 {want}')
        if s.get('off'):
            s.setdefault('label', '')
            continue
        for k in ('start', 'end'):
            if not re.fullmatch(r'\d{2}:\d{2}', s.get(k, '')):
                fail(f'{want} 的 {k} 要是 HH:MM')
        check_branches(s.get('branches'), want)
    extra = week.setdefault('extra', [])
    for s in extra:
        try:
            date.fromisoformat(s.get('date', ''))
        except ValueError:
            fail('extra 的 date 要是 YYYY-MM-DD')
        if any(x['date'] == s['date'] for x in shifts):
            fail(f'{s["date"]} 已在這週班表裡，不要放 extra')
        for k in ('start', 'end'):
            if not re.fullmatch(r'\d{2}:\d{2}', s.get(k, '')):
                fail(f'extra {s["date"]} 的 {k} 要是 HH:MM')
        check_branches(s.get('branches'), f'extra {s["date"]}')
        s['extra'] = True
    for k in ('redistribute', 'no_ndd'):
        v = week.setdefault(k, [])
        if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
            fail(f'{k} 要是分店簡稱的清單，例如 ["清湖", "文化"]')
        week[k] = [re.sub(r'\s', '', x) for x in v]
    if not week['redistribute']:
        # App 把空清單當作「沒讀到表頭」，不會自動跳過包裹重新分配
        print('注意：redistribute 是空的，App 不會自動跳過包裹重新分配；請確認班表表頭「包裹重新分配門市」', file=sys.stderr)
    week.setdefault('region', '')
    return week


def ics_escape(t):
    return t.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def build_ics(history, region, stamp):
    lines = [
        'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//shopee-report-app//schedule//ZH',
        'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:蝦皮班表', 'X-WR-TIMEZONE:Asia/Taipei',
        'REFRESH-INTERVAL;VALUE=DURATION:PT6H', 'X-PUBLISHED-TTL:PT6H',
        'BEGIN:VTIMEZONE', 'TZID:Asia/Taipei', 'BEGIN:STANDARD', 'DTSTART:19700101T000000',
        'TZOFFSETFROM:+0800', 'TZOFFSETTO:+0800', 'TZNAME:CST', 'END:STANDARD', 'END:VTIMEZONE',
    ]
    for s in sorted(history, key=lambda x: x['date']):
        if s.get('off'):
            continue
        d = s['date'].replace('-', '')
        names = '、'.join(s['branches'])
        lines += [
            'BEGIN:VEVENT',
            f'UID:shift-{d}@shopee-report-app',
            f'DTSTAMP:{stamp}',
            f'DTSTART;TZID=Asia/Taipei:{d}T{s["start"].replace(":", "")}00',
            f'DTEND;TZID=Asia/Taipei:{d}T{s["end"].replace(":", "")}00',
            f'SUMMARY:{ics_escape("晚班 " + " → ".join(s["branches"]))}',
            f'LOCATION:{ics_escape((region + " " if region else "") + names)}',
            'BEGIN:VALARM', 'ACTION:DISPLAY', f'DESCRIPTION:{ics_escape("晚班 " + names)}',
            'TRIGGER:-PT1H', 'END:VALARM',
            'END:VEVENT',
        ]
    lines.append('END:VCALENDAR')
    # 行事曆規格要求每行不超過 75 位元組，用 CRLF 換行
    out = []
    for line in lines:
        raw = line.encode()
        while len(raw) > 75:
            cut = 75
            while (raw[cut] & 0xC0) == 0x80:
                cut -= 1
            out.append(raw[:cut].decode())
            raw = b' ' + raw[cut:]
        out.append(raw.decode())
    return '\r\n'.join(out) + '\r\n'


def main():
    if len(sys.argv) != 2:
        fail('用法：python3 tools/build_schedule.py week.json')
    week = check(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    now = datetime.now(TPE)

    hist_path = ROOT / 'schedule-history.json'
    history = json.loads(hist_path.read_text(encoding='utf-8')) if hist_path.exists() else []
    new = week['shifts'] + week['extra']
    dates = {s['date'] for s in new}
    cutoff = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    history = [s for s in history if s['date'] not in dates and s['date'] >= cutoff] + new
    history.sort(key=lambda s: s['date'])

    start = date.fromisoformat(week['week_start'])
    end = start + timedelta(days=6)
    week['label'] = f'{start.month}/{start.day}–{end.month}/{end.day}'
    week['updated'] = now.strftime('%Y-%m-%dT%H:%M:%S+08:00')

    (ROOT / 'schedule.json').write_text(json.dumps(week, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    hist_path.write_text(json.dumps(history, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    stamp = now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    (ROOT / 'schedule.ics').write_bytes(build_ics(history, week['region'], stamp).encode())

    print(f'班表 {week["label"]} 已更新')
    for s in sorted(new, key=lambda x: x['date']):
        d = date.fromisoformat(s['date'])
        body = (s.get('label') or '休') if s.get('off') else f'{s["start"]}–{s["end"]} {" → ".join(s["branches"])}'
        print(f'  {d.month}/{d.day}（{WEEKDAY[d.weekday()]}）{body}{"（臨時）" if s.get("extra") else ""}')


if __name__ == '__main__':
    main()
