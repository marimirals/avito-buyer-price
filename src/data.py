import json

from src.metric import read_csv_str

def load(path):
    df = read_csv_str(path)
    df["msgs"] = df["payload"].map(json.loads)
    df["buyer"] = df["msgs"].map(lambda ms: [m["text"] for m in ms if not m["side"]])
    df["seller"] = df["msgs"].map(lambda ms: [m["text"] for m in ms if m["side"]])
    return df
