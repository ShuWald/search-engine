import json
import ijson
from pathlib import Path
from argparse import ArgumentParser
from parser import ContentParser


DEFAULT_DIRECTORY = Path("Data/DEV")
DEFAULT_INDEX = Path("urls_to_path.jsonl")


class ContentRetriever:
    def __init__(
        self,
        directory: Path = DEFAULT_DIRECTORY,
        index: Path = DEFAULT_INDEX,
        force: bool = False,
    ):
        self.directory = Path(directory)
        self.index = Path(index)
        self.urltopath = {}
        if force or not self.index.exists():
            self.build_index()
        self.load_index()

    def build_index(self):
        self.find_files(".json", self.directory)

    def find_files(self, end: str, dirs: list[Path] | Path):
        if isinstance(dirs, Path):
            dirs = [dirs]
        with self.index.open("w", encoding="utf-8") as index:
            for directory in dirs:
                for path in sorted(directory.rglob(f"*{end}")):
                    with path.open("rb") as f:
                        url = next(
                            (
                                value
                                for prefix, event, value in ijson.parse(f)
                                if prefix == "url" and event == "string"
                            ),
                            None
                        )
                    if url is not None:
                        index.write(json.dumps({
                            "url": url,
                            "path": str(path)
                        }) + "\n")

    def load_index(self):
        with self.index.open(encoding="utf-8") as f:
            self.urltopath = {
                entry["url"]: Path(entry["path"])
                for line in f
                if line.strip()
                for entry in [json.loads(line)]
            }

    def get_content(self, url):
        path = self.urltopath.get(url)
        if path is None:
            return None

        with path.open(encoding="utf-8") as f:
            data = json.load(f)

        parser = ContentParser(data["content"])
        return parser.parse()


if __name__ == "__main__":
    cli = ArgumentParser(description="URL to local content mapping")

    cli.add_argument("-d", "--directory", type=Path, default=DEFAULT_DIRECTORY)
    cli.add_argument("-i", "--index", type=Path, default=DEFAULT_INDEX)
    cli.add_argument("-f", "--force", action="store_true")

    args = cli.parse_args()

    ContentRetriever(
        directory=args.directory,
        file=args.index,
        force=args.force
    )

    