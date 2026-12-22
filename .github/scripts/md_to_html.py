"""Convert a markdown deal report to a styled HTML email body.
Usage: echo "$CONTENT" | python3 md_to_html.py REPORT_DATE WEEK_OF

All external URLs are stripped from the output so Microsoft Defender ATP
does not flag the email as malicious. Recipients view the full report on
the platform.

Styles are inline because email clients drop <style> blocks.
"""
import sys, re, html as html_mod

report_date = sys.argv[1]
week_of     = html_mod.escape(sys.argv[2])
content     = sys.stdin.read()

_BARE_URL = re.compile(r'https?://[^\s\)\]>,"\']+')
_PILL = ('display:inline-block;padding:1px 8px;border-radius:10px;font-size:11px;'
         'font-weight:600;white-space:nowrap;')
_PILL_COLORS = {
    'High':   'background:#dcfce7;color:#166534',
    'Medium': 'background:#fef3c7;color:#92400e',
    'Low':    'background:#f1f5f9;color:#475569',
}
_TREND = {'Up': ('&#9650;', '#166534'), 'Down': ('&#9660;', '#b91c1c'), 'Flat': ('&#9644;', '#64748b')}

def inline(s):
    # Links and URLs must go before escaping, while the markdown is still intact.
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = _BARE_URL.sub('', s)
    s = html_mod.escape(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)([^*]+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
    s = re.sub(r'\[MANDATE FIT: ([^\]]+)\]',
               rf'<span style="{_PILL}background:#eef2ff;color:#4338ca">Mandate fit: \1</span>', s)
    return s

def split_row(row):
    row = row.strip()
    if row.startswith('|'):
        row = row[1:]
    if row.endswith('|'):
        row = row[:-1]
    return [c.strip() for c in row.split('|')]

def cell(text):
    if text in _PILL_COLORS:
        return f'<span style="{_PILL}{_PILL_COLORS[text]}">{text}</span>'
    if text in _TREND:
        mark, color = _TREND[text]
        return f'<span style="color:{color};font-weight:600;white-space:nowrap">{mark} {text}</span>'
    return (inline(text).replace('Mandate fit: ', 'Fit: ')
            .replace(_PILL, _PILL.replace('white-space:nowrap;', '').replace('11px', '10px')))

def table(rows):
    data = [r for r in rows if not re.match(r'^\|[\s|:-]+\|?\s*$', r)]
    if not data:
        return ''
    heads = split_row(data[0])
    out = ('<div style="overflow-x:auto;margin:12px 0"><table style="border-collapse:collapse;'
           'width:100%;font-size:12px;line-height:1.45"><thead><tr>')
    out += ''.join('<th style="background:#4f46e5;color:#fff;padding:7px 7px;text-align:left;'
                   f'vertical-align:bottom">{inline(h)}</th>' for h in heads)
    out += '</tr></thead><tbody>'
    for ri, row in enumerate(data[1:]):
        cells = split_row(row)
        cells += [''] * (len(heads) - len(cells))
        bg = '#ffffff' if ri % 2 == 0 else '#f8fafc'
        out += f'<tr style="background:{bg}">' + ''.join(
            '<td style="padding:7px 7px;border-bottom:1px solid #e5e7eb;color:#374151;'
            f'vertical-align:top">{cell(c)}</td>' for c in cells) + '</tr>'
    return out + '</tbody></table></div>'

lines = content.split('\n')
body  = ''
i     = 0
seen_h1 = False

while i < len(lines):
    line = lines[i].rstrip()

    if line.startswith('|'):
        rows = []
        while i < len(lines) and lines[i].startswith('|'):
            rows.append(lines[i]); i += 1
        body += table(rows)
        continue

    heading = re.match(r'^(#{1,6}) +(.*)$', line)
    bullet  = re.match(r'^(\s*)[-*] +(.*)$', line)

    if re.match(r'^-{3,}$', line):
        body += '<hr style="border:none;border-top:1px solid #e5e7eb;margin:18px 0"/>'
    elif heading:
        level, text = len(heading.group(1)), inline(heading.group(2))
        if level == 1 and not seen_h1:
            seen_h1 = True  # the email banner already shows the report title
        elif level == 1:
            body += f'<h1 style="font-size:20px;font-weight:700;color:#111827;margin:16px 0 4px">{text}</h1>'
        elif level == 2:
            body += ('<h2 style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;'
                     f'color:#4338ca;background:#eef2ff;padding:8px 12px;margin:28px 0 10px">{text}</h2>')
        else:
            body += f'<h3 style="font-size:14px;font-weight:700;color:#111827;margin:16px 0 4px">{text}</h3>'
    elif bullet:
        pad = 14 + 16 * (len(bullet.group(1).expandtabs(4)) // 2)
        body += ('<p style="margin:5px 0;font-size:13px;line-height:1.55;color:#374151;'
                 f'padding-left:{pad}px;text-indent:-10px">&bull; {inline(bullet.group(2))}</p>')
    elif re.match(r'^\*\*[^*]+\*\* \| ', line):
        body += ('<p style="margin:18px 0 6px;padding:8px 12px;font-size:14px;color:#111827;'
                 f'background:#f8fafc;border-left:3px solid #4f46e5">{inline(line)}</p>')
    elif line.strip():
        body += f'<p style="margin:6px 0;font-size:13px;line-height:1.55;color:#374151">{inline(line)}</p>'
    else:
        body += '<div style="height:6px"></div>'
    i += 1

print(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<title>Menomadin Israeli Tech Deal Report &mdash; Week of {week_of}</title>
</head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin:0;padding:0;background:#f1f5f9">
<div style="max-width:860px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.08)">
  <div style="background:#4f46e5;padding:28px 32px">
    <p style="margin:0 0 2px;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.1em;color:#c7d2fe">Prepared for: Menomadin Investments</p>
    <h1 style="margin:4px 0;font-size:22px;font-weight:700;color:#fff">Israeli Tech Ecosystem &mdash; Deal Report</h1>
    <p style="margin:0;font-size:13px;color:#c7d2fe">Week of {week_of}</p>
  </div>
  <div style="padding:24px 32px">{body}</div>
  <div style="padding:16px 32px;background:#f8fafc;border-top:1px solid #e5e7eb;font-size:11px;color:#6b7280">
    Menomadin Investments &middot; This report is prepared and distributed exclusively for internal use.
    Full reports and historical data are available on the Menomadin Portfolio Platform.
  </div>
</div>
</body>
</html>""")
