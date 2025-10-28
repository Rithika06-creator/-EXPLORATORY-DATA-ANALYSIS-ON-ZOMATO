# This is the fully corrected code for your 'app.py' file.
#
# To run this:
# 1. Open a terminal or command prompt
# 2. Install streamlit: pip install streamlit pandas plotly
# 3. Save this code as app.py
# 4. Run it: streamlit run app.py

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.io as pio
import zipfile
import io

# Set default template for Plotly
pio.templates.default = "plotly_white"

# Set page configuration
st.set_page_config(layout="wide", page_title="Zomato EDA Dashboard")

# --- DATA LOADING AND CLEANING (FULLY CORRECTED) ---
@st.cache_data
def load_data(uploaded_zip_file):
    try:
        # Open the uploaded zip file
        with zipfile.ZipFile(uploaded_zip_file, 'r') as z:
            
            # Find the CSV file inside
            csv_filename = None
            for f in z.namelist():
                if f.endswith('.csv'):
                    csv_filename = f
                    break
            
            if csv_filename:
                # Open and read the CSV from the zip
                with z.open(csv_filename) as f:
                    df = pd.read_csv(f, encoding='latin-1')
                
                # --- Start Cleaning (Using the correct column names) ---
                
                # 1. Rename the cost column
                # This is the exact name from your file
                df.rename(columns={
                    'approx_cost(for two people)': 'cost_for_two'
                    # 'service_type' is already named correctly
                }, inplace=True)
                
                # 2. Drop duplicates
                df.drop_duplicates(inplace=True)

                # 3. Drop NaNs using the new/correct column names
                df.dropna(subset=['name', 'rest_type', 'cuisines', 'cost_for_two'], inplace=True)
                
                # 4. Clean 'cost_for_two'
                def clean_cost(cost_str):
                    if isinstance(cost_str, str):
                        cost_str = cost_str.replace(',', '')
                        return float(cost_str)
                    return np.nan
                df['cost_for_two'] = df['cost_for_two'].apply(clean_cost)
                df.dropna(subset=['cost_for_two'], inplace=True)
                
                # 5. Clean 'rate'
                df['rate'] = df['rate'].apply(lambda x: str(x).split('/')[0])
                df['rate'] = pd.to_numeric(df['rate'], errors='coerce')
                df.dropna(subset=['rate'], inplace=True)
                # --- End Cleaning ---
                
                return df
            
            else:
                st.error("Error: No .csv file found inside the zip archive.")
                return None
                
    except zipfile.BadZipFile:
        st.error("Error: The uploaded file is not a valid zip file.")
        return None
    except Exception as e:
        st.error(f"An error occurred during data loading: {e}")
        return None

# --- MAIN APP ---
st.title("Exploratory Data Analysis (EDA) on Zomato Dataset")
st.write("This dashboard replicates the prototype from the FDSA project.")

# Add a file uploader for the ZIP file
uploaded_file = st.file_uploader("Upload your zomato.csv.zip file", type="zip")

if uploaded_file is not None:
    # Load the data
    df = load_data(uploaded_file)

    # Check if data loading was successful
    if df is not None:
        st.success("File unzipped and processed successfully!")

        # --- SIDEBAR FILTERS ---
        st.sidebar.header("Interactive Filters")

        all_locations = df['location'].unique()
        selected_locations = st.sidebar.multiselect("Filter by Location/City", all_locations, default=df['location'].value_counts().nlargest(5).index.tolist())

        all_cuisines = df['cuisines'].str.split(', ').explode().unique()
        selected_cuisines = st.sidebar.multiselect("Filter by Cuisine", all_cuisines, default=["North Indian", "Chinese"])

        # --- FILTERED DATAFRAME ---
        df_filtered = df.copy() # Start with a copy
        
        if selected_locations:
             df_filtered = df_filtered[df_filtered['location'].isin(selected_locations)]
        
        if selected_cuisines:
             # This filter finds rows containing *any* of the selected cuisines
             df_filtered = df_filtered[df_filtered['cuisines'].str.contains('|'.join(selected_cuisines), case=False, na=False)]

        st.sidebar.write(f"Showing {len(df_filtered)} restaurants based on filters.")

        # --- DASHBOARD VISUALS ---
        st.header("Dashboard Visualizations")

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top Cuisines in Selected Areas")
            if not df_filtered.empty:
                top_cuisines_filtered = df_filtered['cuisines'].value_counts().nlargest(10)
                fig_cuisines = px.pie(
                    top_cuisines_filtered, values=top_cuisines_filtered.values, names=top_cuisines_filtered.index, title='Top 10 Cuisines'
                )
                st.plotly_chart(fig_cuisines, use_container_width=True)
            else:
                st.warning("No data for selected filters.")

        with col2:
            st.subheader("Online Order Availability")
            if not df_filtered.empty:
                order_counts = df_filtered['online_order'].value_counts()
                fig_order = px.pie(
                    order_counts, values=order_counts.values, names=order_counts.index, title='Online Order Status'
                )
                st.plotly_chart(fig_order, use_container_width=True)
            else:
                st.warning("No data for selected filters.")

        col3, col4 = st.columns(2)
        with col3:
            st.subheader("Average Cost Distribution")
            if not df_filtered.empty:
                fig_cost = px.histogram(
                    df_filtered[df_filtered['cost_for_two'] < 2000], # Filter outliers
                    x="cost_for_two", 
                    nbins=50, 
                    title="Distribution of Avg. Cost (for two people)"
                )
                st.plotly_chart(fig_cost, use_container_width=True)
            else:
                st.warning("No data for selected filters.")

        with col4:
            st.subheader("Rating vs. Cost")
            if not df_filtered.empty:
                fig_rate_cost = px.scatter(
                    df_filtered[df_filtered['cost_for_two'] < 2000], # Filter outliers
                    x="rate", 
                    y="cost_for_two", 
                    color="online_order", 
                    title="Rating vs. Average Cost"
                )
                st.plotly_chart(fig_rate_cost, use_container_width=True)
            else:
                st.warning("No data for selected filters.")
            
else:
    st.info("Please upload a 'zomato.csv.zip' file to begin the analysis.")