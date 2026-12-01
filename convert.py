import argparse
import csv
import gzip
import json
import os
import re
import tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from html.parser import HTMLParser

AVAILABILITY = {"in_stock", "out_of_stock", "pre_order", "backorder", "unknown"}
FIELDS = """item_id title description url brand image_url price availability seller_name seller_url
target_countries store_country is_eligible_search is_eligible_checkout is_ads_eligible sale_price
condition product_category additional_image_urls group_id listing_has_variations variant_dict""".split()


class DescriptionParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden = tag
        if tag in {"p", "div", "br", "li", "tr"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None
        if tag in {"p", "div", "li", "tr"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if self.hidden is None:
            self.parts.append(data)


def https(value, field):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or re.search(r"\s", value):
        raise ValueError(f"{field}: expected an HTTPS URL")
    return value


def price(value):
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?\s+USD", value, re.ASCII):
        raise ValueError("expected a USD price with up to two decimals")
    amount = Decimal(value.split()[0])
    if amount <= 0:
        raise ValueError("price must be positive")
    return amount


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def convert(item):
    source = defaultdict(list)
    for child in item:
        source[local_name(child.tag)].append(child)

    def get(name):
        return "".join(source[name][0].itertext()).strip() if source[name] else ""

    text = DescriptionParser()
    text.feed(get("description"))
    text.close()
    description = " ".join("".join(text.parts).split())
    availability = re.sub(r"[\s-]+", "_", get("availability").lower())
    if availability == "preorder":
        availability = "pre_order"
    if availability not in AVAILABILITY:
        raise ValueError("unrecognized availability")

    regular = price(get("price"))
    row = {
        "item_id": get("id"),
        "title": get("title")[:150].strip(),
        "description": description[:5000].strip(),
        "url": https(get("link"), "link"),
        "brand": get("brand"),
        "image_url": https(get("image_link"), "image_link"),
        "price": f"{regular:.2f} USD",
        "availability": availability,
        "seller_name": "Inflatable-Zone",
        "seller_url": "https://www.inflatable-zone.com/",
        "target_countries": "US",
        "store_country": "US",
        "is_eligible_search": "false",
        "is_eligible_checkout": "false",
        "is_ads_eligible": "true",
        "condition": get("condition") or "new",
        "product_category": get("product_type") or get("google_product_category"),
    }
    for field in ("item_id", "title", "description", "brand"):
        if not row[field]:
            raise ValueError(f"{field} is missing")
    if row["condition"] not in {"new", "used", "refurbished"}:
        raise ValueError("unrecognized product condition")
    if get("sale_price"):
        sale = price(get("sale_price"))
        if sale < regular:
            row["sale_price"] = f"{sale:.2f} USD"

    row["additional_image_urls"] = ",".join(dict.fromkeys(
        https((image.text or "").strip(), "additional image").replace(",", "%2C")
        for image in source["additional_image_link"] if (image.text or "").strip()
    ))
    options = {key: get(key) for key in ("size", "color", "material", "pattern") if get(key)}
    for attr in source["additional_variant_attribute"]:
        label = ""
        for child in attr:
            name = local_name(child.tag)
            value = (child.text or "").strip()
            if name == "label":
                label = value.lower()
            elif name == "value" and label and value:
                options[label] = value
                label = ""
    return row, get("item_group_id"), options


def main():
    parser = argparse.ArgumentParser(description="Convert Awesome Feeds XML into OpenAI Ads CSV.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.source.open("rb") as stream:
        compressed = stream.read(2) == b"\x1f\x8b"
        stream.seek(0)
        root = ET.parse(gzip.GzipFile(fileobj=stream) if compressed else stream).getroot()
    rows, seen, groups, errors = [], set(), defaultdict(list), []
    for index, node in enumerate(root.findall("./channel/item"), 1):
        try:
            row, group, options = convert(node)
            if row["item_id"] in seen:
                raise ValueError("duplicate item ID")
            seen.add(row["item_id"])
            rows.append(row)
            if group:
                groups[group].append((row, options))
        except ValueError as err:
            errors.append(f"Row {index}: {err}")
    if errors:
        raise SystemExit("\n".join(errors[:20]) + f"\n{len(errors)} invalid rows. CSV was not replaced.")
    if not rows:
        raise SystemExit("No RSS items found. CSV was not replaced.")
    ungrouped = 0
    for group, variants in groups.items():
        if len(variants) == 1:
            continue
        keys = {tuple(sorted(options)) for _, options in variants}
        combinations = {tuple(sorted(options.items())) for _, options in variants}
        if not variants[0][1] or len(keys) != 1 or len(combinations) != len(variants) or group in seen:
            ungrouped += 1
            continue
        for row, options in variants:
            row.update(group_id=group, listing_has_variations="true",
                       variant_dict=json.dumps(options, ensure_ascii=False, sort_keys=True))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=args.output.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
            stream.close()
            os.replace(temp, args.output)
        finally:
            temp.unlink(missing_ok=True)
    print(f"Exported {len(rows)} products. Variant groups with incomplete or duplicate options: {ungrouped}.")


if __name__ == "__main__":
    main()
