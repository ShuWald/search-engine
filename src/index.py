import re
import heapq
from pylab import ndarray
from collections import defaultdict, Counter
import json
from doc import Doc
import asyncio
import logger
import os
from typing import Iterable
from pathlib import Path
from multiprocessing import Process, Pool
import numpy as np
import math
import heapq

log = logger.get_file_logger("Index", propagate=True)

def flat(xss: list[Iterable]) -> list:
    out = []
    for xs in xss:
        out.extend(xs)
    return out

k_chunksize = 1000

def find_files(end: str, dirs: list[Path] | Path) -> list[Path]:
    if isinstance(dirs, list):
        return flat([find_files(end, Path(d)) for d in sorted(dirs)])
    items = sorted(os.listdir(dirs))
    out = []
    for item in items:
        p = dirs / item
        if item.endswith(end):
            out.append(p)
        elif os.path.isdir(p):
            out.extend(find_files(end, p))
    return out

def chunk(name: str, xs: list) -> tuple[list[str], list[list]]:
    k = k_chunksize
    return ([f"{name}-{r}" for r in range(0, len(xs), k)], [xs[n: n+k] for n in range(0, len(xs), k)])

def index_all(name: str, dirs: list[Path]):
    files = find_files(".json", dirs)
    names, chunks = chunk(name, files)
    print(f"chunks are lengths {[len(c) for c in chunks]}")
    name_chunks = [n+".chunk" for n in names]
    name_inverts = [n+".invert" for n in names]
    name_index = name+".index"
    with Pool() as pool:
        print(f"Parsing {len(name_chunks)} chunks of {k_chunksize} files.")
        pool.starmap(parse_chunk, list(zip(name_chunks, chunks, [log]*len(name_chunks))))
        log.info(f"Inverting {len(name_chunks)} chunks of {k_chunksize} files.")
        pool.starmap(invert_chunk, zip(name_inverts, name_chunks, [log]*len(name_chunks)))
    log.info(f"Merging into {name_index}.")
    merge_inverts(name_index, name_inverts)
    log.info("Index complete.")

def cleanup(name):
    # TODO: delete chunks/inverts
    pass

def parse_chunk(name: str, files: list[Path], log):
    # write tokens/scores to file linearly
    already_read: set[str] = set()
    if os.path.exists(name):
        with open(name, "r") as f:
            for line in f:
                try:
                    already_read.add(json.loads(line)[0])
                except KeyboardInterrupt:
                    raise
                except Exception:
                    log.error(f"Failed to read chunk file, regenerating.")
                    os.remove(name)
                    already_read = set()
    with open(name, "a") as f:
        for file in files:
            if file.as_posix() in already_read:
                continue
            with open(file) as content:
                try:
                    jstuff = json.load(content)
                    doc = Doc(jstuff)
                    wordweights: dict[str, int] = doc.wordweights
                    json.dump([file.as_posix(), doc.url, wordweights], f, indent=None, separators=(',', ':'))
                    f.write("\n")
                except KeyboardInterrupt:
                    raise
                except TimeoutError as e:
                    log.error(f"Error: {e}")
                    log.error(f"Failed to parse doc in time: {jstuff['url']}")
                except ValueError as e:
                    log.error(f"Found error during parsing: {e}")
    log.info(f"Completed chunk.")


"""
Inverted index has such format:
    jsons offset (8 bytes)
    postings list [doc_id, score] (2x4 bytes)
    term locations { term: offset } \n
    doc ids { url : doc_id }
"""
def invert_chunk(out, chunk, log):
    # invert chunk to be an index file
    doc_ids: dict[str, int] = {}
    word_postings: dict[str, list[tuple[int, int]]] = defaultdict(lambda: [])
    with open(chunk, "r") as f:
        for line in f:
            line = json.loads(line)
            wordweights: dict[str, int]
            _, url, wordweights = line
            doc_id = doc_ids[url] = len(doc_ids)
            for word, weight in wordweights.items():
                word_postings[word].append((doc_id, weight))

    term_locs: dict[str, int] = {}
    x = bytes()
    words = sorted(word_postings.keys())
    int_width = 2
    postings_length = sum(len(postings) * int_width * 2 for postings in word_postings.values())
    offset_index = 8 + postings_length
    pos = 8
    with open(out, "wb") as f:
        f.write(offset_index.to_bytes(8, byteorder='big'))
        for word in sorted(word_postings.keys()):
            term_locs[word] = pos
            # TODO: write via numpy buffer
            for posting in word_postings[word]:
                f.write(posting[0].to_bytes(int_width, byteorder='big'))
                try:
                    f.write(posting[1].to_bytes(int_width, byteorder='big'))
                except OverflowError as e:
                    url = next((k for k, v in doc_ids.items() if v == posting[0]))
                    log.error(f"OverflowError {e}")
                    log.error(f"Overflow in word count: {word} in {url}")
                    f.write((2**int_width-1).to_bytes(int_width, byteorder='big'))
            pos += len(word_postings[word]) * int_width * 2
        assert pos == offset_index, f"{pos} == {offset_index}"
        f.write(json.dumps(term_locs).encode())
        f.write("\n".encode())
        f.write(json.dumps(doc_ids).encode())
    log.info(f"Completed invert.")

def merge_inverts(out, files):
    # TODO: shard
    # merge into out
    n = len(files)
    indices = [Index(file) for file in files]

    num_docs = 0
    all_doc_ids: dict[str, int] = {} # map chunk -> doc id -> new doc id
    all_doc_urls: dict[int, str] = {} # map chunk -> doc id -> new doc id
    ind_doc_id: list[dict[int, int]] = [] # map chunk -> doc id -> new doc id
    all_terms: set[str] = set()
    for ind in indices:
        ind_doc_id.append({})
        i = len(ind_doc_id)-1
        for doc, url in ind.doc_urls.items():
            if doc in all_doc_ids:
                new_id = all_doc_ids[url]
            else:
                all_doc_ids[url] = num_docs
                new_id = num_docs
                all_doc_urls[new_id] = url
                num_docs += 1
            ind_doc_id[i][doc] = new_id
        all_terms.update(ind.term_interval.keys())
    all_terms: list[str] = list(all_terms)

    dt = np.dtype([('id', '>H'), ('score', '>H')])
    has_duplicates = 0

    with open(out, "wb") as f:
        int_width = 2
        term_locs: dict[str, int] = {}

        f.write((0).to_bytes(8, byteorder='big')) # temporary, will seek back later
        pos = 8

        for term in sorted(all_terms):
            postings: list = []
            for i in range(n):
                doc_map = ind_doc_id[i]
                fresh = indices[i]._postings(term)
                ids, scores = fresh['id'], fresh['score']
                postings.extend([(doc_map[k], v) for k, v in zip(ids, scores)])
            # postings = np.concat(*postings_lists, dtype=Index.dt)
            postings.sort(key=lambda k: k[0])
            if not has_duplicates:
                counts = Counter([p[0] for p in postings])
                for doc, count in counts.items():
                    if count > 1:
                        print(f"Duplicate doc ids found for {all_doc_urls[doc]}")
                    # has_duplicates = True

            term_locs[term] = pos
            for doc_id, score in postings:
                f.write(int(doc_id).to_bytes(int_width, byteorder='big'))
                f.write(int(score).to_bytes(int_width, byteorder='big'))
                pos += int_width * 2

        json_offsets = pos

        f.seek(0)
        f.write((json_offsets).to_bytes(8, byteorder='big'))

        f.seek(json_offsets)
        f.write(json.dumps(term_locs).encode())
        f.write("\n".encode())
        f.write(json.dumps(all_doc_ids).encode())




class Index:
    dt = np.dtype([('id', '>H'), ('score', '>H')])
    max_cache = 2**16

    def __init__(self, filename):
        self.filename = filename
        self.intervals: list[tuple[int, int, str]]
        self.term_interval: dict[str, int]
        self.doc_urls: dict[int, str]

        self.cache_classes: dict[int, tuple[int, int, list[str]]] = {} # numpy base id -> size, usage recency, set of tokens
        self.cache_arrays: dict[str, np.ndarray] = {} # token -> postings
        self.cache_size = 0 # in number of postings
        self.cache_tick = 0

        self._open()

    def _open(self):
        self.file = open(self.filename, "rb")
        f = self.file
        json_index = int.from_bytes(f.read(8), byteorder='big')
        f.seek(json_index)
        line1 = f.readline()
        term_locs = sorted(json.loads(line1).items(), key=lambda x: x[1])
        next_locs = sorted([t[1] for t in term_locs])[1:] + [json_index]

        term_ranges = [(kv[0], (kv[1], r)) for kv, r in zip(term_locs, next_locs)]
        self.intervals = [(r[0], r[1], tok) for tok, r in term_ranges]
        self.term_interval = dict(zip([x[0] for x in term_ranges], range(len(self.intervals))))

        line2 = f.readline()
        self.doc_urls = { i: doc for doc, i in json.loads(line2).items() }
        self.num_docs: int = len(self.doc_urls)
        # TODO: cache common words?

    def summary(self):
        print(f"Index {self.filename} has:")
        print(f"    documents: {len(self.doc_urls)}")
        print(f"    top terms: {[(abc[2], (abc[1]-abc[0])//4) for abc in sorted(self.intervals, key=lambda abc: abc[1]-abc[0])][-10:]}")
        sizes = sorted([b-a for a, b, _ in self.intervals])
        n_terms = len(sizes)
        s = self.dt.itemsize
        print(f"    indexed terms: {n_terms}")
        print(f"    average postings per term: {sum(sizes) / s / n_terms}")
        print(f"    deciles: {[sizes[int((n_terms-1)*n/10)]//s for n in range(0, 11)]}")

    def _cache_delete(self, token: str):
        if token in self.cache_arrays:
            size, _, toks = self.cache_classes.pop(id(self.cache_arrays[token].base))
            for tok in toks:
                self.cache_arrays.pop(tok)
            self.cache_size -= size
            # print(f"Cleared postings from cache: size now {self.cache_size}, -{size}")

    def _cache_get(self, token: str) -> np.ndarray | None:
        if token in self.cache_arrays:
            array = self.cache_arrays[token]
            base = array.base if array.base is not None else array
            i = id(base)
            if i in self.cache_classes:
                size, _, toks = self.cache_classes[i]
                self.cache_tick += 1
                self.cache_classes[id(array)] = size, self.cache_tick, toks
            else:
                assert False, "missing from cache_classes"
            return array
        return None

    def _cache_add(self, token: str, array: np.ndarray) -> np.ndarray:
        base_id = id(array.base)
        base = array.base
        if base is None:
            base = array
        if (cache := self._cache_get(token)) is not None:
            return cache
        self.cache_arrays[token] = array
        self.cache_tick += 1

        if base_id in self.cache_classes:
            size, _, toks = self.cache_classes[base_id]
            if token not in toks:
                toks.append(token)
            self.cache_classes[base_id] = (size, self.cache_tick, toks)
        else:
            self.cache_classes[base_id] = (base.size, self.cache_tick, [token])
            self.cache_size += base.size
            if self.cache_size > self.max_cache:
                delete_item = min(self.cache_classes.items(), key=lambda base_sizetimetokens: base_sizetimetokens[1][1])
                self._cache_delete(delete_item[1][2][0])
        return array

    def _postings(self, token: str) -> np.ndarray:
        if token not in self.term_interval:
            return np.array([], dtype=self.dt)
        if (cached := self._cache_get(token)) is not None:
            return cached
        begin = self.term_interval[token]

        min_read = 2**10 # minimum to read in bytes
        s = self.dt.itemsize

        r = self.intervals[begin]
        ranges: list[tuple[int, int, str]] = []
        next_read = (r[1]-r[0])//self.dt.itemsize
        # read just up to 16k but not more unncessarily
        i = begin
        while next_read <= min_read or len(ranges) == 0:
            ranges.append(r)
            i += 1
            if i < len(self.intervals):
                prev = r
                r = self.intervals[i]
                assert prev[1] == r[0]
                next_read += (r[1]-r[0])//s
            else:
                break

        self.file.seek(ranges[0][0])
        total_count = (ranges[-1][1]-ranges[0][0])//s
        base = np.fromfile(self.file, count=total_count, dtype=self.dt)
        offset = ranges[0][0]
        for r in ranges:
            self._cache_add(r[2], base[(r[0]-offset)//s:(r[1]-offset)//s])
        array = self._cache_get(token)
        assert array is not None, f"missing token just added to cache `{re.escape(token)}`"
        return array

    def query(self, tokens: list[str]) -> list[tuple[str, list[float]]]:
        if len(tokens) == 0:
            return []
        doc_ids = [self._postings(tok) for tok in tokens]
        locs = [0 for _ in doc_ids]
        maxs = [len(ds) for ds in doc_ids]
        f = self.file

        pos = 0
        result: list[tuple[str, list[float]]] = []
        min_id = 0
        while all(l < m for l, m in zip(locs, maxs)):
            # TODO: broken on multiple input
            min_id = min(ds[l]['id'] for ds, l in zip(doc_ids, locs))
            if all(ds[l]['id'] == min_id for ds, l in zip(doc_ids, locs)):
                result.append((self.doc_urls[min_id], list(int(ds[l]['score']) for ds, l in zip(doc_ids, locs))))
                for i in range(len(locs)):
                    locs[i] += 1
            else:
                # TODO: optimize by increment until cur max
                for i in range(len(locs)):
                    if doc_ids[i][locs[i]]['id'] == min_id:
                        locs[i] += 1
        return result

    # Avoids disk reads specifically for document frequency
    def _df(self, token: str) -> int:
        if token not in self.term_ranges:
            return 0
        start, end = self.term_ranges[token]
        return (end - start) // self.dt.itemsize

    def ranking(self, tokens, k = 10):
        # calculate df

        idf_scores = dict()
        tfidf = dict()

        # query words 
        for tok in tokens:
            # Use _df instead of _postings
            df = self._df(tok)
            # df = len(self._postings(tok))
     
            if(df == 0):
                return[]
            else:
                idf = math.log10(self.num_docs/df)
                idf_scores[tok] = idf

        matches = self.query(tokens)
        # for each matching page, compute tfidf 
        for url, tfs in matches:
            total_tf_idf_score = 0 
            # for each query word 
            for i in range(len(tokens)):
               tok = tokens[i]
               tf = tfs[i]
               total_tf_idf_score += (1+math.log10(tf))*idf_scores[tok]
            tfidf[url] = total_tf_idf_score

        scored_urls = [(score, url) for url, score in tfidf.items()]
        topk = heapq.nlargest(k, scored_urls)

        return [url for score, url in topk]

    def soft_conjunction_ranking(self, tokens, k = 10, contain_scores = False):
        idf_threshold = 0.4 
        min_query_prop = 0.75 
        N = self.num_docs

        idf_scores = dict()
        postings_per_tok = dict() 

        for tok in tokens:
            postings = self._postings(tok)
            df = len(postings)
            if df == 0: 
                continue
            idf_scores[tok] = math.log10(N/df)
            postings_per_tok[tok] = postings


        if (len(idf_scores) == 0):
            return[]

        new_query = []
        for tok in idf_scores:
            if idf_scores[tok] >= idf_threshold:
                new_query.append(tok)

        if not new_query:
            new_query = list(idf_scores)

        match_frequency = dict() 
        scores = dict()

        for tok in new_query:
            idf = idf_scores[tok]
            for posting in postings_per_tok[tok]:
                page = int(posting['id'])
                tf = int(posting['score'])
                match_frequency[page] = match_frequency.get(page, 0) + 1
                scores[page] = scores.get(page, 0) +  (1 + math.log10(tf)) * idf 

        n = len(new_query)
        min_matches = math.ceil(min_query_prop * n)
        min_pages = k if k is not None else 10

        while True: 
            candidates = []
            for page in match_frequency:
                if match_frequency[page] >= min_matches:
                    candidates.append(page)

            if min_matches <= 1 or len(candidates) >= min_pages:
                break
            min_matches -= 1

        scored_pages = []
        for page in candidates:
            scored_pages.append((scores[page], page))

        if k is  None: 
            topk = scored_pages
        else:
            topk  = heapq.nlargest(k, scored_pages)
        results = []

        for score, page in topk:
            if contain_scores:
                results.append((self.doc_urls[page], score))
            else:
                results.append(self.doc_urls[page])

        return results


