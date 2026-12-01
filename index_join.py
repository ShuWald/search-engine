from multiprocessing import Pool
from pathlib import Path
import sys
from src.index import merge_inverts
from argparse import ArgumentParser
import os

def main():

    parser = ArgumentParser(description="Create an index over some files.")
    parser.add_argument("index")
    parser.add_argument("input", nargs='*')
    parser.add_argument("-f", action="store_true")

    args = parser.parse_args()

    if not any(args.index.endswith(a) for a in [".index", ".invert"]):
        print("Index file should have .index or .invert extension.")
        return

    print(f"Using {args.index}")
    if not args.f and os.path.isfile(args.index):
        print("Index already exists, -f to override.")
        return

    if not os.path.exists(Path(args.index).parent):
        os.mkdir(Path(args.index).parent)

    try:
        with Pool() as pool:
            merge_inverts(args.index, args.input)
    except KeyboardInterrupt:
        print("Index merge interrupted by user.")
    except Exception as e:
        print(f"Exception occurred: {e}")
        raise

if __name__ == "__main__":
    main()
