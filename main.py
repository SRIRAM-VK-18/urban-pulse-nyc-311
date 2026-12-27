import os
from dotenv import load_dotenv
from pathlib import Path

#database creation
import mysql.connector
import pandas as pd
import numpy as np

load_dotenv()

# MySQL connection functions

def get_server_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        ssl_ca=str(Path(__file__).resolve().parent / "certificates" / "ca.pem"),
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )
    


# Connect to MySQL Server
conn = get_server_connection()


# Create cursor
cur = conn.cursor()

# Create database
cur.execute("CREATE DATABASE IF NOT EXISTS urbanpulse_nyc")

print("Database created successfully!")

# Close connection
cur.close()
conn.close()



# Connect to MySQL Database
conn = get_connection()

cur = conn.cursor()

# Create table
create_table = """
CREATE TABLE IF NOT EXISTS nyc_311_complaints (
    unique_key VARCHAR(20) PRIMARY KEY,
    created_date DATETIME NOT NULL,
    closed_date DATETIME NULL,
    agency VARCHAR(50),
    complaint_type VARCHAR(255),
    descriptor VARCHAR(255),
    borough VARCHAR(50),
    status VARCHAR(50),
    latitude DECIMAL(10,7),
    longitude DECIMAL(10,7)
)
"""

cur.execute(create_table)

print("Table created successfully!")

cur.close()
conn.close()



# Read the cleaned CSV file
df = pd.read_csv("dataset/nyc311_cleaned_sample.csv")

# Display dataset information
print("Dataset Shape:", df.shape)

print("\nFirst 5 Records:")
print(df.head())

print("\nColumn Names:")
print(df.columns)

print("\nData Types:")
print(df.dtypes)


# Convert date columns into datetime format
df["created_date"] = pd.to_datetime(df["created_date"])

df["closed_date"] = pd.to_datetime(df["closed_date"])

print("\nData Types:")
print(df.dtypes)


# Convert unique_key into string
df["unique_key"] = df["unique_key"].astype(str)

print("\nUpdated Data Types:")
print(df.dtypes)


# Replace missing values with None
df = df.astype(object).where(pd.notna(df), None)

print("Dataset prepared for MySQL insertion!")

print(df.head())



# Connect to MySQL database
conn = get_connection()

if conn.is_connected():
    print("Successfully connected to MySQL database!")

conn.close()


#insert the first record into the table
'''
# Connect to MySQL database
conn = get_connection()

cur = conn.cursor()

# SQL insert query
insert_query = """
INSERT INTO nyc_311_complaints
(unique_key, created_date, closed_date, agency,
 complaint_type, descriptor, borough, status,
 latitude, longitude)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# Select the first record
record = tuple(df.iloc[0])

# Insert record
cur.execute(insert_query, record)

# Save changes
conn.commit()

print("One test record inserted successfully!")

cur.close()
conn.close()
'''


#insert all records into the table
# Connect to MySQL database
conn = get_connection()

cur = conn.cursor()

# SQL insert query
insert_query = """
INSERT IGNORE INTO nyc_311_complaints
(unique_key, created_date, closed_date, agency,
 complaint_type, descriptor, borough, status,
 latitude, longitude)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# Select remaining 99,999 records
records = [
    tuple(row)
    for row in df.iloc[1:].itertuples(index=False, name=None)
]

# Insert records in batches
batch_size = 1000

for i in range(0, len(records), batch_size):

    batch = records[i:i + batch_size]

    cur.executemany(insert_query, batch)

    conn.commit()

    print(f"Inserted {min(i + batch_size, len(records))} records")

print("Data insertion completed successfully!")

cur.close()
conn.close()



#check the records inserted into the table
# Connect to MySQL database
conn = get_connection()

cur = conn.cursor()

# Count total records
cur.execute("SELECT COUNT(*) FROM nyc_311_complaints")

result = cur.fetchone()

print("Total records stored in MySQL:", result[0])

cur.close()
conn.close()



# 1st task
#check the total complaints in the table
import mysql.connector

conn = get_connection()

cur = conn.cursor()

# SQL query
cur.execute("""
    SELECT COUNT(*)
    FROM nyc_311_complaints
""")

result = cur.fetchone()

print("Total Complaints:", result[0])

cur.close()
conn.close()


#2nd task
#Top 10 complaint categories
# Connect to MySQL database
conn = get_connection()

cur = conn.cursor()

# SQL query: Top 10 complaint categories
query = """
SELECT complaint_type, COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY complaint_type
ORDER BY total_complaints DESC
LIMIT 10
"""

cur.execute(query)

results = cur.fetchall()

print("Top 10 Complaint Categories:")

for row in results:
    print(row)

cur.close()
conn.close()



# Verify complaint category counts
conn = get_connection()

cur = conn.cursor()

cur.execute("""
SELECT complaint_type, COUNT(*)
FROM nyc_311_complaints
WHERE complaint_type IN (
    'HEAT/HOT WATER',
    'UNSANITARY CONDITION',
    'PLUMBING'
)
GROUP BY complaint_type
""")

results = cur.fetchall()

print("\nVerified Complaint Category Counts:")

for row in results:
    print(row)

cur.close()
conn.close()


#3rd task
# Investigation 3: Agency Workload Distribution

conn = get_connection()

cur = conn.cursor()

query = """
SELECT agency, COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY agency
ORDER BY total_complaints DESC
"""

cur.execute(query)

results = cur.fetchall()

print("\nAgency Workload Distribution:")

for row in results:
    print(row)

cur.close()
conn.close()



#4th task
# Investigation 4: Request Volume by Borough
conn = get_connection()

cur = conn.cursor()

query = """
SELECT borough, COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY borough
ORDER BY total_complaints DESC
"""

cur.execute(query)

results = cur.fetchall()

print("\nRequest Volume by Borough:")

for row in results:
    print(row)

cur.close()
conn.close()





#5th task
# Investigation 5: Monthly Request Trend

conn = get_connection()

cur = conn.cursor()

query = """
SELECT
    YEAR(created_date) AS complaint_year,
    MONTH(created_date) AS complaint_month,
    COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY
    YEAR(created_date),
    MONTH(created_date)
ORDER BY
    complaint_year,
    complaint_month
"""

cur.execute(query)

results = cur.fetchall()

print("\nMonthly Complaint Trend:")

for row in results:
    print(row)

cur.close()
conn.close()



#6th task
# Investigation 6: Demand by Weekday and Hour

conn = get_connection()

cur = conn.cursor()

# 1. Complaint volume by weekday
# 1. Complaint volume by weekday

weekday_query = """
SELECT
    DAYNAME(created_date) AS complaint_weekday,
    COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY
    DAYOFWEEK(created_date),
    DAYNAME(created_date)
ORDER BY
    DAYOFWEEK(created_date)
"""

cur.execute(weekday_query)
weekday_results = cur.fetchall()

print("\nComplaint Volume by Weekday:")
for row in weekday_results:
    print(row)


# 2. Complaint volume by hour
hour_query = """
SELECT
    HOUR(created_date) AS complaint_hour,
    COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY HOUR(created_date)
ORDER BY complaint_hour
"""

cur.execute(hour_query)
hour_results = cur.fetchall()

print("\nComplaint Volume by Hour:")
for row in hour_results:
    print(row)


cur.close()
conn.close()



#7th task
# Investigation 7: Recorded Request Status Distribution

conn = get_connection()

cur = conn.cursor()

query = """
SELECT
    status,
    COUNT(*) AS total_complaints
FROM nyc_311_complaints
GROUP BY status
ORDER BY total_complaints DESC
"""

cur.execute(query)

results = cur.fetchall()

print("\nRequest Status Distribution:")

for row in results:
    print(row)

cur.close()
conn.close()



#8th task
# Investigation 8: Resolution Duration Statistics

conn = get_connection()

cur = conn.cursor()

query = """
WITH resolution_times AS (
    SELECT
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
),
ranked_times AS (
    SELECT
        resolution_hours,
        ROW_NUMBER() OVER (ORDER BY resolution_hours) AS row_num,
        COUNT(*) OVER () AS total_rows
    FROM resolution_times
)
SELECT
    COUNT(*) AS total_valid_closed_complaints,
    MIN(resolution_hours) AS minimum_hours,
    MAX(resolution_hours) AS maximum_hours,
    AVG(resolution_hours) AS average_hours,
    AVG(
        CASE
            WHEN row_num IN (
                FLOOR((total_rows + 1) / 2),
                FLOOR((total_rows + 2) / 2)
            )
            THEN resolution_hours
        END
    ) AS median_hours
FROM ranked_times
"""

cur.execute(query)

result = cur.fetchone()

print("\nResolution Duration Statistics:")
print("Total Valid Closed Complaints:", result[0])
print("Minimum Resolution Time (Hours):", result[1])
print("Maximum Resolution Time (Hours):", result[2])
print("Average Resolution Time (Hours):", result[3])
print("Median Resolution Time (Hours):", result[4])

cur.close()
conn.close()



#9th task
# Investigation 9: Median Resolution Duration by Complaint Category

conn = get_connection()

cur = conn.cursor()

query = """
WITH resolution_times AS (
    SELECT
        complaint_type,
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
),
ranked_times AS (
    SELECT
        complaint_type,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY complaint_type
            ORDER BY resolution_hours
        ) AS row_num,
        COUNT(*) OVER (
            PARTITION BY complaint_type
        ) AS total_rows
    FROM resolution_times
)
SELECT
    complaint_type,
    COUNT(*) AS valid_complaints,
    AVG(
        CASE
            WHEN row_num IN (
                FLOOR((total_rows + 1) / 2),
                FLOOR((total_rows + 2) / 2)
            )
            THEN resolution_hours
        END
    ) AS median_resolution_hours
FROM ranked_times
GROUP BY complaint_type
ORDER BY median_resolution_hours DESC
LIMIT 10
"""

cur.execute(query)

results = cur.fetchall()

print("\nTop 10 Complaint Categories by Median Resolution Duration:")

for row in results:
    print(row)

cur.close()
conn.close()





#10th task
# Investigation 10: Median Resolution Duration by Agency

conn = get_connection()

cur = conn.cursor()

query = """
WITH resolution_times AS (
    SELECT
        agency,
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
),
ranked_times AS (
    SELECT
        agency,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY agency
            ORDER BY resolution_hours
        ) AS row_num,
        COUNT(*) OVER (
            PARTITION BY agency
        ) AS total_rows
    FROM resolution_times
)
SELECT
    agency,
    COUNT(*) AS valid_complaints,
    AVG(
        CASE
            WHEN row_num IN (
                FLOOR((total_rows + 1) / 2),
                FLOOR((total_rows + 2) / 2)
            )
            THEN resolution_hours
        END
    ) AS median_resolution_hours
FROM ranked_times
GROUP BY agency
ORDER BY median_resolution_hours DESC
"""

cur.execute(query)

results = cur.fetchall()

print("\nMedian Resolution Duration by Agency:")

for row in results:
    print(row)

cur.close()
conn.close()




#11th task
# Investigation 11: (Interquartile Range)IQR-Based Outlier Investigation

conn = get_connection()

cur = conn.cursor()

query = """
WITH resolution_times AS (
    SELECT
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
),
ranked_times AS (
    SELECT
        resolution_hours,
        ROW_NUMBER() OVER (
            ORDER BY resolution_hours
        ) AS row_num,
        COUNT(*) OVER () AS total_rows
    FROM resolution_times
),
quartiles AS (
    SELECT
        AVG(
            CASE
                WHEN row_num IN (
                    FLOOR((total_rows + 1) * 0.25),
                    FLOOR((total_rows + 1) * 0.25) + 1
                )
                THEN resolution_hours
            END
        ) AS q1,

        AVG(
            CASE
                WHEN row_num IN (
                    FLOOR((total_rows + 1) * 0.75),
                    FLOOR((total_rows + 1) * 0.75) + 1
                )
                THEN resolution_hours
            END
        ) AS q3
    FROM ranked_times
)
SELECT
    q1,
    q3,
    q3 - q1 AS iqr,
    q1 - 1.5 * (q3 - q1) AS lower_limit,
    q3 + 1.5 * (q3 - q1) AS upper_limit
FROM quartiles
"""

cur.execute(query)

result = cur.fetchone()

q1 = float(result[0])
q3 = float(result[1])
iqr = float(result[2])
lower_limit = float(result[3])
upper_limit = float(result[4])

outlier_query = """
WITH resolution_times AS (
    SELECT
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
)
SELECT COUNT(*)
FROM resolution_times
WHERE resolution_hours < %s
   OR resolution_hours > %s
"""

cur.execute(outlier_query, (lower_limit, upper_limit))

outlier_count = cur.fetchone()[0]

print("\nIQR-Based Outlier Investigation")
print("Q1:", q1)
print("Q3:", q3)
print("IQR:", iqr)
print("Lower Limit:", lower_limit)
print("Upper Limit:", upper_limit)
print("Number of Outliers:", outlier_count)

cur.close()
conn.close()




#12th task
# Investigation 12: Resolution-Time Skewness and Distribution

conn = get_connection()

cur = conn.cursor()

query = """
WITH resolution_times AS (
    SELECT
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
),
statistics AS (
    SELECT
        COUNT(*) AS total_records,
        AVG(resolution_hours) AS mean_hours,
        STDDEV_POP(resolution_hours) AS std_hours,
        MIN(resolution_hours) AS min_hours,
        MAX(resolution_hours) AS max_hours
    FROM resolution_times
),
skewness_calc AS (
    SELECT
        AVG(
            POW(
                (r.resolution_hours - s.mean_hours) / s.std_hours,
                3
            )
        ) AS skewness
    FROM resolution_times r
    CROSS JOIN statistics s
)
SELECT
    s.total_records,
    s.mean_hours,
    s.std_hours,
    s.min_hours,
    s.max_hours,
    k.skewness
FROM statistics s
CROSS JOIN skewness_calc k
"""

cur.execute(query)

result = cur.fetchone()

print("\nResolution-Time Skewness and Distribution")
print("Total Valid Records:", result[0])
print("Mean Resolution Time (Hours):", result[1])
print("Standard Deviation:", result[2])
print("Minimum Resolution Time:", result[3])
print("Maximum Resolution Time:", result[4])
print("Skewness:", result[5])

cur.close()
conn.close()




#13th task
# Investigation 13: Geographic Complaint Concentration

conn = get_connection()

cur = conn.cursor()

query = """
SELECT
    borough,
    ROUND(latitude, 3) AS latitude_grid,
    ROUND(longitude, 3) AS longitude_grid,
    COUNT(*) AS total_complaints
FROM nyc_311_complaints
WHERE
    latitude IS NOT NULL
    AND longitude IS NOT NULL
GROUP BY
    borough,
    ROUND(latitude, 3),
    ROUND(longitude, 3)
ORDER BY
    total_complaints DESC
LIMIT 10
"""

cur.execute(query)

results = cur.fetchall()

print("Top 10 Geographic Complaint Concentrations:")

for row in results:
    print(row)

cur.close()
conn.close()



#14th task
# Investigation 14: Recorded Closure-Rate Comparison by Borough

conn = get_connection()

cur = conn.cursor()

query = """
SELECT
    borough,
    COUNT(*) AS total_complaints,
    SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END)
        AS closed_complaints,
    ROUND(
        SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*),
        2
    ) AS closure_rate_percentage
FROM nyc_311_complaints
GROUP BY borough
ORDER BY closure_rate_percentage DESC
"""

cur.execute(query)

results = cur.fetchall()

print("Recorded Closure Rate by Borough:")

for row in results:
    print(row)

cur.close()
conn.close()


#15th task
# Investigation 15: High Volume and Long Resolution Time

conn = get_connection()

cur = conn.cursor()

query = """
WITH resolution_times AS (
    SELECT
        complaint_type,
        TIMESTAMPDIFF(SECOND, created_date, closed_date) / 3600.0
            AS resolution_hours
    FROM nyc_311_complaints
    WHERE
        closed_date IS NOT NULL
        AND closed_date >= created_date
),
ranked_times AS (
    SELECT
        complaint_type,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY complaint_type
            ORDER BY resolution_hours
        ) AS row_num,
        COUNT(*) OVER (
            PARTITION BY complaint_type
        ) AS total_rows
    FROM resolution_times
),
median_times AS (
    SELECT
        complaint_type,
        COUNT(*) AS valid_closed_complaints,
        AVG(
            CASE
                WHEN row_num IN (
                    FLOOR((total_rows + 1) / 2),
                    FLOOR((total_rows + 2) / 2)
                )
                THEN resolution_hours
            END
        ) AS median_resolution_hours
    FROM ranked_times
    GROUP BY complaint_type
),
complaint_counts AS (
    SELECT
        complaint_type,
        COUNT(*) AS total_complaints
    FROM nyc_311_complaints
    GROUP BY complaint_type
)
SELECT
    c.complaint_type,
    c.total_complaints,
    m.valid_closed_complaints,
    ROUND(m.median_resolution_hours, 2)
        AS median_resolution_hours
FROM complaint_counts c
JOIN median_times m
    ON c.complaint_type = m.complaint_type
ORDER BY c.total_complaints DESC
LIMIT 15
"""

cur.execute(query)

results = cur.fetchall()

print("High Volume Complaint Categories with Resolution Time:")

for row in results:
    print(row)

cur.close()
conn.close()