#!/usr/bin/env python3
"""
Update cloud-workbench/index.html with the latest dated AI daily report.
(Fixes the bug where README.md sorted ahead of YYYY-MM-DD.md.)
"""

import html
import os
import re
from datetime import datetime, timezone, timedelta


def get_latest_ai_report():
    folder = 'data/ai'
    if not os.path.exists(folder):
        return None
    dated_files = [
        f for f in os.listdir(folder)
        if re.match(r'^\d{4}-\d{2}-\d{2}\.md$', f)
    ]
    if not dated_files:
        return None
    dated_files.sort(reverse=True)
    latest = dated_files[0]
    with open(os.path.join(folder, latest), 'r', encoding='utf-8') as f:
        content = f.read()
    return {
        'date': latest.replace('.md', ''),
        'content': content,
        'total_days': len(dated_files),
    }


def md_to_simple_html(md_text):
    out = []
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith('# '):
            continue
        if line.startswith('> '):
            out.append(f'<p class="quote">{html.escape(line[2:])}</p>')
        elif line.startswith('## '):
            out.append(f'<h3>{html.escape(line[3:])}</h3>')
        elif line.startswith('### '):
            out.append(f'<h4>{html.escape(line[4:])}</h4>')
        elif line.startswith('---'):
            out.append('<hr>')
        else:
            escaped = html.escape(line)
            # Bold **...**
            escaped = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', escaped)
            # Links [text](url)
            escaped = re.sub(
                r'\[([^\]]+)\]\((https?://[^)]+)\)',
                r'<a href="\2" target="_blank" rel="noopener">\1</a>',
                escaped,
            )
            out.append(f'<p>{escaped}</p>')
    return '\n'.join(out)


def generate_index_html(report):
    beijing_tz = timezone(timedelta(hours=8))
    now_str = datetime.now(beijing_tz).strftime('%Y-%m-%d %H:%M')

    if report:
        body_html = f'''
        <div class="card">
            <h2>🤖 AI 最新日报 · {html.escape(report['date'])}</h2>
            <div class="meta">累计已归档 {report['total_days']} 期日报</div>
            <div class="content">
                {md_to_simple_html(report['content'])}
            </div>
        </div>'''
    else:
        body_html = '''
        <div class="card empty">
            <h3>暂无日报</h3>
            <p>等待下次自动抓取...</p>
        </div>'''

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 日报归档</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
            background: #f4f6f9;
            min-height: 100vh;
            padding: 20px;
            color: #2c3e50;
        }}
        .container {{ max-width: 780px; margin: 0 auto; }}
        header {{
            text-align: center;
            padding: 28px 20px;
            background: #fff;
            border-radius: 18px;
            margin-bottom: 18px;
            box-shadow: 0 2px 18px rgba(59, 94, 138, 0.08);
        }}
        header h1 {{ color: #3b5e8a; font-size: 24px; }}
        header .sub {{ color: #7f8c8d; font-size: 13px; margin-top: 8px; }}
        .nav {{ margin-top: 14px; display: flex; justify-content: center; gap: 12px; flex-wrap: wrap; }}
        .nav a {{
            background: #e8eef6; color: #3b5e8a; text-decoration: none;
            padding: 6px 14px; border-radius: 10px; font-size: 13px;
        }}
        .card {{
            background: #fff;
            border-radius: 18px;
            padding: 24px;
            margin-bottom: 18px;
            box-shadow: 0 2px 18px rgba(59, 94, 138, 0.08);
        }}
        .card h2 {{ color: #3b5e8a; font-size: 20px; margin-bottom: 6px; }}
        .meta {{ color: #7f8c8d; font-size: 12px; margin-bottom: 16px; }}
        .content {{ line-height: 1.8; font-size: 14px; }}
        .content h3 {{ color: #2c3e50; margin: 16px 0 8px; font-size: 16px; }}
        .content h4 {{ color: #3b5e8a; margin: 18px 0 6px; font-size: 15px; }}
        .content p {{ margin: 6px 0; }}
        .content a {{ color: #3b5e8a; text-decoration: none; }}
        .content a:hover {{ text-decoration: underline; }}
        .content hr {{ border: none; border-top: 1px solid #eee; margin: 16px 0; }}
        .quote {{ color: #7f8c8d; font-size: 12px; }}
        .empty {{ text-align: center; padding: 50px 20px; color: #7f8c8d; }}
        footer {{ text-align: center; padding: 16px; color: #95a5a6; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📡 AI 日报归档</h1>
            <div class="sub">最后更新: {now_str} (UTC+8)</div>
            <div class="nav">
                <a href="../ai-news/index.html">📡 返回 AI 最新资讯</a>
                <a href="../web/index.html">🏠 返回工作台主页</a>
            </div>
        </header>
        {body_html}
        <footer>Powered by GitHub Actions · 每天北京时间 8:00 自动更新</footer>
    </div>
</body>
</html>
'''


def main():
    report = get_latest_ai_report()
    html_out = generate_index_html(report)
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html_out)
    print(f"Updated cloud-workbench/index.html (latest: {report['date'] if report else 'none'})")


if __name__ == '__main__':
    main()
