from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict
import requests
import asyncio
import aiohttp


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

def normalize_url(url):
    link = urlsplit(url)
    clean_path = link.path.rstrip("/")
    link = link._replace(path=clean_path)
    return link.netloc + link.path

def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    h_tag = soup.find("h1") or soup.find("h2")
    return h_tag.get_text(strip=True) if isinstance(h_tag, Tag) else ""

def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    first_p = soup.find("main")
    p_tag = soup.find("p")
    if first_p and first_p.find("p"):
        p_in_main = first_p.find("p")
        return p_in_main.get_text(strip=True) if isinstance(p_in_main, Tag) else ""    
    return p_tag.get_text(strip=True) if isinstance(p_tag, Tag) else ""

def get_urls_from_html(html: str, base_url) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    a_tags = soup.find_all("a", href=True)
    attr = [tag.get("href") for tag in a_tags if tag.get("href")]
    return [urljoin(base_url, href) for href in attr]

def get_images_from_html(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    imgs = soup.find_all("img", src=True)
    attr = [tag.get("src") for tag in imgs if tag.get("src")]
    return [urljoin(base_url, img) for img in attr]

def extract_page_data(html: str, page_url: str) -> PageData:
    return {
        "url": page_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, page_url),
        "image_urls": get_images_from_html(html, page_url),
    }

def get_html(url: str) -> str:
    r = requests.get(url, headers={"User-Agent": "BootCrawler/1.0"})
    r.raise_for_status()
    content_type = r.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if content_type != "text/html":
        raise ValueError(f"Expected text/html, got {content_type or 'no Content-Type'}")
    return r.text


def old_crawl_page(base_url, current_url=None, page_data=None):
    if current_url is None:
        current_url = base_url
    if page_data is None:
        page_data = {}
    if urlsplit(base_url).netloc != urlsplit(current_url).netloc:
        return page_data
    current_normalized = normalize_url(current_url)
    if current_normalized in page_data:
        return page_data
    html = get_html(current_url)
    print(html)
    page = extract_page_data(html, current_url)
    page_data[current_normalized] = page
    for link in page["outgoing_links"]:
        crawl_page(base_url, link, page_data)
    return page_data


class AsyncCrawler:
    def __init__(self, base_url, max_concurrency, max_pages):
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).netloc
        self.page_data = {}
        self.visited = set()
        self.lock = asyncio.Lock()
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.session = None
        self.max_pages = int(max_pages)
        self.should_stop = False
        self.all_tasks = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self


    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if self.should_stop:
                return False
            if normalized_url in self.visited:
                return False
            if len(self.visited) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                return False
            self.visited.add(normalized_url)
            return True

    async def get_html(self, url):
        async with self.session.get(url, headers={"User-Agent": "BootCrawler/1.0"}) as response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
            if content_type != "text/html":
                raise ValueError(f"Expected text/html, got {content_type or 'no Content-Type'}")
            return await response.text()


    async def crawl_page(self, current_url):
        if self.should_stop:
            return
        if current_url == None:
            current_url = self.base_url
        if urlsplit(current_url).netloc != self.base_domain:
            return
        normalized = normalize_url(current_url)
        is_new = await self.add_page_visit(normalized)
        if not is_new:
            return
        print(f"Crawling: {current_url}")
        async with self.semaphore:
            try:
                html = await self.get_html(current_url)
            except Exception as e:
                print(e)
                return
        page = extract_page_data(html, current_url)
        async with self.lock:
            self.page_data[normalized] = page
        tasks = []
        for link in page["outgoing_links"]:
            task = asyncio.create_task(self.crawl_page(link))
            self.all_tasks.add(task)
            tasks.append(task)
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                self.all_tasks.discard(task)

        
    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data

async def crawl_site_async(base_url, max_concurrency=10, max_pages=10):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()