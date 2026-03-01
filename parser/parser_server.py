from concurrent import futures
import grpc
import parser_pb2
import parser_pb2_grpc
from bs4 import BeautifulSoup
from typing import Dict
import json
import threading

stored_upcs = set()
all_products = []

def validate_product(item: Dict[str, str]) -> bool:
    required_fields = ["name", "availability", "upc", "price_excl_tax", "tax"]
    for field in required_fields:
        if not item.get(field):
            return False
    if not item["price_excl_tax"].startswith("£"):
        return False
    return True

class ParserServicer(parser_pb2_grpc.ParserServiceServicer):
    def ParseProduct(
            self,
            request: parser_pb2.ParseRequest,
            context: grpc.ServicerContext
    ) -> parser_pb2.ParseResponse:
        html = request.raw_html
        soup = BeautifulSoup(html, "html.parser")

        name = soup.select_one("div.product_main h1").text.strip()
        price = soup.select_one(".price_color").text.strip()
        availability = soup.select_one(".instock").text.strip()

        info = {}
        for row in soup.select("table.table-striped tr"):
            key = row.th.text.strip()
            value = row.td.text.strip()
            info[key] = value

        item = {
            "name": name,
            "availability": availability,
            "upc": info.get("UPC"),
            "price_excl_tax": price,
            "tax": info.get("Tax"),
        }

        if not validate_product(item):
            return parser_pb2.ParseResponse(
                status=parser_pb2.INVALID,
                message="Invalid product",
                upc=item.get("upc", "")
            )

        if item["upc"] in stored_upcs:
            return parser_pb2.ParseResponse(
                status=parser_pb2.DUPLICATE,
                message="Duplicate product",
                upc=item["upc"]
            )

        stored_upcs.add(item["upc"])
        all_products.append(item)
        with open("../books.json", "w", encoding="utf-8") as f:
            json.dump(all_products, f, ensure_ascii=False, indent=2)

        return parser_pb2.ParseResponse(
            status=parser_pb2.SUCCESS,
            message="Product stored",
            upc=item["upc"]
        )

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    parser_pb2_grpc.add_ParserServiceServicer_to_server(ParserServicer(), server)
    server.add_insecure_port('[::]:50051')
    server.start()
    print("Parser gRPC server running on port 50051")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
