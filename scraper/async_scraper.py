import asyncio
import aiohttp
from urllib.parse import urljoin
import grpc.aio
import os
import parser_pb2_grpc, parser_pb2
from bs4 import BeautifulSoup
from typing import List

BASE_URL = "http://books.toscrape.com/"

parser_host = os.getenv("PARSER_HOST", "localhost")
parser_port = 50051



# ------------------------
# Get all product links
# ------------------------
async def link_getter(session: aiohttp.ClientSession) -> List[str]:
    links = []
    url = BASE_URL

    while True:
        async with session.get(url) as resp:
            html = await resp.text()

        soup = BeautifulSoup(html, "html.parser")

        products = soup.select("article.product_pod h3 a")
        for p in products:
            relative_link = p["href"]
            full_link = urljoin(url, relative_link)
            links.append(full_link)

        next_btn = soup.select_one("li.next a")
        if next_btn:
            url = urljoin(url, next_btn["href"])
        else:
            break

    return links

# ------------------------
# Send HTML to parser microservice
# ------------------------
async def send_to_parser(
        stub: parser_pb2_grpc.ParserServiceStub,
        session: aiohttp.ClientSession,
        link: str,
        semaphore: asyncio.Semaphore
) -> parser_pb2.ParseResponse:
    async with semaphore:
        async with session.get(link) as resp:
            html = await resp.text()

        # Create gRPC request
        request = parser_pb2.ParseRequest(page_url=link, raw_html=html)

        # gRPC call (blocking by default)
        response = await stub.ParseProduct(request)

        status_name = parser_pb2.StatusCode.Name(response.status)
        print(f"[{link}] Status: {status_name} - {response.message}")
        return response

# ------------------------
# Main
# ------------------------
async def main():
    semaphore = asyncio.Semaphore(20)

    async with aiohttp.ClientSession() as session:
        print("Fetching product links...")
        links = await link_getter(session)
        print(f"Found {len(links)} product links")

        channel = grpc.aio.insecure_channel(f"{parser_host}:{parser_port}")
        stub = parser_pb2_grpc.ParserServiceStub(channel)

        tasks = [
            send_to_parser(stub, session, link, semaphore)
            for link in links
        ]

        await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(main())
