from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[3]
SILVER_DIR = ROOT_DIR / 'data' / 'silver'
RAW_DIR = ROOT_DIR / 'data' / 'raw'

DATAFRAME_WRITER_MODE = 'overwrite'