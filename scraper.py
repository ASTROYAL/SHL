import httpx
from bs4 import BeautifulSoup
import json
import time
import re
import sys
import os

BASE_URL = "https://www.shl.com"
CATALOG_URL = f"{BASE_URL}/products/product-catalog/"

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def clean_text(s):
    if not s:
        return ""
    return re.sub(r'\s+', ' ', s).strip()

def get_section(text, header_patterns, stop_patterns):
    regex = r'(?:' + '|'.join(header_patterns) + r')(.*?(?=' + '|'.join(stop_patterns) + r'|$))'
    match = re.search(regex, text, re.IGNORECASE | re.DOTALL)
    if match:
        return clean_text(match.group(1))
    return ""

def parse_list(s):
    if not s:
        return []
    items = [x.strip() for x in s.split(',')]
    return [x for x in items if x]

def scrape_catalog():
    assessments = []
    start = 0
    type_id = 2 # Individual Test Solutions

    print("Starting scraping...")

    while True:
        url = f"{CATALOG_URL}?start={start}&type={type_id}"
        print(f"Fetching list page: {url}")
        resp = httpx.get(url, headers=headers, follow_redirects=True)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        table = None
        for th in soup.find_all("th"):
            if th.text and "Individual Test Solutions" in th.text:
                table = th.find_parent("table")
                break

        if not table:
            print("No individual test solutions table found. Exiting list loop.")
            break

        rows = table.find_all("tr")[1:] # Skip header
        if not rows:
            print("No rows found. Exiting list loop.")
            break

        for row in rows:
            cols = row.find_all("td")
            if not cols: continue

            link_tag = cols[0].find("a")
            if not link_tag: continue

            name = link_tag.text.strip()
            detail_path = link_tag.get("href", "")
            detail_url = BASE_URL + detail_path if detail_path.startswith("/") else detail_path

            # Fetch detail page
            print(f"  Fetching details for: {name}")
            try:
                time.sleep(1) # Delay to avoid rate limiting
                d_resp = httpx.get(detail_url, headers=headers, follow_redirects=True)
                d_resp.raise_for_status()
                d_soup = BeautifulSoup(d_resp.text, "html.parser")
                main_node = d_soup.find("main") or d_soup
                d_text = main_node.get_text(separator=' \n ')

                stops = [
                    'Job levels', 'Languages', 'Duration', 'Assessment length', 'Test Type',
                    'Downloads', 'Remote Testing', 'Accelerate Your Talent Strategy',
                    'Contact Us'
                ]

                desc = get_section(d_text, ['Description'], stops)
                levels_str = get_section(d_text, ['Job levels'], stops)
                langs_str = get_section(d_text, ['Languages'], stops)
                dur_str = get_section(d_text, ['Duration', 'Assessment length'], stops)
                test_type_str = get_section(d_text, ['Test Type:'], stops)

                # If test_type is empty, fallback to the list page column
                if not test_type_str:
                    test_type_td = cols[-1]
                    test_type_str = clean_text(test_type_td.text)

                # We need single character code for test type. Let's just grab the first letter if it's there
                # Or extract any of A,P,B,C,K,S that might be the actual match.
                # Actually, in SHL, types are usually single letters like A E B C D P K S.
                # The rules specify: A=Ability, P=Personality, B=Biodata, C=Competency, K=Knowledge/Skills, S=Simulation
                test_type_match = re.search(r'\b([APBCKS])\b', test_type_str.upper())
                test_type = test_type_match.group(1) if test_type_match else test_type_str[:1].upper()
                if test_type not in ["A", "P", "B", "C", "K", "S"]:
                    test_type = "A" # Default fallback

                assessments.append({
                    "name": name,
                    "url": detail_url,
                    "description": desc,
                    "test_type": test_type,
                    "job_levels": parse_list(levels_str),
                    "languages": parse_list(langs_str),
                    "duration": dur_str if dur_str else None
                })

            except Exception as e:
                print(f"  Error fetching details for {name}: {e}")

        # Check if there is a next page
        next_btn = soup.find("li", class_="pagination__item -arrow -next")
        if next_btn and "disabled" not in next_btn.get("class", []):
            start += 12
        else:
            print("No next page button found or disabled. End of pagination.")
            break

    print(f"Scraping complete. Extracted {len(assessments)} assessments.")

    os.makedirs("data", exist_ok=True)
    with open("data/catalog.json", "w") as f:
        json.dump(assessments, f, indent=2)
    print("Saved to data/catalog.json")

if __name__ == "__main__":
    scrape_catalog()
