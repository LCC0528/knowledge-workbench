#!/usr/bin/env python3
"""
Fetch latest AI news from multiple reliable sources (Hacker News + AI RSS feeds),
then score, translate, and summarize into Chinese with DeepSeek (with smart fallback).
"""

import argparse
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone, timedelta

import feedparser
import requests
from bs4 import BeautifulSoup

DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', '').strip()
DEEPSEEK_MODEL = os.environ.get('DEEPSEEK_MODEL', 'deepseek-chat').strip() or 'deepseek-chat'
DEEPSEEK_API_URL = 'https://api.deepseek.com/chat/completions'

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
)

AI_KEYWORD_PATTERNS = [
    r'\bai\b',
    r'\bllm\b',
    r'\bllms\b',
    r'\bgpt(?:-\d[\w.-]*)?\b',
    r'\bclaude\b',
    r'\bgemini\b',
    r'\bdeepseek\b',
    r'\bopenai\b',
    r'\banthropic\b',
    r'\bqwen\b',
    r'\bllama\b',
    r'\bmistral\b',
    r'\bagi\b',
    r'\bmcp\b',
    r'\brag\b',
    r'artificial intelligence',
    r'machine learning',
    r'deep learning',
    r'language model',
    r'neural network',
    r'hugging\s*face',
    r'diffusion',
    r'transformer',
    r'agentic',
    r'\bai agent',
    r'coding agent',
    r'vibe coding',
    r'robotics',
    r'world model',
]
AI_REGEX = re.compile('|'.join(AI_KEYWORD_PATTERNS), re.IGNORECASE)

RSS_FEEDS = [
    ('OpenAI News', 'https://openai.com/news/rss.xml', 7.8, ['OpenAI', 'AI']),
    ('Hugging Face', 'https://huggingface.co/blog/feed.xml', 7.4, ['开源模型', 'AI']),
    ('TechCrunch AI', 'https://techcrunch.com/category/artificial-intelligence/feed/', 7.2, ['AI资讯', '行业动态']),
    ('The Verge AI', 'https://www.theverge.com/rss/ai-artificial-intelligence/index.xml', 7.1, ['AI资讯', '科技']),
    ('MarkTechPost', 'https://www.marktechpost.com/feed/', 6.8, ['AI研究', '技术']),
    ('AI News', 'https://www.artificialintelligence-news.com/feed/', 6.8, ['AI资讯']),
    ('量子位', 'https://www.qbitai.com/feed', 7.5, ['中文资讯', 'AI']),
]


def clean_html(raw_text, max_len=280):
    if not raw_text:
        return ''
    text = BeautifulSoup(raw_text, 'html.parser').get_text(' ', strip=True)
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) > max_len:
        text = text[:max_len].rstrip() + '...'
    return text


def has_chinese(text):
    return bool(re.search(r'[\u4e00-\u9fff]', text or ''))


def fetch_hackernews():
    """Fetch AI-related stories from Hacker News top stories."""
    items = []
    try:
        url = 'https://hacker-news.firebaseio.com/v0/topstories.json'
        resp = requests.get(url, timeout=12)
        resp.raise_for_status()
        story_ids = resp.json()[:60]

        for sid in story_ids:
            try:
                story_url = f'https://hacker-news.firebaseio.com/v0/item/{sid}.json'
                story_resp = requests.get(story_url, timeout=6)
                if story_resp.status_code != 200:
                    continue
                story = story_resp.json() or {}
                title = (story.get('title') or '').strip()
                if not title:
                    continue
                if AI_REGEX.search(title):
                    items.append({
                        'title': title,
                        'url': story.get('url') or f'https://news.ycombinator.com/item?id={sid}',
                        'source': 'Hacker News',
                        'score': int(story.get('score') or 0),
                        'text': clean_html(story.get('text', '')),
                        'tags': ['Hacker News', 'AI'],
                        'base_score': None,
                    })
            except Exception:
                continue
            time.sleep(0.05)
    except Exception as e:
        print(f'[WARN] Error fetching Hacker News: {e}')

    items.sort(key=lambda x: x.get('score', 0), reverse=True)
    print(f'  Hacker News: {len(items)} AI items')
    return items[:12]


def fetch_rss_feeds():
    """Fetch recent AI articles from curated RSS feeds."""
    items = []
    headers = {'User-Agent': USER_AGENT, 'Accept': 'application/rss+xml, application/xml, text/xml, */*'}

    for source_name, feed_url, base_score, default_tags in RSS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=headers, timeout=12)
            if resp.status_code != 200:
                print(f'  [WARN] RSS {source_name} HTTP {resp.status_code}')
                continue
            feed = feedparser.parse(resp.content)
            count = 0
            for entry in feed.entries[:6]:
                title = clean_html(entry.get('title', ''), max_len=200)
                link = (entry.get('link') or '').strip()
                if not title or not link:
                    continue
                summary = clean_html(entry.get('summary') or entry.get('description') or '', max_len=280)
                items.append({
                    'title': title,
                    'url': link,
                    'source': source_name,
                    'score': 0,
                    'text': summary,
                    'tags': list(default_tags),
                    'base_score': base_score,
                })
                count += 1
            print(f'  RSS {source_name}: {count} items')
        except Exception as e:
            print(f'  [WARN] Error fetching RSS {source_name}: {e}')

    return items


def dedup_items(items):
    seen_urls = set()
    seen_titles = set()
    unique = []
    for item in items:
        url_key = (item.get('url') or '').strip().rstrip('/').lower()
        title_key = hashlib.md5(re.sub(r'\W+', '', (item.get('title') or '').lower()).encode('utf-8')).hexdigest()[:10]
        if (url_key and url_key in seen_urls) or title_key in seen_titles:
            continue
        if url_key:
            seen_urls.add(url_key)
        seen_titles.add(title_key)
        unique.append(item)
    return unique


def fallback_score(item):
    if item.get('base_score') is not None:
        return float(item['base_score'])
    hn_score = int(item.get('score') or 0)
    if hn_score >= 600:
        return 8.8
    if hn_score >= 300:
        return 8.0
    if hn_score >= 150:
        return 7.4
    if hn_score >= 60:
        return 6.8
    return 6.2


def enrich_with_deepseek(candidates, max_select=10):
    """Use a single DeepSeek JSON call to rank, translate to Chinese, and summarize."""
    if not DEEPSEEK_API_KEY:
        print('[INFO] DEEPSEEK_API_KEY not set, using heuristic ranking fallback.')
        return None

    compact = []
    for idx, item in enumerate(candidates):
        compact.append({
            'id': idx,
            'source': item['source'],
            'title': item['title'],
            'hn_score': item.get('score', 0),
            'snippet': (item.get('text') or '')[:180],
        })

    prompt = (
        f"你是一位资深 AI 科技编辑。下面有 {len(compact)} 条今日抓到的 AI 候选资讯，请从中挑选出最有价值的 {min(max_select, len(compact))} 条"
        "（优先重磅模型发布、重要开源项目、行业大事件、实用 AI 工程经验，注意来源多样性，避免重复话题）。\n"
        "请严格返回 JSON 对象，格式如下：\n"
        "{\n"
        '  "selected": [\n'
        "    {\n"
        '      "id": 0,\n'
        '      "ai_score": 8.8,\n'
        '      "title_zh": "自然流畅的中文标题（如果原题已是中文则润色或保留）",\n'
        '      "summary_zh": "1到2句简明中文摘要，说清事件本身与为什么值得关注",\n'
        '      "tags": ["标签1", "标签2"]\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "要求：ai_score 范围 6.0~9.8；tags 每条 2~3 个简短中文或常见英文缩写标签。\n\n"
        f"候选列表：\n{json.dumps(compact, ensure_ascii=False)}"
    )

    try:
        headers = {
            'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
            'Content-Type': 'application/json',
        }
        payload = {
            'model': DEEPSEEK_MODEL,
            'messages': [
                {'role': 'system', 'content': '你是专业的中文 AI 资讯编辑，只输出合法 JSON。'},
                {'role': 'user', 'content': prompt},
            ],
            'response_format': {'type': 'json_object'},
            'temperature': 0.3,
            'max_tokens': 2500,
        }
        resp = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=60)
        if resp.status_code != 200:
            print(f'[WARN] DeepSeek API returned HTTP {resp.status_code}: {resp.text[:300]}')
            return None

        content = resp.json()['choices'][0]['message']['content'].strip()
        content = re.sub(r'^```(?:json)?\s*|\s*```$', '', content, flags=re.MULTILINE)
        parsed = json.loads(content)
        selected = parsed.get('selected', [])
        if not isinstance(selected, list) or not selected:
            print('[WARN] DeepSeek returned empty selection list.')
            return None

        results = []
        used_ids = set()
        for entry in selected:
            idx = entry.get('id')
            if not isinstance(idx, int) or idx < 0 or idx >= len(candidates) or idx in used_ids:
                continue
            used_ids.add(idx)
            src = candidates[idx]
            try:
                score = round(min(10.0, max(1.0, float(entry.get('ai_score', 7.5)))), 1)
            except Exception:
                score = 7.5
            tags = entry.get('tags')
            if not isinstance(tags, list) or not tags:
                tags = src.get('tags', ['AI'])
            results.append({
                'title': src['title'],
                'title_zh': (entry.get('title_zh') or src['title']).strip(),
                'summary_zh': (entry.get('summary_zh') or src.get('text') or '').strip(),
                'url': src['url'],
                'source': src['source'],
                'score': src.get('score', 0),
                'text': src.get('text', ''),
                'ai_score': score,
                'tags': [str(t).strip() for t in tags[:4] if str(t).strip()],
            })

        results.sort(key=lambda x: x['ai_score'], reverse=True)
        print(f'[OK] DeepSeek curated & translated {len(results)} items.')
        return results[:max_select]
    except Exception as e:
        print(f'[WARN] DeepSeek enrichment failed: {e}')
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--topic', default='ai', choices=['ai'])
    args = parser.parse_args()

    # Use Beijing time (UTC+8) for daily report date
    beijing_tz = timezone(timedelta(hours=8))
    today = datetime.now(beijing_tz).strftime('%Y-%m-%d')
    print(f'Fetching AI news for {today}...')

    hn_items = fetch_hackernews()
    rss_items = fetch_rss_feeds()

    # Interleave sources so candidate pool stays diverse
    candidates = dedup_items(hn_items[:10] + rss_items)[:26]
    print(f'Total unique candidates: {len(candidates)}')

    top_items = enrich_with_deepseek(candidates, max_select=10)

    if not top_items:
        # Fallback ranking without DeepSeek
        scored = []
        for item in candidates:
            item_copy = {
                'title': item['title'],
                'title_zh': item['title'] if has_chinese(item['title']) else '',
                'summary_zh': item.get('text', '') if has_chinese(item.get('text', '')) else '',
                'url': item['url'],
                'source': item['source'],
                'score': item.get('score', 0),
                'text': item.get('text', ''),
                'ai_score': round(fallback_score(item), 1),
                'tags': item.get('tags', ['AI']),
            }
            scored.append(item_copy)
        scored.sort(key=lambda x: (x['ai_score'], x['score']), reverse=True)
        top_items = scored[:10]
        print(f'[OK] Fallback selected {len(top_items)} items.')

    os.makedirs('data/ai', exist_ok=True)
    out_path = f'data/ai/raw_{today}.json'
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(
            {
                'date': today,
                'topic': args.topic,
                'items': top_items,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f'Saved raw data to {out_path}')


if __name__ == '__main__':
    main()
