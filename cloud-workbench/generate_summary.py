#!/usr/bin/env python3
"""
Generate daily AI news Markdown summary in Chinese.
"""

import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

import requests

DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', '').strip()
DEEPSEEK_API_URL = 'https://api.deepseek.com/chat/completions'


def has_chinese(text):
    return bool(re.search(r'[\u4e00-\u9fff]', text or ''))


def translate_to_chinese(text):
    if not text or has_chinese(text) or not DEEPSEEK_API_KEY:
        return text
    try:
        headers = {
            'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
            'Content-Type': 'application/json',
        }
        data = {
            'model': 'deepseek-chat',
            'messages': [
                {'role': 'user', 'content': f'请将下面这段 AI 资讯标题翻译成自然简洁的中文，只返回译文：\n\n{text}'}
            ],
            'max_tokens': 300,
        }
        resp = requests.post(DEEPSEEK_API_URL, headers=headers, json=data, timeout=20)
        if resp.status_code == 200:
            return resp.json()['choices'][0]['message']['content'].strip()
    except Exception as e:
        print(f'[WARN] Translation error: {e}')
    return text


def generate_summary(items, date_str):
    beijing_tz = timezone(timedelta(hours=8))
    now_str = datetime.now(beijing_tz).strftime('%Y-%m-%d %H:%M')

    lines = [
        f'# AI 最新资讯日报 - {date_str}',
        '',
        f'> 自动生成于 {now_str} (UTC+8)',
        '',
        f'## 今日热点（共 {len(items)} 条）',
        '',
    ]

    for i, item in enumerate(items, 1):
        title_orig = item.get('title', '').strip()
        title_zh = (item.get('title_zh') or '').strip()
        if not title_zh:
            title_zh = translate_to_chinese(title_orig)
        summary_zh = (item.get('summary_zh') or item.get('text') or '').strip()
        score = float(item.get('ai_score', 0) or 0)
        source = item.get('source', 'Unknown')
        url = item.get('url', '#')

        lines.append(f'### {i}. {title_zh} ({score:.1f}/10)')
        lines.append('')
        if summary_zh and summary_zh != title_zh:
            lines.append(summary_zh)
            lines.append('')
        lines.append(f'**原文**: [{title_orig}]({url})')
        lines.append(f'**来源**: {source}')
        lines.append('')

    lines.extend([
        '---',
        '',
        '*由 GitHub Actions 自动抓取生成 | 数据来源：Hacker News、OpenAI、Hugging Face、TechCrunch、The Verge、量子位等*',
    ])
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--topic', default='ai', choices=['ai'])
    args = parser.parse_args()

    beijing_tz = timezone(timedelta(hours=8))
    today = datetime.now(beijing_tz).strftime('%Y-%m-%d')

    raw_file = f'data/{args.topic}/raw_{today}.json'
    if not os.path.exists(raw_file):
        # Fall back to latest raw file if date rolled over
        raw_files = sorted(glob.glob(f'data/{args.topic}/raw_*.json'))
        if not raw_files:
            print(f'Error: no raw_*.json found in data/{args.topic}')
            sys.exit(1)
        raw_file = raw_files[-1]
        today = os.path.basename(raw_file).replace('raw_', '').replace('.json', '')

    with open(raw_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    items = data.get('items', [])
    print(f'Loaded {len(items)} items from {raw_file}')

    summary = generate_summary(items, today)

    os.makedirs(f'data/{args.topic}', exist_ok=True)
    latest_file = f'data/{args.topic}/latest.md'
    dated_file = f'data/{args.topic}/{today}.md'

    with open(latest_file, 'w', encoding='utf-8') as f:
        f.write(summary)
    with open(dated_file, 'w', encoding='utf-8') as f:
        f.write(summary)

    print(f'Summary saved to {latest_file} and {dated_file}')


if __name__ == '__main__':
    main()
