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
    return int.from_bytes(digest)

def blake2b(url : str):
    '''given url/string hash it via the blake2b algorithm'''

def create_graph(dir : Path):
    '''given a directory of files and their content, parse it all, and then create the graph between them
       expect whole graph creation to halt when encountering bad file/error'''
    valid_url_IDS = set() # first pass contains IDS of all valid URLS in corpus

    Path("graph.txt").write_text("") # make file or wipe it if it has data

    # first pass
    for file in dir.rglob("*.json"):
        with file.open("r", encoding="utf-8") as file:
            data = json.load(file)
        valid_url_IDS.add(get_ID(data["url"]))

    # second pass build line per file
    with open("graph.txt", "w", encoding="utf-8") as graph:
        for file in dir.rglob("*.json"):
            with file.open("r", encoding="utf-8") as file:
                data = json.load(file)

            line = str(get_ID(data["url"]))

            soup = BeautifulSoup(data["content"], "html.parser", parse_only=STRAINER)
            urls = [url['href'] for url in soup.find_all('a', href=True)]

            links = set()
            links.add(get_ID(data["url"])) # avoid self links and future duplicate links
            for url in urls:
                if ((url_id := get_ID(url)) in valid_url_IDS) and (url_id not in links): 
                    # URl itself is in valid urls
                    line += f" {str(url_id)}"
                    links.add(url_id)
                elif ((url_id := get_ID(urljoin(data["url"], url))) in valid_url_IDS) and (url_id not in links): 
                    # url as a relative url is valid
                    line += f" {str(url_id)}"
                    links.add(url_id)
                else: # url is not valid, do not add link
                    pass

            # page link extraction complete, add to document
            line += "\n"

            # add line to page
            graph.write(line)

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
