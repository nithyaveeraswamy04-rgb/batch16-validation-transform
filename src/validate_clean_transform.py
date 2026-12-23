
# ==============================================================
# Batch 16 Python Task 7
# Source File Validation, Cleansing & Transformation
# Domain: Life Sciences
#
# Script Name: validate_clean_transform.py
#
# Objective:
# To validate incoming pharmacy order files, identify corrupted
# or invalid records, cleanse and transform valid data, calculate
# gross and net sales, and load the processed records into
# PostgreSQL while maintaining data reconciliation.
#
# Main Processing:
# 1. Configure logging and database connection.
# 2. Validate incoming CSV files.
# 3. Clean and standardize source records.
# 4. Remove duplicate orders.
# 5. Quarantine invalid records.
# 6. Exclude cancelled orders.
# 7. Calculate gross and net sales.
# 8. Load valid records into PostgreSQL.
# 9. Archive processed files and reject invalid files.
# 10. Verify record reconciliation.
#
# Created By: Nithya Malliga. V
# ==============================================================


import os
import sys
import shutil
import logging
import configparser

from pathlib import Path
from datetime import datetime
from decimal import Decimal

import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ==============================================================
# 1. PROJECT PATHS AND CONFIGURATION
# ==============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_FILE = BASE_DIR / "config" / "settings.ini"

INCOMING_DIR = BASE_DIR / "data" / "incoming"
ARCHIVE_DIR = BASE_DIR / "data" / "archive"
REJECTED_DIR = BASE_DIR / "data" / "rejected"

OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

QUARANTINE_FILE = OUTPUT_DIR / "quarantined_orders.csv"

LOG_FILE = LOG_DIR / "validation_transform.log"

TABLE_NAME = "stg_clean_pharmacy_orders"

DATABASE_NAME = "pharma_ops_db"

REQUIRED_HEADERS = [
    "order_id",
    "drug_code",
    "hcp_name",
    "territory",
    "vials_qty",
    "unit_price_usd",
    "rebate_pct",
    "order_date",
    "order_status"
]

MAX_REBATE = 25.0
MIN_FILE_SIZE = 50


# ==============================================================
# 2. DIRECTORY AND LOGGING SETUP
# ==============================================================

for directory in [
    INCOMING_DIR,
    ARCHIVE_DIR,
    REJECTED_DIR,
    OUTPUT_DIR,
    LOG_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)


logger = logging.getLogger("ValidationTransform")
logger.setLevel(logging.INFO)
logger.handlers.clear()

formatter = logging.Formatter(
    "%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

formatter.converter = datetime.fromtimestamp

formatter.formatTime = lambda record, datefmt=None: (
    datetime.fromtimestamp(record.created).strftime(
        "%Y-%m-%d %H:%M:%S"
    ) + f",{int(record.msecs):03d}"
)

file_handler = logging.FileHandler(
    LOG_FILE,
    encoding="utf-8"
)

console_handler = logging.StreamHandler(sys.stdout)

file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)


# ==============================================================
# 3. DATABASE CONNECTION
# ==============================================================

def connect_database():

    config = configparser.ConfigParser()

    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {CONFIG_FILE}"
        )

    config.read(CONFIG_FILE)

    db = config["database"]

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=db["user"],
        password=db["password"],
        host=db.get("host", "localhost"),
        port=db.getint("port", 5432),
        database=db.get("database", DATABASE_NAME)
    )

    engine = create_engine(connection_url)

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    logger.info(
        "PostgreSQL connected successfully | Database: %s",
        DATABASE_NAME
    )

    return engine


# ==============================================================
# 4. SOURCE FILE VALIDATION
# ==============================================================

def validate_source_file(file_path):

    logger.info("Validating source file: %s", file_path.name)

    file_size = file_path.stat().st_size

    if file_size < MIN_FILE_SIZE:

        logger.warning(
            "Rejected file: %s | File size: %s bytes",
            file_path.name,
            file_size
        )

        return False

    try:

        df = pd.read_csv(file_path)

        df.columns = df.columns.str.strip().str.lower()

        missing_headers = [
            column for column in REQUIRED_HEADERS
            if column not in df.columns
        ]

        if missing_headers:

            logger.warning(
                "Rejected file: %s | Missing headers: %s",
                file_path.name,
                missing_headers
            )

            return False

        logger.info(
            "File validation successful: %s | Records: %s",
            file_path.name,
            len(df)
        )

        return True

    except Exception as error:

        logger.error(
            "File validation failed: %s | Error: %s",
            file_path.name,
            error
        )

        return False


# ==============================================================
# 5. LOAD VALID SOURCE FILES
# ==============================================================

def load_source_files():

    valid_frames = []
    valid_files = []
    rejected_files = []

    source_files = sorted(INCOMING_DIR.glob("*.csv"))

    logger.info(
        "Incoming CSV files identified: %s",
        len(source_files)
    )

    for file_path in source_files:

        if validate_source_file(file_path):

            df = pd.read_csv(file_path)

            df.columns = df.columns.str.strip().str.lower()

            valid_frames.append(df)

            valid_files.append(file_path)

        else:

            rejected_files.append(file_path)

    if not valid_frames:

        raise ValueError(
            "No valid source files available for processing."
        )

    combined_df = pd.concat(
        valid_frames,
        ignore_index=True
    )

    logger.info(
        "Valid source records collected: %s",
        len(combined_df)
    )

    return combined_df, valid_files, rejected_files


# ==============================================================
# 6. DATA CLEANSING AND STANDARDIZATION
# ==============================================================

def cleanse_data(df):

    logger.info("Starting data cleansing process")

    df = df.copy()

    text_columns = [
        "order_id",
        "drug_code",
        "hcp_name",
        "territory",
        "order_status"
    ]

    for column in text_columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .str.upper()
        )

    # Convert numeric columns

    df["vials_qty"] = pd.to_numeric(
        df["vials_qty"],
        errors="coerce"
    )

    df["unit_price_usd"] = pd.to_numeric(
        df["unit_price_usd"],
        errors="coerce"
    )

    df["rebate_pct"] = pd.to_numeric(
        df["rebate_pct"],
        errors="coerce"
    ).fillna(0)

    # Parse mixed date formats

    df["order_date"] = pd.to_datetime(
        df["order_date"],
        format="mixed",
        errors="coerce"
    )

    if df["order_date"].isna().any():

        raise ValueError(
            "Invalid or missing order dates found in source records."
        )

    if df["vials_qty"].isna().any():

        raise ValueError(
            "Non-numeric or missing vial quantities found."
        )

    if df["unit_price_usd"].isna().any():

        raise ValueError(
            "Invalid or missing unit prices found."
        )

    if (df["unit_price_usd"] < 0).any():

        raise ValueError(
            "Negative unit prices found in source records."
        )

    logger.info("Text and numeric standardization completed")

    logger.info("Mixed date formats standardized successfully")

    return df


# ==============================================================
# 7. DUPLICATE RECORD HANDLING
# ==============================================================

def remove_duplicates(df):

    initial_count = len(df)

    df = df.drop_duplicates(
        subset=["order_id"],
        keep="last"
    ).copy()

    duplicate_count = initial_count - len(df)

    logger.info(
        "Duplicate records removed: %s",
        duplicate_count
    )

    return df, duplicate_count


# ==============================================================
# 8. INVALID RECORD IDENTIFICATION
# ==============================================================

def quarantine_invalid_records(df):

    logger.info("Checking records against business validation rules")

    invalid_qty = df["vials_qty"] <= 0

    invalid_rebate = (
        (df["rebate_pct"] < 0) |
        (df["rebate_pct"] > MAX_REBATE)
    )

    df["rejection_reason"] = ""

    df.loc[
        invalid_qty,
        "rejection_reason"
    ] = "INVALID_QTY"

    df.loc[
        invalid_rebate,
        "rejection_reason"
    ] = df.loc[
        invalid_rebate,
        "rejection_reason"
    ].apply(
        lambda reason:
        f"{reason}|REBATE_OUT_OF_RANGE"
        if reason else "REBATE_OUT_OF_RANGE"
    )

    invalid_mask = invalid_qty | invalid_rebate

    quarantined_df = df[invalid_mask].copy()

    clean_df = df[~invalid_mask].copy()

    logger.info(
        "Records quarantined: %s",
        len(quarantined_df)
    )

    if not quarantined_df.empty:

        logger.info(
            "Quarantine reasons: %s",
            quarantined_df["rejection_reason"].value_counts().to_dict()
        )

    return clean_df, quarantined_df


# ==============================================================
# 9. CANCELLED ORDER EXCLUSION
# ==============================================================

def exclude_cancelled_orders(df):

    cancelled_mask = df["order_status"] == "CANCELLED"

    cancelled_count = cancelled_mask.sum()

    df = df[~cancelled_mask].copy()

    logger.info(
        "Cancelled orders excluded: %s",
        cancelled_count
    )

    return df, cancelled_count


# ==============================================================
# 10. SALES CALCULATION AND TRANSFORMATION
# ==============================================================

def transform_sales_data(df):

    logger.info("Starting sales calculations")

    df["gross_sales_usd"] = (
        df["vials_qty"] *
        df["unit_price_usd"]
    )

    df["net_sales_usd"] = (
        df["gross_sales_usd"] *
        (1 - df["rebate_pct"] / 100)
    )

    df["gross_sales_usd"] = df[
        "gross_sales_usd"
    ].round(2)

    df["net_sales_usd"] = df[
        "net_sales_usd"
    ].round(2)

    final_columns = [
        "order_id",
        "drug_code",
        "hcp_name",
        "territory",
        "vials_qty",
        "unit_price_usd",
        "rebate_pct",
        "order_date",
        "order_status",
        "gross_sales_usd",
        "net_sales_usd"
    ]

    df = df[final_columns].copy()

    logger.info(
        "Gross and net sales calculations completed"
    )

    logger.info(
        "Final transformed records: %s",
        len(df)
    )

    return df


# ==============================================================
# 11. QUARANTINE OUTPUT
# ==============================================================

def save_quarantine_file(df):

    if not df.empty:

        df.to_csv(
            QUARANTINE_FILE,
            index=False
        )

        logger.info(
            "Quarantine records saved: %s",
            QUARANTINE_FILE
        )

    else:

        logger.info("No invalid records identified")


# ==============================================================
# 12. DATABASE TABLE CREATION AND DATA LOADING
# ==============================================================

def load_into_database(engine, df):

    logger.info("Starting PostgreSQL staging table load")

    create_table_sql = text("""
        CREATE TABLE IF NOT EXISTS stg_clean_pharmacy_orders (

            order_id VARCHAR(50) PRIMARY KEY,
            drug_code VARCHAR(50),
            hcp_name VARCHAR(150),
            territory VARCHAR(100),
            vials_qty INTEGER,
            unit_price_usd NUMERIC(12,2),
            rebate_pct NUMERIC(5,2),
            order_date TIMESTAMP,
            order_status VARCHAR(50),
            gross_sales_usd NUMERIC(14,2),
            net_sales_usd NUMERIC(14,2)

        )
    """)

    with engine.begin() as connection:

        connection.execute(create_table_sql)

        logger.info("Staging table verified or created")

        connection.execute(
            text(
                "TRUNCATE TABLE stg_clean_pharmacy_orders"
            )
        )

        logger.info("Existing staging records truncated")

        df.to_sql(
            TABLE_NAME,
            con=connection,
            if_exists="append",
            index=False,
            method="multi"
        )

        logger.info(
            "PostgreSQL records loaded successfully: %s",
            len(df)
        )

    logger.info(
        "Database transaction committed successfully"
    )


# ==============================================================
# 13. SOURCE FILE ARCHIVING AND REJECTION
# ==============================================================

def move_files(valid_files, rejected_files):

    for file_path in valid_files:

        destination = ARCHIVE_DIR / file_path.name

        if destination.exists():

            destination = ARCHIVE_DIR / (
                f"{file_path.stem}_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                f"{file_path.suffix}"
            )

        shutil.move(
            str(file_path),
            str(destination)
        )

        logger.info(
            "Processed source file archived: %s",
            destination.name
        )

    for file_path in rejected_files:

        destination = REJECTED_DIR / file_path.name

        if destination.exists():

            destination = REJECTED_DIR / (
                f"{file_path.stem}_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                f"{file_path.suffix}"
            )

        shutil.move(
            str(file_path),
            str(destination)
        )

        logger.info(
            "Invalid source file moved to rejected folder: %s",
            destination.name
        )


# ==============================================================
# 14. RECORD RECONCILIATION
# ==============================================================

def reconcile_records(
    original_count,
    duplicate_count,
    quarantine_count,
    cancelled_count,
    loaded_count
):

    accounted_records = (
        duplicate_count +
        quarantine_count +
        cancelled_count +
        loaded_count
    )

    logger.info("------------------------------------------")

    logger.info("RECORD RECONCILIATION")

    logger.info("Original records       : %s", original_count)

    logger.info("Duplicate records      : %s", duplicate_count)

    logger.info("Quarantined records    : %s", quarantine_count)

    logger.info("Cancelled records      : %s", cancelled_count)

    logger.info("Successfully loaded    : %s", loaded_count)

    logger.info("------------------------------------------")

    if original_count != accounted_records:

        raise ValueError(
            "Record reconciliation failed. "
            f"Original: {original_count}, "
            f"Accounted: {accounted_records}"
        )

    logger.info(
        "Record reconciliation successful: %s = %s",
        original_count,
        accounted_records
    )


# ==============================================================
# 15. MAIN EXECUTION
# ==============================================================

def main():

    start_time = datetime.now()

    logger.info(
        "validate_clean_transform.py started at %s",
        start_time.strftime("%d/%m/%Y %H:%M:%S")
    )

    try:

        # Database connection

        engine = connect_database()

        # Source file validation

        raw_df, valid_files, rejected_files = load_source_files()

        original_count = len(raw_df)

        # Data cleansing

        cleaned_df = cleanse_data(raw_df)

        # Duplicate removal

        cleaned_df, duplicate_count = remove_duplicates(
            cleaned_df
        )

        # Invalid record quarantine

        cleaned_df, quarantined_df = quarantine_invalid_records(
            cleaned_df
        )

        # Cancelled order exclusion

        cleaned_df, cancelled_count = exclude_cancelled_orders(
            cleaned_df
        )

        # Sales transformation

        final_df = transform_sales_data(cleaned_df)

        # Database loading

        load_into_database(
            engine,
            final_df
        )

        # Quarantine output

        save_quarantine_file(quarantined_df)

        # File management

        move_files(
            valid_files,
            rejected_files
        )

        # Reconciliation

        reconcile_records(
            original_count,
            duplicate_count,
            len(quarantined_df),
            cancelled_count,
            len(final_df)
        )

        logger.info(
            "Total processing time: %s seconds",
            round(
                (datetime.now() - start_time).total_seconds(),
                2
            )
        )

        logger.info(
            "VALIDATION AND TRANSFORMATION PIPELINE COMPLETED SUCCESSFULLY"
        )

        engine.dispose()

    except Exception as error:

        logger.exception(
            "Pipeline execution failed: %s",
            error
        )

        raise


if __name__ == "__main__":

    main()
