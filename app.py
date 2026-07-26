import streamlit as st
from urllib.parse import urlparse, parse_qs
import requests
import pandas as pd
import plotly.express as px


def parse_report_url(report_url):
    """
    Extract the information required to fetch a Shifu report.
    """

    parsed_url = urlparse(report_url)

    # Extract report ID from URL path
    path_parts = parsed_url.path.strip("/").split("/")

    if not path_parts:
        raise ValueError("Invalid reporting URL")

    report_id = path_parts[-1]

    # Extract URL parameters
    query_params = parse_qs(parsed_url.query)

    exp_date = query_params.get("expDate", [None])[0]
    verify_token = query_params.get("verifyToken", [None])[0]
    business_account_id = query_params.get(
        "business_account_id", [None]
    )[0]
    country_group_id = query_params.get(
        "country_group_id", [None]
    )[0]

    # Validate required values
    required_values = {
        "Report ID": report_id,
        "Expiry Date": exp_date,
        "Verify Token": verify_token,
        "Business Account ID": business_account_id,
        "Country Group ID": country_group_id,
    }

    missing = [
        name
        for name, value in required_values.items()
        if not value
    ]

    if missing:
        raise ValueError(
            "Missing required information: "
            + ", ".join(missing)
        )

    return {
        "report_id": report_id,
        "exp_date": exp_date,
        "verify_token": verify_token,
        "business_account_id": business_account_id,
        "country_group_id": country_group_id,
    }

def fetch_report_data(report_info):

    report_id = report_info["report_id"]

    api_url = (
        f"https://ads-api.hotstar.com/"
        f"api/v2/ads-report/{report_id}/preview"
    )

    params = {
        "verifyToken": report_info["verify_token"],
        "expDate": report_info["exp_date"],
        "business_account_id": report_info["business_account_id"],
        "country_group_id": report_info["country_group_id"],
    }

    response = requests.get(
        api_url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


# -----------------------
# Streamlit UI
# -----------------------

st.set_page_config(
    page_title="Campaign Impression Tracker",
    page_icon="📊",
    layout="wide"
)

# ==================================================
# Custom Dashboard Styling
# ==================================================

st.markdown("""
<style>

/* Main page spacing */
.main > div {
    padding-top: 2rem;
}

/* Metric Cards */
div[data-testid="stMetric"] {
    background-color: #ffffff;
    border: 1px solid #E5E7EB;
    padding: 18px;
    border-radius: 14px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}

/* Metric label */
div[data-testid="stMetricLabel"] {
    font-weight: 600;
    color: #6B7280;
}

/* Metric value */
div[data-testid="stMetricValue"] {
    font-size: 30px;
    color: #111827;
}

/* Subheaders */
h2 {
    color: #1F2937;
    padding-top: 10px;
}

/* Button */
.stButton > button {
    border-radius: 10px;
    font-weight: bold;
    height: 3rem;
}

/* Divider */
hr {
    margin-top: 25px;
    margin-bottom: 25px;
}

</style>
""", unsafe_allow_html=True)

# Store campaign data so it remains available
# when the user changes dropdowns or filters
if "campaign_df" not in st.session_state:
    st.session_state.campaign_df = None

# ==================================================
# Dashboard Header
# ==================================================

st.title("📊 Campaign Delivery Dashboard")

st.caption(
    "Analyze campaign delivery and performance using "
    "Hotstar Reporting links."
)

st.divider()

# ==================================================
# Report Input
# ==================================================

st.subheader("🔗 Report Input")

report_url = st.text_input(
    "Reporting Link",
    placeholder="Paste your reporting URL here..."
)

analyze = st.button(
    "📊 Load Dashboard",
    type="primary",
    use_container_width=True
)

if analyze:

    if not report_url:

        st.warning("Please paste a reporting link.")

    else:

        try:

            # Step 1: Parse the pasted reporting URL
            report_info = parse_report_url(report_url)

            # Step 2: Fetch live data from the report API
            with st.spinner("Fetching campaign data..."):
                report_data = fetch_report_data(report_info)

            # Step 3: Extract records from JSON
            records = (
                report_data
                .get("data", {})
                .get("getReportPreview", {})
                .get("records", [])
            )

            # Step 4: Check whether data exists
            if not records:

                st.warning(
                    "The report loaded successfully, "
                    "but no campaign records were found."
                )

            else:

                st.success(
                    f"Report loaded successfully! "
                    f"{len(records)} records found."
                )

                # Step 5: Convert JSON records into a DataFrame
                # Convert API records to DataFrame
            df = pd.DataFrame(records)

            # Keep only useful columns
            display_columns = [
                "cd",
                "adset_name",
                "ad_name",
                "impressions",
                "clicks",
                "ctr",
                "q25",
                "q50",
                "q75",
                "q100"
            ]

            df = df[display_columns]

            # Rename columns for better readability
            df = df.rename(columns={
            "cd": "Date",
            "adset_name": "Adset Name",
            "ad_name": "Ad Name",
            "impressions": "Impressions",
            "clicks": "Clicks",
            "ctr": "CTR",
            "q25": "Q25",
            "q50": "Q50",
            "q75": "Q75",
            "q100": "Q100"
        })

            df["Date"] = pd.to_datetime(
                df["Date"],
                errors="coerce"
            )

            # Convert Date column once
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

            # Save cleaned campaign data permanently for this session
            st.session_state.campaign_df = df

           # Get all unique Adset Names
            adsets = sorted(
                df["Adset Name"]
                .dropna()
                .unique()
                .tolist()
            )

            selected_adset = st.selectbox(
                "Select Adset / Line Item",
                ["All Adsets"] + adsets,
                key="adset_lineitem_selector"
            )

        except requests.exceptions.RequestException as e:

            st.error(
                f"Could not fetch report data: {e}"
            )

        except Exception as e:

            st.error(
                f"Unable to process the report: {e}"
            )

# ---------------------------------
# Campaign Dashboard
# ---------------------------------

if st.session_state.campaign_df is not None:

# ==================================================
# Campaign Analytics
# ==================================================

    st.divider()

    st.header("📈 Campaign Analytics")

    st.caption(
        "Live performance metrics and delivery trends "
        "for the selected campaign."
    )

    # Load saved campaign data
    df = st.session_state.campaign_df

    # Get unique Adsets automatically
    adsets = sorted(
        df["Adset Name"]
        .dropna()
        .unique()
        .tolist()
    )

    # Adset dropdown
    st.subheader("🎛️ Filters")

    filter_col1, filter_col2 = st.columns(2)

    selected_adset = st.selectbox(
        "Select Adset / Line Item",
        ["All Adsets"] + adsets,
    )

    with filter_col2:

        selected_metric = st.selectbox(
            "Select Metric",
            [
                "Impressions",
                "Clicks",
                "CTR",
                "Q25",
                "Q50",
                "Q75",
                "Q100"
            ]
        )

    # Filter selected Adset
    if selected_adset == "All Adsets":
        filtered_df = df.copy()
    else:
        filtered_df = df[
            df["Adset Name"] == selected_adset
        ].copy()


    # ==================================================
    # Campaign Summary
    # ==================================================

    st.subheader("📋 Campaign Summary")
    summary1, summary2, summary3, summary4 = st.columns(4)

    with summary1:
        st.metric("Adsets", df["Adset Name"].nunique())

    with summary2:
        st.metric("Creatives", df["Ad Name"].nunique())

    with summary3:
        # Convert Date column to datetime
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

        days = (df["Date"].max() - df["Date"].min()).days + 1
        st.metric("Report Days", days)

    with summary4:
        st.metric("Metric", selected_metric)

    # Convert Impressions into numbers
    numeric_columns = [
        "Impressions",
        "Clicks",
        "CTR",
        "Q25",
        "Q50",
        "Q75",
        "Q100"
    ]

    for column in numeric_columns:

        if column in filtered_df.columns:

            filtered_df[column] = pd.to_numeric(
                filtered_df[column],
                errors="coerce"
            )

    # Aggregate impressions by date
    if selected_metric == "CTR":

        daily_data = (
            filtered_df
            .groupby(
                "Date",
                as_index=False
            )[selected_metric]
            .mean()
            .sort_values("Date")
        )

    else:

        daily_data = (
            filtered_df
            .groupby(
                "Date",
                as_index=False
            )[selected_metric]
            .sum()
            .sort_values("Date")
        )

    # ---------------------------------
    # Day-over-Day Change
    # ---------------------------------

    daily_data["Previous Day"] = daily_data[selected_metric].shift(1)

    daily_data["Change %"] = (
        (
            daily_data[selected_metric]
            - daily_data["Previous Day"]
        )
        /
        daily_data["Previous Day"]
    ) * 100

    # Campaign Health
    def get_status(change):

        if pd.isna(change):
            return "—"

        if change <= -20:
            return "🔴 Critical"

        elif change <= -10:
            return "🟠 Drop"

        elif change >= 20:
            return "🚀 Spike"

        elif change >= 10:
            return "🟢 Growth"

        else:
            return "➡ Stable"


    daily_data["Status"] = (
        daily_data["Change %"]
        .apply(get_status)
    )

    # Mark latest day as partial
    if len(daily_data) > 0:

        daily_data.loc[
            daily_data.index[-1],
            "Status"
        ] = "🟡 Partial Day"

    # Calculate summary metrics
    if selected_metric == "CTR":

        total_value = daily_data[selected_metric].mean()

    else:

        total_value = daily_data[selected_metric].sum()


    average_value = daily_data[selected_metric].mean()

    latest_value = daily_data.iloc[-1][selected_metric]

    latest_date = daily_data.iloc[-1]["Date"]

    latest_date = (
        daily_data.iloc[-1]["Date"]
        if not daily_data.empty
        else None
    )

    # ==================================================
    # Performance Summary
    # ==================================================

    st.subheader("📈 Performance Summary")

    col1, col2, col3 = st.columns(3)

    with col1:

        if selected_metric == "CTR":

            st.metric(
                "Average CTR",
                f"{total_value:.2f}%"
            )

        else:

            st.metric(
                f"Total {selected_metric}",
                f"{total_value:,.0f}"
            )


    with col2:

        if selected_metric == "CTR":

            st.metric(
                "Average / Day",
                f"{average_value:.2f}%"
            )

        else:

            st.metric(
                "Average / Day",
                f"{average_value:,.0f}"
            )


    with col3:

        if selected_metric == "CTR":

            latest_display = f"{latest_value:.2f}%"

        else:

            latest_display = f"{latest_value:,.0f}"

        st.metric(
        f"Latest ({latest_date.strftime('%d %b')})",
        latest_display,
        help="Latest reporting day may be partial because the report refreshes hourly."
    )

    # Display line chart
    st.subheader(f"📊 Daily {selected_metric} Trend")

    fig = px.line(
        daily_data,
        x="Date",
        y=selected_metric,
        markers=True
    )

    fig.update_layout(
        xaxis_title="Date",
        yaxis_title=selected_metric,
        hovermode="x unified"
    )

    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Impressions",
        hovermode="x unified"
    )

    if selected_metric == "CTR":

        hover_template = (
            "<b>Date:</b> %{x|%d %b %Y}<br>"
            "<b>CTR:</b> %{y:.2f}%"
            "<extra></extra>"
        )

    else:

        hover_template = (
            "<b>Date:</b> %{x|%d %b %Y}<br>"
            f"<b>{selected_metric}:</b> "
            "%{y:,.0f}"
            "<extra></extra>"
        )

    fig.update_traces(
        hovertemplate=hover_template
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )    

    st.subheader("📑 Daily Report")

    daily_display = daily_data[
        [
            "Date",
            selected_metric,
            "Change %",
            "Status"
        ]
    ].copy()

    daily_display["Date"] = (
        daily_display["Date"]
        .dt.strftime("%d %b %Y")
    )

    if selected_metric != "CTR":

        daily_display[selected_metric] = (
            daily_display[selected_metric]
            .fillna(0)
            .astype(int)
            .map(lambda x: f"{x:,}")
        )

    # Format numbers
    daily_display["Change %"] = (
        daily_display["Change %"]
        .fillna(0)
        .map(lambda x: f"{x:.1f}%")
    )

    st.table(daily_display)

    # Download Daily Report
    csv = daily_data.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 Download Daily Report (CSV)",
        data=csv,
        file_name=f"{selected_adset}_{selected_metric}_daily_report.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.subheader("💡 Campaign Insights")
    
    highest_day = daily_data.loc[
        daily_data[selected_metric].idxmax()
    ]

    lowest_day = daily_data.loc[
        daily_data[selected_metric].idxmin()
    ]

    st.info(
        f"""
    📊 **Insights**

    • Highest Delivery: **{highest_day['Date'].strftime('%d %b')}**
    ({highest_day[selected_metric]:,.0f})

    • Lowest Delivery: **{lowest_day['Date'].strftime('%d %b')}**
    ({lowest_day[selected_metric]:,.0f})
    """
    )

    st.divider()

    st.caption(
        "Campaign Delivery Dashboard | Version 1.0 | Built by Harshit Pandey"
    )