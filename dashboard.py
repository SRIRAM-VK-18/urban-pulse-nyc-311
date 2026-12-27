import os
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
import pandas as pd
import mysql.connector
import plotly.express as px
import matplotlib.pyplot as plt

load_dotenv()

# Page configuration
st.set_page_config(
    page_title="URBAN PULSE - NYC 311",
    page_icon="🏙️",
    layout="wide"
)


# Sidebar Navigation

st.sidebar.title("🏙️ URBAN PULSE")

st.sidebar.markdown("---")

st.sidebar.info(
    "Citizen Complaint Intelligence & Resolution Analytics"
)

st.sidebar.markdown("### Dashboard Sections")

st.sidebar.markdown("""
- Complaint Overview
- Resolution Time Analysis
- Geographic Analysis
- Performance Analysis
- Key Findings
""")



st.sidebar.markdown("---")

st.sidebar.markdown("### 📁 Dataset Information")

st.sidebar.write("**Source:** NYC Open Data")
st.sidebar.write("**Dataset:** NYC 311 Service Requests")
st.sidebar.write("**Total Records:** 100,000")
st.sidebar.write("**Columns:** 10")
st.sidebar.write("**Database:** MySQL")


st.sidebar.markdown("---")

if st.sidebar.button("🔄 Refresh Dashboard"):
    st.cache_data.clear()
    st.rerun()


# Custom Dashboard Styling
st.markdown("""
    <style>
    .stApp {
        background-color: #F4F7FB;
    }

    h1, h2, h3 {
        color: #163A5F;
    }

    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE3EB;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }
    </style>
""", unsafe_allow_html=True)


# Dashboard title
st.title("🏙️ URBAN PULSE")
st.subheader("Citizen Complaint Intelligence & Resolution Analytics")

st.markdown("---")


# MySQL database connection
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


# Load data from MySQL into Pandas DataFrame

@st.cache_data(ttl=3600)
def load_data():

    conn = get_connection()
    cur = conn.cursor()

    query = "SELECT * FROM nyc_311_complaints"

    cur.execute(query)

    records = cur.fetchall()

    columns = [column[0] for column in cur.description]

    df = pd.DataFrame(records, columns=columns)

    cur.close()
    conn.close()

    # Convert date columns
    df["created_date"] = pd.to_datetime(df["created_date"])
    df["closed_date"] = pd.to_datetime(df["closed_date"])

    return df


# Main Dashboard

try:

    df = load_data()

    st.success("Successfully loaded data from MySQL!")

    st.metric("Total Records", f"{len(df):,}")

    st.subheader("Dataset Preview")

    st.dataframe(df.head(10))

    st.write("Dataset Shape:", df.shape)
    
    
    # Borough Filter

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📍 Filter by Borough")

    borough_options = sorted(df["borough"].dropna().unique())

    selected_boroughs = st.sidebar.multiselect(
        "Select Boroughs",
        options=borough_options,
        default=borough_options
    )

    df = df[df["borough"].isin(selected_boroughs)].copy()


    # Prepare valid resolution durations

    valid_resolution = df[
        (df["closed_date"].notna()) &
        (df["closed_date"] >= df["created_date"])
    ].copy()

    resolution_hours = (
        (valid_resolution["closed_date"] -
         valid_resolution["created_date"])
        .dt.total_seconds() / 3600
    )


    # KPI 1: Total Requests

    total_requests = df["unique_key"].nunique()


    # KPI 2: Recorded Closure

    closed_count = (df["status"] == "Closed").sum()

    closure_rate = (closed_count / len(df)) * 100


    # KPI 3: Open Requests

    open_requests = (df["status"] != "Closed").sum()


    # KPI 4: Median Resolution

    median_resolution = resolution_hours.median()


    # KPI 5: Over 72 Hours

    over_72_count = (resolution_hours > 72).sum()

    over_72_percentage = (
        (over_72_count / len(resolution_hours)) * 100
    )


    # Display KPI Cards

    st.markdown("---")

    st.subheader("📊 Key Performance Indicators")

    col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1, 1])

    with col1:

        st.metric(
            "Total Requests",
            f"{total_requests:,}"
        )

    with col2:

        st.metric(
            "Recorded Closure",
            f"{closure_rate:.2f}%"
        )

    with col3:

        st.metric(
            "Open Requests",
            f"{open_requests:,}"
        )

    with col4:

        st.metric(
            "Median Resolution",
            f"{median_resolution:.2f} hrs"
        )

    with col5:

        st.metric(
            "Over 72 Hours",
            f"{over_72_percentage:.2f}%"
        )
        
        
    
    
    st.markdown("---")
    st.header("📊 Complaint Overview")
        
    # Investigation 1: Total distinct request volume

    st.markdown("---")

    st.subheader("Total distinct request volume")

    total_complaints = df["unique_key"].nunique()

    fig1 = px.bar(
        x=["Total Complaints"],
        y=[total_complaints],
        text=[total_complaints],
        title="Total distinct request volume"
    )

    fig1.update_layout(
        xaxis_title="",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig1, use_container_width=True)

    st.write(
        f"Total distinct requests: **{total_complaints:,}**"
    )
    
    
    
    # Investigation 2: Top 10 complaint categories by count

    st.markdown("---")

    st.subheader("Top 10 complaint categories by count")

    top_categories = (
        df["complaint_type"]
        .value_counts()
        .head(10)
        .reset_index()
    )

    top_categories.columns = [
        "complaint_type",
        "total_complaints"
    ]

    fig2 = px.bar(
        top_categories,
        x="total_complaints",
        y="complaint_type",
        orientation="h",
        text="total_complaints",
        title="Top 10 complaint categories by count"
    )

    fig2.update_layout(
        xaxis_title="Number of Requests",
        yaxis_title="Complaint Category",
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig2, use_container_width=True)

    st.dataframe(top_categories)
    
    
    
    # Investigation 3: Agency workload distribution

    st.markdown("---")

    st.subheader("Agency workload distribution")

    agency_workload = (
        df["agency"]
        .value_counts()
        .reset_index()
    )

    agency_workload.columns = [
        "agency",
        "total_requests"
    ]

    fig3 = px.bar(
        agency_workload,
        x="total_requests",
        y="agency",
        orientation="h",
        text="total_requests",
        title="Agency workload distribution"
    )

    fig3.update_layout(
        xaxis_title="Number of Requests",
        yaxis_title="Agency",
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig3, use_container_width=True)

    st.dataframe(agency_workload)
    
    
    
    # Investigation 4: Request volume by borough

    st.markdown("---")

    st.subheader("Request volume by borough")

    borough_requests = (
        df["borough"]
        .value_counts()
        .reset_index()
    )

    borough_requests.columns = [
        "borough",
        "total_requests"
    ]

    fig4 = px.bar(
        borough_requests,
        x="borough",
        y="total_requests",
        text="total_requests",
        title="Request volume by borough"
    )

    fig4.update_layout(
        xaxis_title="Borough",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig4, use_container_width=True)

    st.dataframe(borough_requests)
    
    
    
    # Investigation 5: Monthly request trend

    st.markdown("---")

    st.subheader("Monthly request trend")

    monthly_requests = (
        df.groupby(df["created_date"].dt.to_period("M"))
        .size()
        .reset_index(name="total_requests")
    )

    monthly_requests["month"] = (
        monthly_requests["created_date"].astype(str)
    )

    fig5 = px.line(
        monthly_requests,
        x="month",
        y="total_requests",
        markers=True,
        text="total_requests",
        title="Monthly request trend"
    )

    fig5.update_layout(
        xaxis_title="Month",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig5, use_container_width=True)

    st.dataframe(monthly_requests[["month", "total_requests"]])

    st.info(
        "Note: Monthly request counts are nearly equal because the dataset "
        "was extracted using monthly quotas. They do not represent actual "
        "monthly NYC 311 demand."
    )
    
    
    
    # Investigation 6: Demand by weekday and hour

    st.markdown("---")

    st.subheader("Demand by weekday and hour")


    # Request volume by weekday

    weekday_requests = (
        df["created_date"]
        .dt.day_name()
        .value_counts()
        .reindex([
            "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday", "Sunday"
        ])
        .reset_index()
    )

    weekday_requests.columns = [
        "weekday",
        "total_requests"
    ]

    fig6a = px.bar(
        weekday_requests,
        x="weekday",
        y="total_requests",
        text="total_requests",
        title="Request volume by weekday"
    )

    fig6a.update_layout(
        xaxis_title="Weekday",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig6a, use_container_width=True)


    # Request volume by hour

    hourly_requests = (
        df["created_date"]
        .dt.hour
        .value_counts()
        .sort_index()
        .reset_index()
    )

    hourly_requests.columns = [
        "hour",
        "total_requests"
    ]

    fig6b = px.bar(
        hourly_requests,
        x="hour",
        y="total_requests",
        text="total_requests",
        title="Request volume by hour"
    )

    fig6b.update_layout(
        xaxis_title="Hour of Day (24-hour format)",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig6b, use_container_width=True)

    st.info(
        "Note: Weekday and hourly distributions may be biased because "
        "the dataset was extracted in newest-first order."
    )
    
    
    
    # Investigation 7: Distribution of recorded request statuses

    st.markdown("---")

    st.subheader("Distribution of recorded request statuses")

    status_distribution = (
        df["status"]
        .value_counts()
        .reset_index()
    )

    status_distribution.columns = [
        "status",
        "total_requests"
    ]

    fig7 = px.pie(
        status_distribution,
        names="status",
        values="total_requests",
        title="Distribution of recorded request statuses",
        hole=0.4
    )

    fig7.update_traces(
        textinfo="label+percent"
    )

    st.plotly_chart(fig7, use_container_width=True)

    st.dataframe(status_distribution)
    
    
    st.markdown("---")
    st.header("⏱️ Resolution Time Analysis")
    
    # Investigation 8: Descriptive statistics for valid resolution durations

    st.markdown("---")

    st.subheader("Descriptive statistics for valid resolution durations")

    resolution_stats = pd.DataFrame({
        "Statistic": [
            "Total Valid Records",
            "Minimum",
            "Maximum",
            "Mean",
            "Median",
            "Standard Deviation",
            "25th Percentile",
            "75th Percentile"
        ],

        "Resolution Hours": [
            resolution_hours.count(),
            resolution_hours.min(),
            resolution_hours.max(),
            resolution_hours.mean(),
            resolution_hours.median(),
            resolution_hours.std(),
            resolution_hours.quantile(0.25),
            resolution_hours.quantile(0.75)
        ]
    })

    st.dataframe(
        resolution_stats,
        use_container_width=True
    )
    
    
    
    # Investigation 9: Median resolution duration by complaint category

    st.markdown("---")

    st.subheader("Median resolution duration by complaint category")

    category_resolution = valid_resolution[
        ["complaint_type"]
    ].copy()

    category_resolution["resolution_hours"] = resolution_hours

    category_median = (
        category_resolution
        .groupby("complaint_type")
        .agg(
            total_requests=("resolution_hours", "count"),
            median_resolution=("resolution_hours", "median")
        )
        .reset_index()
        .sort_values(
            by="median_resolution",
            ascending=False
        )
        .head(10)
    )

    fig9 = px.bar(
        category_median,
        x="median_resolution",
        y="complaint_type",
        orientation="h",
        text="median_resolution",
        title="Median resolution duration by complaint category"
    )

    fig9.update_layout(
        xaxis_title="Median Resolution (Hours)",
        yaxis_title="Complaint Category",
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig9, use_container_width=True)

    st.dataframe(category_median)
    
    
    
    # Investigation 10: Median resolution duration by agency

    st.markdown("---")

    st.subheader("Median resolution duration by agency")

    agency_resolution = valid_resolution[
        ["agency"]
    ].copy()

    agency_resolution["resolution_hours"] = resolution_hours

    agency_median = (
        agency_resolution
        .groupby("agency")
        .agg(
            total_requests=("resolution_hours", "count"),
            median_resolution=("resolution_hours", "median")
        )
        .reset_index()
        .sort_values(
            by="median_resolution",
            ascending=False
        )
    )

    fig10 = px.bar(
        agency_median,
        x="median_resolution",
        y="agency",
        orientation="h",
        text="median_resolution",
        title="Median resolution duration by agency"
    )

    fig10.update_layout(
        xaxis_title="Median Resolution (Hours)",
        yaxis_title="Agency",
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig10, use_container_width=True)

    st.dataframe(agency_median)
    
    
    
    # Investigation 11: IQR-based outlier investigation

    st.markdown("---")

    st.subheader("IQR-based outlier investigation")

    # Calculate quartiles

    Q1 = resolution_hours.quantile(0.25)

    Q3 = resolution_hours.quantile(0.75)

    IQR = Q3 - Q1

    # Calculate outlier limits

    lower_limit = Q1 - (1.5 * IQR)

    upper_limit = Q3 + (1.5 * IQR)

    # Identify outliers

    outliers = resolution_hours[
        (resolution_hours < lower_limit) |
        (resolution_hours > upper_limit)
    ]

    # Display statistics

    st.write(f"Q1: **{Q1:.2f} hours**")

    st.write(f"Q3: **{Q3:.2f} hours**")

    st.write(f"IQR: **{IQR:.2f} hours**")

    st.write(f"Lower Limit: **{lower_limit:.2f} hours**")

    st.write(f"Upper Limit: **{upper_limit:.2f} hours**")

    st.write(f"Number of Outliers: **{len(outliers):,}**")


    # Histogram

    fig11b = px.histogram(
        x=resolution_hours,
        nbins=50,
        title="Resolution Duration Distribution"
    )

    fig11b.update_layout(
        xaxis_title="Resolution Duration (Hours)",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig11b, use_container_width=True)
    
    
    
    # Investigation 12: Resolution-time skewness and distribution

    st.markdown("---")

    st.subheader("Resolution-time skewness and distribution")

    # Calculate statistics

    mean_resolution = resolution_hours.mean()

    median_resolution = resolution_hours.median()

    skewness = resolution_hours.skew()

    std_resolution = resolution_hours.std()

    # Display statistics

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Mean", f"{mean_resolution:.2f} hrs")

    col2.metric("Median", f"{median_resolution:.2f} hrs")

    col3.metric("Skewness", f"{skewness:.2f}")

    col4.metric("Standard Deviation", f"{std_resolution:.2f} hrs")

    # Histogram

    fig12 = px.histogram(
        x=resolution_hours,
        nbins=50,
        title="Resolution-time distribution"
    )

    fig12.update_layout(
        xaxis_title="Resolution Duration (Hours)",
        yaxis_title="Number of Requests"
    )

    st.plotly_chart(fig12, use_container_width=True)

    # Interpretation

    if skewness > 0:
        st.info("The resolution-time distribution is positively (right) skewed.")
    elif skewness < 0:
        st.info("The resolution-time distribution is negatively (left) skewed.")
    else:
        st.info("The resolution-time distribution is approximately symmetric.")
        
        
    st.markdown("---")
    st.header("📍 Geographic Analysis")
    
    # Investigation 13: Geographic complaint concentration

    st.markdown("---")

    st.subheader("Geographic complaint concentration using usable coordinates or borough summaries")

    # Prepare records with usable coordinates

    geo_data = df.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    geo_data["latitude"] = pd.to_numeric(
        geo_data["latitude"],
        errors="coerce"
    )

    geo_data["longitude"] = pd.to_numeric(
        geo_data["longitude"],
        errors="coerce"
    )

    geo_data = geo_data.dropna(
        subset=["latitude", "longitude"]
    )

    # Group nearby coordinates

    geo_data["latitude"] = geo_data["latitude"].round(3)

    geo_data["longitude"] = geo_data["longitude"].round(3)

    geo_concentration = (
        geo_data.groupby(
            ["borough", "latitude", "longitude"]
        )
        .size()
        .reset_index(name="total_requests")
        .sort_values(
            by="total_requests",
            ascending=False
        )
    )

    # Display geographic concentration

    fig13 = px.scatter(
        geo_concentration,
        x="longitude",
        y="latitude",
        size="total_requests",
        color="borough",
        hover_name="borough",
        hover_data=["total_requests"],
        title="Geographic complaint concentration"
    )

    fig13.update_layout(
        xaxis_title="Longitude",
        yaxis_title="Latitude"
    )

    st.plotly_chart(fig13, use_container_width=True)

    # Display top 10 locations

    st.write("Top 10 Geographic Complaint Concentrations")

    st.dataframe(
        geo_concentration.head(10),
        use_container_width=True
    )

    st.write(
        f"Total records with usable coordinates: **{len(geo_data):,}**"
    )
    
    
    st.markdown("---")
    st.header("	📈 Performance Analysis")
    
    # Investigation 14: Recorded closure-rate comparison

    st.markdown("---")

    st.subheader("Recorded closure-rate comparison")

    borough_closure = (
        df.groupby("borough")
        .agg(
            total_requests=("unique_key", "count"),
            closed_requests=(
                "status",
                lambda x: (x == "Closed").sum()
            )
        )
        .reset_index()
    )

    # Calculate closure percentage

    borough_closure["closure_rate"] = (
        borough_closure["closed_requests"] /
        borough_closure["total_requests"]
    ) * 100

    borough_closure = borough_closure.sort_values(
        by="closure_rate",
        ascending=False
    )

    # Create bar chart

    fig14 = px.bar(
        borough_closure,
        x="borough",
        y="closure_rate",
        text="closure_rate",
        title="Recorded closure-rate comparison"
    )

    fig14.update_traces(
        texttemplate="%{text:.2f}%"
    )

    fig14.update_layout(
        xaxis_title="Borough",
        yaxis_title="Recorded Closure Rate (%)"
    )

    st.plotly_chart(fig14, use_container_width=True)

    st.dataframe(borough_closure)
    
    
    
    # Investigation 15: Categories with both high request volume and long median resolution duration

    st.markdown("---")

    st.subheader("Categories with both high request volume and long median resolution duration")

    # Calculate total requests by complaint category

    category_volume = (
        df.groupby("complaint_type")
        .size()
        .reset_index(name="total_requests")
    )

    # Calculate median resolution duration

    category_resolution = valid_resolution[
        ["complaint_type"]
    ].copy()

    category_resolution["resolution_hours"] = resolution_hours

    category_median = (
        category_resolution
        .groupby("complaint_type")["resolution_hours"]
        .median()
        .reset_index(name="median_resolution")
    )

    # Combine request volume and resolution duration

    category_analysis = pd.merge(
        category_volume,
        category_median,
        on="complaint_type",
        how="inner"
    )

    # Select top 15 categories by request volume

    category_analysis = category_analysis.sort_values(
        by="total_requests",
        ascending=False
    ).head(15)

    # Create scatter plot

    fig15 = px.scatter(
        category_analysis,
        x="total_requests",
        y="median_resolution",
        size="total_requests",
        color="complaint_type",
        hover_name="complaint_type",
        title="Complaint Volume vs Median Resolution Duration"
    )

    fig15.update_layout(
        xaxis_title="Total Number of Requests",
        yaxis_title="Median Resolution Duration (Hours)"
    )

    st.plotly_chart(fig15, use_container_width=True)

    st.dataframe(category_analysis)
    
    
    
    # Key Findings

    st.markdown("---")
    st.header("🔍 Key Findings")

    st.markdown("""
                1. **Total Complaint Volume:** The dataset contains 100,000 distinct citizen complaints.

                2. **Top Complaint Category:** Illegal Parking is the most frequently recorded complaint, with 15,684 requests.

                3. **Agency Workload:** NYPD handles the highest number of recorded requests.

                4. **Geographic Distribution:** Brooklyn has the highest complaint volume among the boroughs.

                5. **Recorded Closure Rate:** 94.34% of requests have a recorded status of Closed.

                6. **Resolution Duration:** The median valid resolution duration is approximately 8.27 hours.

                7. **Long Resolution Times:** The resolution-time distribution is highly right-skewed, indicating some requests take considerably longer to close.

                8. **Geographic Concentration:** Certain rounded coordinate groups show higher complaint concentrations.
    """)

    st.info(
        "Note: This analysis uses a quota-based sample of 100,000 NYC 311 records. "
        "The findings describe this sample and should not be treated as representative "
        "of all NYC 311 activity."
    )
    
    
    # Project Footer

    st.markdown("---")

    st.markdown("""
        <div style="text-align: center; color: #64748B;">
            <h4>🏙️ URBAN PULSE</h4>
            <p>Citizen Complaint Intelligence & Resolution Analytics</p>
            <p>Data Source: NYC Open Data – 311 Service Requests</p>
            <p>Developed by GUVI HCL STUDENT</p>
        </div> """,
        unsafe_allow_html=True
    )



except Exception as e:

    st.error(f"Error loading data: {e}")