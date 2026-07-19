import logging
import sys
from typing import List, Optional

import colorama
from colorama import Fore, Style
from playwright.sync_api import sync_playwright, Page
from dataclasses import dataclass, asdict
import argparse
import platform
import time
import os
import json

@dataclass
class Place:
    name: str = ""
    address: str = ""
    website: str = ""
    phone_number: str = ""
    reviews_count: Optional[int] = None
    reviews_average: Optional[float] = None
    store_shopping: str = "No"
    in_store_pickup: str = "No"
    store_delivery: str = "No"
    place_type: str = ""
    opens_at: str = ""
    introduction: str = ""


LEVEL_COLORS = {
    logging.DEBUG: Fore.CYAN,
    logging.INFO: Fore.GREEN,
    logging.WARNING: Fore.YELLOW,
    logging.ERROR: Fore.RED,
    logging.CRITICAL: Fore.RED + Style.BRIGHT,
}


class ColoredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        color = LEVEL_COLORS.get(record.levelno, "")
        level = f"{color}[{record.levelname}]{Style.RESET_ALL}"
        ts = self.formatTime(record, self.datefmt)
        return f"{level} {ts} : {record.getMessage()}"


def setup_logging(level: int = logging.INFO):
    colorama.just_fix_windows_console()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        ColoredFormatter(
            "[%(asctime)s] %(levelname)s : %(message)s", datefmt="%H:%M:%S"
        )
    )
    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)


def extract_text(page: Page, xpath: str) -> str:
    try:
        if page.locator(xpath).count() > 0:
            text = page.locator(xpath).inner_text()
            logging.debug(f"Extracted: {text!r} for xpath {xpath}")
            return text
    except Exception as e:
        logging.warning(f"Failed to extract text for xpath {xpath}: {e}")
    return ""


def extract_place(page: Page) -> Place:
    logging.info("Extracting place details...")
    # XPaths
    name_xpath = '//div[@class="TIHn2 "]//h1[@class="DUwDvf lfPIob"]'
    address_xpath = (
        '//button[@data-item-id="address"]//div[contains(@class, "fontBodyMedium")]'
    )
    website_xpath = (
        '//a[@data-item-id="authority"]//div[contains(@class, "fontBodyMedium")]'
    )
    phone_number_xpath = '//button[contains(@data-item-id, "phone:tel:")]//div[contains(@class, "fontBodyMedium")]'
    reviews_count_xpath = '//div[@class="TIHn2 "]//div[@class="fontBodyMedium dmRWX"]//div//span//span//span[@aria-label]'
    reviews_average_xpath = '//div[@class="TIHn2 "]//div[@class="fontBodyMedium dmRWX"]//div//span[@aria-hidden]'
    info1 = '//div[@class="LTs0Rc"][1]'
    info2 = '//div[@class="LTs0Rc"][2]'
    info3 = '//div[@class="LTs0Rc"][3]'
    opens_at_xpath = '//button[contains(@data-item-id, "oh")]//div[contains(@class, "fontBodyMedium")]'
    opens_at_xpath2 = '//div[@class="MkV9"]//span[@class="ZDu9vd"]//span[2]'
    place_type_xpath = '//div[@class="LBgpqf"]//button[@class="DkEaL "]'
    intro_xpath = '//div[@class="WeS02d fontBodyMedium"]//div[@class="PYvSYb "]'

    place = Place()
    place.name = extract_text(page, name_xpath)
    place.address = extract_text(page, address_xpath)
    place.website = extract_text(page, website_xpath)
    place.phone_number = extract_text(page, phone_number_xpath)
    place.place_type = extract_text(page, place_type_xpath)
    place.introduction = extract_text(page, intro_xpath) or "None Found"

    logging.info(f"Place: {place.name} | Type: {place.place_type}")

    # Reviews Count
    reviews_count_raw = extract_text(page, reviews_count_xpath)
    if reviews_count_raw:
        try:
            temp = (
                reviews_count_raw.replace("\xa0", "")
                .replace("(", "")
                .replace(")", "")
                .replace(",", "")
            )
            place.reviews_count = int(temp)
        except Exception as e:
            logging.warning(f"Failed to parse reviews count: {e}")
    # Reviews Average
    reviews_avg_raw = extract_text(page, reviews_average_xpath)
    if reviews_avg_raw:
        try:
            temp = reviews_avg_raw.replace(" ", "").replace(",", ".")
            place.reviews_average = float(temp)
        except Exception as e:
            logging.warning(f"Failed to parse reviews average: {e}")

    logging.info(f"Reviews: {place.reviews_count} count, {place.reviews_average} avg")

    # Store Info
    for idx, info_xpath in enumerate([info1, info2, info3]):
        info_raw = extract_text(page, info_xpath)
        if info_raw:
            temp = info_raw.split("·")
            if len(temp) > 1:
                check = temp[1].replace("\n", "").lower()
                if "shop" in check:
                    place.store_shopping = "Yes"
                if "pickup" in check:
                    place.in_store_pickup = "Yes"
                if "delivery" in check:
                    place.store_delivery = "Yes"
    # Opens At
    opens_at_raw = extract_text(page, opens_at_xpath)
    if opens_at_raw:
        opens = opens_at_raw.split("⋅")
        if len(opens) > 1:
            place.opens_at = opens[1].replace("\u202f", "")
        else:
            place.opens_at = opens_at_raw.replace("\u202f", "")
    else:
        opens_at2_raw = extract_text(page, opens_at_xpath2)
        if opens_at2_raw:
            opens = opens_at2_raw.split("⋅")
            if len(opens) > 1:
                place.opens_at = opens[1].replace("\u202f", "")
            else:
                place.opens_at = opens_at2_raw.replace("\u202f", "")

    time.sleep(2.5)  # rate limit
    logging.info(
        f"Finished extracting: {place.name}"
    )
    return place


def scrape_places(search_for: str, total: int) -> List[Place]:
    setup_logging()
    logging.info(f"Starting scrape for '{search_for}' (max {total} results)")
    places: List[Place] = []
    with sync_playwright() as p:
        logging.info("Launching browser...")
        if platform.system() == "Windows":
            browser_path = r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
            browser = p.chromium.launch(executable_path=browser_path, headless=True)
        else:
            browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            logging.info("Navigating to Google Maps...")
            page.goto(
                "https://www.google.com/maps/@32.9817464,70.1930781,3.67z?",
                timeout=60000,
            )
            page.wait_for_timeout(1000)
            logging.info(f"Searching for: {search_for}")
            page.locator(
                "//form[contains(@jsaction,'searchboxFormSubmit')]//input[@name='q']"
            ).fill(search_for)
            page.keyboard.press("Enter")
            page.wait_for_selector(
                '//a[contains(@href, "https://www.google.com/maps/place")]'
            )
            page.hover('//a[contains(@href, "https://www.google.com/maps/place")]')
            logging.info("Scrolling to load results...")
            previously_counted = 0
            while True:
                page.mouse.wheel(0, 10000)
                page.wait_for_selector(
                    '//a[contains(@href, "https://www.google.com/maps/place")]'
                )
                found = page.locator(
                    '//a[contains(@href, "https://www.google.com/maps/place")]'
                ).count()
                logging.info(f"Currently Found: {found}")
                if found >= total:
                    break
                if found == previously_counted:
                    logging.info("Arrived at all available")
                    break
                previously_counted = found
            listings = page.locator(
                '//a[contains(@href, "https://www.google.com/maps/place")]'
            ).all()[:total]
            listings = [listing.locator("xpath=..") for listing in listings]
            logging.info(f"Total Found: {len(listings)}")
            for idx, listing in enumerate(listings):
                logging.info(f"Extracting listing {idx + 1}/{len(listings)}...")
                try:
                    listing.click()
                    page.wait_for_selector(
                        '//div[@class="TIHn2 "]//h1[@class="DUwDvf lfPIob"]',
                        timeout=10000,
                    )
                    time.sleep(1.5)  # Give time for details to load
                    place = extract_place(page)
                    if place.name:
                        places.append(place)
                        logging.info(f"Successfully extracted: {place.name}")
                    else:
                        logging.warning(
                            f"No name found for listing {idx + 1}, skipping."
                        )
                except Exception as e:
                    logging.warning(f"Failed to extract listing {idx + 1}: {e}")
        finally:
            browser.close()
            logging.info("Browser closed.")
    return places


def save_places_to_json(
    places: List[Place], output_path: str = "result.json", append: bool = False
):
    if len(places) > 0:
        existing: list = []
        if append and os.path.exists(output_path):
            with open(output_path, "r") as f:
                existing = json.load(f)
        with open(output_path, "w") as f:
            json.dump(
                existing + [asdict(p) for p in places], f, ensure_ascii=False, indent=2
            )
        logging.info(f"Saved {len(places)} places to {output_path} (append={append})")
    else:
        logging.warning("No data to save. DataFrame is empty.")


def places_from_tags(tags: List[str], total: int) -> List[Place]:
    logging.info(f"Processing {len(tags)} tags...")
    places = []
    for tag in tags:
        logging.info(f"Processing tag: '{tag}'")
        result = scrape_places(tag, total)
        for i in result:
            places.append(i)

    logging.info(f"Total places collected across all tags: {len(places)}")
    return places


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--search", type=str, help="Search query for Google Maps")
    parser.add_argument(
        "-t", "--total", type=int, help="Total number of results to scrape"
    )
    parser.add_argument(
        "-o", "--output", type=str, default="result.json", help="Output JSON file path"
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append results to the output file instead of overwriting",
    )
    args = parser.parse_args()
    search_for = args.search or "turkish stores in toronto Canada"
    total = args.total or 1
    output_path = args.output
    append = args.append
    logging.info(
        f"Config: search='{search_for}', total={total}, output='{output_path}', append={append}"
    )
    tags = ["dentist clinic london", "hair salon london", "clinic london"]
    places = places_from_tags(tags, 5)
    save_places_to_json(places, output_path, append=append)


if __name__ == "__main__":
    main()
