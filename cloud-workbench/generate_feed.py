#!/usr/bin/env python3
"""
Generate unified AI news feed files from cloud-workbench/data/ai/raw_*.json:
- cloud-workbench/data/ai-news.json
- ../data/ai-news.json (root data folder used by ai-news/index.html)
- ../data/ai-news.js   (script fallback so local file:// preview works without CORS)
"""

import glob
import json
import os
import re
from datetime import datetime, timezone, timedelta


def main():
    beijing_tz = timezone(timedelta(hours=8))
    today = datetime.now(beijing_tz).strftime('%Y-%m-%d')

    all_items = []
    seen = set()

    pattern = 'data/ai/raw_*.json'
    for fpath in sorted(glob.glob(pattern), reverse=True):
        m = re.search(r'raw_(\d{4}-\d{2}-\d{2})\.json$', os.path.basename(fpath))
        if not m:
            continue
        date_str = m.group(1)
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            for item in data.get('items', []):
                title = (item.get('title') or '').strip()
                url = (item.get('url') or '').strip()
                if not title:
                    continue
                dedup_key = (date_str, url or title.lower())
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)

                clean_item = dict(item)
                clean_item['date'] = date_str
                clean_item['topic'] = 'ai'
                all_items.append(clean_item)
        except Exception as e:
            print(f'[WARN] Failed reading {fpath}: {e}')

    all_items.sort(key=lambda x: (x.get('date', ''), float(x.get('ai_score', 0) or 0)), reverse=True)

    latest_date = all_items[0]['date'] if all_items else today

    feed = {
        'updated': latest_date,
        'generated_at': datetime.now(beijing_tz).strftime('%Y-%m-%d %H:%M'),
        'count': len(all_items),
        'items': all_items,
    }

    # 1. Save inside cloud-workbench/data/ai-news.json
    os.makedirs('data', exist_ok=True)
    with open('data/ai-news.json', 'w', encoding='utf-8') as f:
        json.dump(feed, f, ensure_ascii=False, indent=2)

    # 2. Save to repo root data/ai-news.json and data/ai-news.js
    root_data_dir = os.path.normpath(os.path.join('..', 'data'))
    os.makedirs(root_data_dir, exist_ok=True)

    root_json = os.path.join(root_data_dir, 'ai-news.json')
    with open(root_json, 'w', encoding='utf-8') as f:
        json.dump(feed, f, ensure_ascii=False, indent=2)

    # Keep JS fallback lightweight (latest 150 items) so local file:// loads fast
    js_feed = {
        'updated': feed['updated'],
        'generated_at': feed['generated_at'],
        'count': feed['count'],
        'items': all_items[:150],
    }
    root_js = os.path.join(root_data_dir, 'ai-news.js')
    with open(root_js, 'w', encoding='utf-8') as f:
        f.write('window.__AI_NEWS_FEED__ = ')
        json.dump(js_feed, f, ensure_ascii=False)
        f.write(';\n')

    print(f'Feed generated: {len(all_items)} items (latest {latest_date}) -> data/ai-news.json & ../data/ai-news.json')


if __name__ == '__main__':
    main()
