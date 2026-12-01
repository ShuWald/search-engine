import hashlib
import json
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse
from bs4 import BeautifulSoup, SoupStrainer


HASH_SEED = b"RockCrawler"
STRAINER = SoupStrainer(["a"])

def get_ID(url: str):
    defrag_url = urldefrag(url.strip())[0]
    parsed = urlparse(defrag_url)

    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/")

    final_url = urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))

    digest = hashlib.blake2b(final_url.encode("utf-8"), digest_size=8, key=HASH_SEED).digest()
    return int.from_bytes(digest, byteorder='big')

def blake2b(url : str):
    '''given url/string hash it via the blake2b algorithm'''

def create_graph(dir : Path):
    '''given a directory of files and their content, parse it all, and then create the graph between them
       expect whole graph creation to halt when encountering bad file/error'''
    valid_url_IDS = set() # first pass contains IDS of all valid URLS in corpus
    count = 0
    skipped_source_similarity_count = 0
    Path("graph.txt").write_text("") # make file or wipe it if it has data

    # first pass
    for file in dir.rglob("*.json"):
        with file.open("r", encoding="utf-8") as file:
            data = json.load(file)
        valid_url_IDS.add(get_ID(data["url"]))

    # second pass build line per file
    seen_sources = set()
    with open("graph.txt", "w", encoding="utf-8") as graph:
        for file in dir.rglob("*.json"):
            with file.open("r", encoding="utf-8") as file:
                data = json.load(file)

            source_id = get_ID(data["url"])
            if source_id in seen_sources: # skip seen source
                skipped_source_similarity_count += 1
                continue
            seen_sources.add(source_id)
            line = str(source_id)

            soup = BeautifulSoup(data["content"], "lxml", parse_only=STRAINER)
            urls = [url['href'] for url in soup.find_all('a', href=True)]

            links = set()
            links.add(source_id) # avoid self links and future duplicate links
            for url in urls:
                try:
                    url_id = get_ID(urljoin(data["url"], url))
                except ValueError:
                    continue
                if url_id in valid_url_IDS and url_id not in links:
                    line += f" {url_id}"
                    links.add(url_id)

            # page link extraction complete, add to document
            line += "\n"

            # add line to page
            graph.write(line)
            count+=1

    print("Processed: ", count, " files")
    print("Skipped: ", skipped_source_similarity_count, " due to similarity with source (fragments)")

def get_graph():
    '''returns a dict of the graph for usage in pagerank'''
    graph = {}
    with open("graph.txt", "r", encoding="utf-8") as file:
        for line in file:
            split_line = [int(x) for x in line.split()]
            if not split_line:
                continue

            graph[int(split_line[0])] = split_line[1:]
        
    return graph

if __name__ == '__main__':
    create_graph(Path("developer"))