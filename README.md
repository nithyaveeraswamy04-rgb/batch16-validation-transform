# Batch 16 Python Task 7
# Source File Validation, Cleansing & Transformation (Life Sciences)

**Project Name:** `batch16-validation-transform`  
**Task:** Task 7 – Source File Validation, Cleansing & Transformation  
**Domain:** Life Sciences / Pharmaceutical Data Analytics  
**Created By:** Nithya Malliga. V  
**Cohort:** Batch 16 – Python Pre-Engagement Activity  
**Database:** PostgreSQL  
**Primary Language:** Python  

---

## 1. Project Overview

This project implements a Python-based data processing pipeline for validating, cleansing, transforming and loading pharmaceutical order data.

In pharmaceutical data environments, incoming source files may contain missing values, incorrect data types, duplicate records, invalid quantities, inconsistent formatting and incomplete information.

The pipeline processes incoming CSV files through multiple validation and transformation stages to ensure that only acceptable records are loaded into the PostgreSQL staging table.

Invalid records are separated and maintained in a quarantine output file, while invalid source files are moved to a rejected folder. Successfully processed source files are archived for record maintenance and traceability.

The pipeline also performs record reconciliation to verify that the original records are properly accounted for after processing.

## 2. Project Objectives

The main objectives are:

- Validate incoming CSV files before processing.
- Verify file integrity, size and required column headers.
- Standardize column names and textual values.
- Convert numeric and date fields into appropriate data types.
- Identify and remove duplicate order records.
- Detect invalid quantities and rebate percentages.
- Separate invalid records into a quarantine dataset.
- Exclude cancelled pharmaceutical orders.
- Calculate gross sales and net sales.
- Load cleansed and transformed records into PostgreSQL.
- Archive successfully processed files.
- Move invalid source files into the rejected directory.
- Maintain execution logs and perform record reconciliation.

## 3. Technologies and Libraries Used

| Technology / Library | Purpose |
|---|---|
| Python | Main programming language |
| Pandas | CSV reading, cleansing and transformation |
| SQLAlchemy | PostgreSQL database connectivity |
| Psycopg2 | PostgreSQL database driver |
| ConfigParser | Database configuration management |
| Logging | Execution monitoring and error tracking |
| Pathlib | File and directory management |
| Shutil | Source file movement and archiving |
| PostgreSQL | Staging and storage of processed records |

## 4. Project Directory Structure

```text
batch16-validation-transform/
│
├── config/
│   └── settings.ini
│
├── data/
│   ├── incoming/
│   │   ├── pharmacy_orders_20261215.csv
│   │   └── empty_corrupt.csv
│   │
│   ├── archive/
│   │
│   └── rejected/
│
├── output/
│   └── quarantined_orders.csv
│
├── logs/
│   └── validation_transform.log
│
├── sql/
│
├── src/
│   └── validate_clean_transform.py
│
├── .gitignore
├── requirements.txt
└── README.md
```

### Directory Description

**config/**

Contains the database configuration file used to establish the PostgreSQL connection.

**data/incoming/**

Stores the original CSV files received for processing.

**data/archive/**

Stores source files that have successfully completed the processing workflow.

**data/rejected/**

Stores invalid or corrupted source files that fail initial file validation.

**output/**

Contains the exported quarantine dataset holding invalid individual records.

**logs/**

Stores execution logs, including processing information, validation results, database operations and errors.

**sql/**

Reserved for SQL scripts associated with database setup and verification.

**src/**

Contains the main Python pipeline implementation.

## 5. Pipeline Architecture

The project follows a sequential data processing workflow.

```text
Incoming CSV Files
        |
        v
Source File Discovery
        |
        v
File Validation
        |
        +----------------------+
        |                      |
        v                      v
   Valid Files           Invalid Files
        |                      |
        v                      v
 Data Cleansing             Rejected
        |
        v
 Data Standardization
        |
        v
 Duplicate Detection
        |
        v
 Invalid Record Checks
        |
        +----------------------+
        |                      |
        v                      v
 Valid Records          Quarantine Records
        |
        v
 Cancelled Order Filtering
        |
        v
 Sales Calculations
        |
        v
 PostgreSQL Staging Table
        |
        v
 Record Reconciliation
        |
        v
 Pipeline Completion
```

## 6. Processing Methodology

### 6.1 Database Configuration and Connectivity

The pipeline reads database connection details from `config/settings.ini`.

SQLAlchemy is used to establish the connection with PostgreSQL through the Psycopg2 driver.

The connection is verified before processing begins.

**Database details:**

- Database: `batch16_sql_lab8`
- Host: `localhost`
- Port: `5432`
- User: `postgres`

Sensitive credentials are maintained separately in the configuration file and excluded from Git tracking.

### 6.2 Source File Discovery and Validation

The pipeline identifies CSV files available in the incoming directory.

Each file is checked for:

- File availability.
- Minimum file size.
- Readability.
- Required column headers.
- CSV structure and integrity.

Files that pass validation proceed to data processing.

Files that fail validation are moved to the rejected directory.

### 6.3 Data Cleansing and Standardization

Pandas is used to clean and standardize the source records.

The cleansing process includes:

- Removing unnecessary spaces from column names.
- Converting column names into lowercase.
- Standardizing textual values.
- Converting quantity and price fields into numeric formats.
- Converting order dates into datetime format.
- Identifying missing or invalid values.

This stage ensures consistency before applying business validation rules.

### 6.4 Duplicate Record Detection

Duplicate order records are identified using the `order_id` field.

Where duplicate order identifiers exist, the pipeline retains the latest occurrence and removes the remaining duplicate records.

The number of removed records is recorded in the execution log.

### 6.5 Business Rule Validation and Quarantine

The pipeline evaluates individual records against defined business validation rules.

The primary validation checks include:

| Validation Field | Business Rule |
|---|---|
| Vials Quantity | Must be greater than zero |
| Unit Price | Must not be negative |
| Rebate Percentage | Must be between 0% and 25% |
| Order Date | Must contain a valid date |
| Order ID | Required for identifying orders |

Records that fail applicable business validation checks are separated into a quarantine dataset.

Each quarantined record is associated with a rejection reason to support further investigation.

The quarantine dataset is exported as:

`output/quarantined_orders.csv`

### 6.6 Cancelled Order Filtering

Orders with the status `CANCELLED` are excluded from the final sales dataset.

The number of cancelled orders filtered out is recorded separately in the execution log.

### 6.7 Sales Calculation and Transformation

The pipeline calculates gross and net sales using the available order quantity, unit price and rebate percentage.

**Gross Sales Calculation**

Gross Sales = Vials Quantity × Unit Price

**Net Sales Calculation**

Net Sales = Gross Sales × (1 − Rebate Percentage / 100)

Both calculated values are rounded to two decimal places.

The final transformed dataset contains:

- Order ID
- Drug Code
- HCP Name
- Territory
- Vials Quantity
- Unit Price
- Rebate Percentage
- Order Date
- Order Status
- Gross Sales
- Net Sales

### 6.8 PostgreSQL Data Loading

The cleansed and transformed records are loaded into the PostgreSQL staging table.

**Target Table:** `stg_clean_pharmacy_orders`

SQLAlchemy manages the database interaction, while Pandas supports bulk record insertion.

The database transaction ensures that the staging-table load is committed as a unit or rolled back if an error occurs.

### 6.9 File Archiving and Rejection

After successful processing:

- Valid source files are moved into the archive directory.
- Invalid source files are moved into the rejected directory.
- Quarantined individual records are maintained separately in the output directory.

This maintains separation between successfully processed files, rejected files and invalid individual records.

### 6.10 Record Reconciliation

Record reconciliation verifies that all source records are accounted for during processing.

The reconciliation formula is:

**Original Records = Duplicate Records + Quarantined Records + Cancelled Records + Successfully Loaded Records**

A balanced reconciliation confirms that the processing counts are consistent.

The reconciliation result is recorded in the execution log.

## 7. Database Details

**Database:** `batch16_sql_lab8`

**Schema:** `public`

**Target Table:** `stg_clean_pharmacy_orders`

The staging table stores the final cleansed and transformed pharmaceutical order records.

| Column | Data Type |
|---|---|
| order_id | VARCHAR(50) |
| drug_code | VARCHAR(50) |
| hcp_name | VARCHAR(150) |
| territory | VARCHAR(100) |
| vials_qty | INTEGER |
| unit_price_usd | NUMERIC(12,2) |
| rebate_pct | NUMERIC(5,2) |
| order_date | TIMESTAMP |
| order_status | VARCHAR(50) |
| gross_sales_usd | NUMERIC(14,2) |
| net_sales_usd | NUMERIC(14,2) |

## 8. Configuration

Database connection settings are maintained in:

`config/settings.ini`

Example configuration:

```ini
[database]
host = localhost
port = 5432
database = batch16_sql_lab8
user = postgres
password = YOUR_POSTGRES_PASSWORD
```

The actual configuration file is excluded from version control to protect database credentials.

## 9. Installation and Execution

### Step 1: Create and Activate Virtual Environment

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 2: Install Required Libraries

```powershell
pip install pandas sqlalchemy psycopg2-binary
```

### Step 3: Prepare Input Files

Place the pharmaceutical order CSV files inside:

```text
data/incoming/
```

### Step 4: Configure PostgreSQL

Update the database connection details in:

```text
config/settings.ini
```

### Step 5: Execute the Pipeline

Run the following command from the project root:

```powershell
python src/validate_clean_transform.py
```

### Step 6: Verify Outputs

Check the following locations:

- `data/archive/` – Successfully processed source files.
- `data/rejected/` – Invalid source files.
- `output/quarantined_orders.csv` – Invalid individual records.
- `logs/validation_transform.log` – Execution details.

Verify the PostgreSQL staging table using pgAdmin or SQL queries.

## 10. Logging and Execution Monitoring

Python logging is implemented to monitor the pipeline execution.

The log captures:

- Script start date and time.
- Database connection status.
- Incoming file discovery.
- Source file validation results.
- Data cleansing and standardization.
- Duplicate record counts.
- Quarantine record counts.
- Cancelled order counts.
- Database loading status.
- Reconciliation results.
- Total gross and net revenue.
- Pipeline completion or failure.
- Database resource release.

The log file is maintained at:

`logs/validation_transform.log`

The first log entry follows the standard execution timestamp format:

```text
2026-12-23 13:01:22,575 [INFO] validate_clean_transform.py started at 23/12/2026 13:01:22
```

## 11. Expected Output and Verification

The pipeline is expected to produce:

1. Successfully validated and transformed pharmaceutical order records.
2. A quarantine CSV containing invalid individual records.
3. Archived copies of successfully processed source files.
4. Rejected copies of invalid source files.
5. Loaded records in the PostgreSQL staging table.
6. An execution log containing processing details and reconciliation results.

### Database Verification Query

```sql
SELECT *
FROM public.stg_clean_pharmacy_orders;
```

### Record Count Verification

```sql
SELECT COUNT(*)
FROM public.stg_clean_pharmacy_orders;
```

### Revenue Verification

```sql
SELECT
    SUM(gross_sales_usd) AS total_gross_revenue,
    SUM(net_sales_usd) AS total_net_revenue
FROM public.stg_clean_pharmacy_orders;
```

## 12. Error Handling

The pipeline incorporates exception handling to identify and report execution failures.

Potential errors include:

- Missing configuration files.
- PostgreSQL connection failures.
- Unreadable CSV files.
- Missing required column headers.
- Invalid numeric values.
- Invalid order dates.
- Database insertion failures.
- File movement failures.

Errors are captured in the execution log to support troubleshooting.

## 13. Data Integrity and Security

The following practices are followed:

- Database credentials are maintained outside the main Python script.
- Configuration files containing sensitive credentials are excluded from Git.
- Source files are retained through archive and rejection directories.
- Invalid records are separated instead of being silently included in the final dataset.
- Database loading uses transaction management.
- Reconciliation checks are performed to maintain record-level accountability.

## 14. Learning Outcomes

Through this task, the following concepts were implemented and practised:

- CSV file handling using Pandas.
- Source file validation.
- Data cleansing and standardization.
- Duplicate identification and removal.
- Business rule validation.
- Invalid record quarantine.
- Date and numeric data type conversion.
- Pharmaceutical sales calculations.
- PostgreSQL database connectivity.
- Bulk data insertion using SQLAlchemy and Pandas.
- File management and archiving.
- Python logging and exception handling.
- Record reconciliation and data integrity verification.

## 15. Conclusion

This project demonstrates the implementation of a structured pharmaceutical data validation and transformation pipeline using Python and PostgreSQL.

By combining source file validation, data cleansing, business rule enforcement, quarantine management, sales calculations and database integration, the pipeline provides a systematic approach to preparing pharmaceutical order data for downstream analytics.

The implementation also highlights the importance of data quality, traceability, error handling and reconciliation in life sciences data processing workflows.

---

**Project:** Batch 16 – Python Task 7  
**Created By:** Nithya Malliga. V  
**Domain:** Life Sciences / Pharmaceutical Data Analytics