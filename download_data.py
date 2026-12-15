"""Download the supply chain dataset from Kaggle into ./data.

Requires: pip install kagglehub
"""

from pathlib import Path

import kagglehub

DATASET = "ayodejiibrahimlateef/supply-chain-datasets"
DATA_DIR = Path(__file__).resolve().parent / "data"


def main():
    DATA_DIR.mkdir(exist_ok=True)

    # Download latest version
    path = kagglehub.dataset_download(DATASET, output_dir=str(DATA_DIR))

    print("Path to dataset files:", path)


if __name__ == "__main__":
    main()
