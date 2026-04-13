import requests
from bs4 import BeautifulSoup
import hashlib
from datetime import datetime
from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()

def get_supabase() -> Client:
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY", "")
    if not url or not key:
        raise ValueError("Supabase credentials not found")
    return create_client(url, key)

def fetch_rss(url):
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.content, 'xml')
        items = soup.find_all('item')
        articles = []
        for item in items[:3]: # Giảm xuống top 3 để tốc độ cào deep-link nhanh hơn
            title = item.title.text if item.title else ''
            link = item.link.text if item.link else ''
            desc = item.description.text if item.description else ''
            
            full_content = desc
            if link:
                try:
                    # Visit the article page to scrape full text
                    page_req = requests.get(link, timeout=5)
                    page_soup = BeautifulSoup(page_req.content, 'html.parser')
                    paragraphs = page_soup.find_all('p')
                    # Extract robust text, filtering short UI paragraphs
                    full_text = '\n'.join([p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 40])
                    if len(full_text) > 300: # Only use if it actually looks like an article
                        full_content = full_text
                except Exception as sub_e:
                    print(f"    -> Warning fetching full text for {link}: {sub_e}")
                    
            articles.append({'title': title, 'link': link, 'content': full_content})
        return articles
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return []

from modules.agents.curation_agent import run_curation_agent

def assign_category(title: str, content: str) -> str:
    result = run_curation_agent(title, content)
    if result.get("decision") == "ACCEPT":
        return result.get("category", "NEWS")
    return 'IGNORE'

def run_scraper():
    sources = {
        'VNExpress_TheGioi': 'https://vnexpress.net/rss/the-gioi.rss',
        'TuoiTre_TheGioi': 'https://tuoitre.vn/rss/the-gioi.rss',
        'ThanhNien_TheGioi': 'https://thanhnien.vn/rss/the-gioi.rss'
    }
    
    all_articles = []
    for source, url in sources.items():
        print(f"  -> Scraping {source}...")
        all_articles.extend(fetch_rss(url))
        
    if not all_articles:
        return
        
    try:
        supabase = get_supabase()
    except Exception as e:
        print("  -> " + str(e) + " - Skipping DB insert.")
        return

    # Basic Aggregation/Clustering Logic
    # In a real scenario, use NLP embeddings. Here we cluster by simple time/category.
    # Group into UNREAD records for Brain to process
    for article in all_articles:
        url_hash = hashlib.md5(article['link'].encode()).hexdigest()
        cat = assign_category(article['title'], article['content'])
        
        if cat == 'IGNORE':
            continue
        
        # Check if exists
        res = supabase.table('video_pipeline').select('id').eq('url_hash', url_hash).execute()
        if not res.data:
            supabase.table('video_pipeline').insert({
                'url_hash': url_hash,
                'title': article['title'],
                'content': article['content'],
                'category': 'NEWS', # Bắt buộc phải đẩy là 'NEWS' vì constraint của Database Enum
                'status': 'UNREAD'
            }).execute()
            print(f"  -> Inserted: {article['title'][:30]}...")
