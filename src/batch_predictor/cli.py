"""Command-line interface: load-data, train, predict, summary."""

import argparse
import sys

def main():
    parser = argparse.ArgumentParser(prog="batch-predictor")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("load-data", help="Load historical data into the database")
    sub.add_parser("train",  help="Train the model using historical data")

    p = sub.add_parser("predict")
    p.add_argument("--start", type=str, help="Start date for the prediction window (YYYY-MM-DD)")
    p.add_argument("--end", type=str, help="End date for the prediction window (YYYY-MM-DD)")
    p.add_argument("--force", action="store_true" , help="Force reprocessing of the prediction window")
    p.add_argument("--next", action="store_true", help="Process the next batch run")

    s=sub.add_parser("summary")
    s.add_argument("--run_id", type=int, help="Show summary of the batch run by run_id")


    args = parser.parse_args()

    try:
        if args.command == "load-data":
            from .load_raw import main as load_data
            load_data()
        elif args.command == "train":
            from .train import main as train_model
            train_model()
        elif args.command == "predict":
            from .predict import main as run_batch
            run_batch(args.start, args.end, args.force, args.next)
        elif args.command == "summary":
            from .summary import main as show_summary
            show_summary(args.run_id)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()