"""Command-line interface: load-data, train, predict, summary."""

import json
import joblib
from pathlib import Path
import pandas as pd
import sqlalchemy
from datetime import datetime, timezone
from .db import get_engine
from .config import load_settings
from .features import read_features, split_train_eval
from .validate import validate


parser = argparse.ArgumentParser(prog="batch-predictor")
sub = parser.add_subparsers(dest="command", required=True)
p = sub.add_parser("predict")
p.add_argument("--start")
p.add_argument("--force", action="store_true")
args = parser.parse_args()





if __name__=='__main__':
    start='2017:04:03'
    end='2018:04:03'
    train_end='2018:01:03'
    settings=load_settings()
    engine=get_engine(settings)
    print("db connection estabilisged successfully!")
    df=read_features(engine, start, end)
    print("Dataframe returned successfully!")
    print(df["is_late"].value_counts(normalize=True))
    train, eval=split_train_eval(df, train_end)
    print("input data splitted into train and evaluation sets successfully!")