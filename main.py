import sys
from crawl import crawl_site_async
import asyncio

async def main():
    if len(sys.argv) < 4:
        print("missing 1 or more: Script, URL, Max Concurrency, Max Pages")
        sys.exit(1)
    if len(sys.argv) > 4:
            print("too many arguments provided")
            sys.exit(1)
    if len(sys.argv) == 4 :
        print(f"starting crawl of: {sys.argv[1]}")
        page_data = await crawl_site_async(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
        print(f"Found {len(page_data)} pages")
        for page in page_data.values():
            print(page)
         

if __name__ == "__main__":
    asyncio.run(main())
