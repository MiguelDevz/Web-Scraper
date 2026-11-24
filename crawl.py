from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict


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
