import streamlit as st
import PIL.Image
import pandas as pd
import io
import re
from google import genai

# Configure the Streamlit page
st.set_page_config(page_title="Dashboard Table Extractor", layout="wide")
st.title("📊 Dashboard Table Extractor")
st.write("Upload an image or take a picture containing tables, and Gemini will extract them into Pandas DataFrames.")

# Sidebar for API Key
st.sidebar.header("Configuration")

# --- MODIFIED: Securely load API Key from Streamlit Secrets ---
if "GEMINI_API_KEY" in st.secrets:
    api_key = st.secrets["GEMINI_API_KEY"]
    st.sidebar.success("✅ API Key securely loaded from secrets.")
else:
    api_key = st.sidebar.text_input("Enter Gemini API Key", type="password")
    st.sidebar.info("💡 Tip: Add GEMINI_API_KEY to your Streamlit secrets to hide this input.")

# --- Selection for Input Method ---
input_method = st.radio("Choose image source:", ("Upload a File", "Use Webcam"))

image_file = None

# Show the appropriate widget based on selection
if input_method == "Upload a File":
    image_file = st.file_uploader("Upload your dashboard image", type=["jpg", "jpeg", "png"])
else:
    # This automatically connects to your PC or Phone's webcam
    image_file = st.camera_input("Take a picture of the dashboard or log sheet")

if image_file is not None:
    # 2. Load the image (Works the same for both upload and camera)
    img = PIL.Image.open(image_file)
    
    # Only show the static image preview if they uploaded a file
    if input_method == "Upload a File":
        st.image(img, caption="Image to process", use_container_width=True)

    # 3. Extraction Button
    if st.button("Extract Tables", type="primary"):
        if not api_key:
            st.error("⚠️ Please enter your Gemini API Key in the sidebar or configure it in secrets.")
        else:
            with st.spinner("Extracting data with Gemini... This might take a few seconds."):
                try:
                    # Initialize the client with the provided key
                    client = genai.Client(api_key=api_key)
                    
                    # 4. Define the prompt
                    prompt = """
                    Carefully extract all the data tables from this dashboard image. 
                    Format the output strictly as CSV (Comma Separated Values).
                    For each table you find, provide the title of the table, and then enclose the CSV data inside ```csv ``` code blocks.
                    Ensure column headers are included in the CSV.
                    """

                    # 5. Call the API
                    response = client.models.generate_content(
                        model="gemini-3-flash-preview",
                        contents=[prompt, img],
                    )

                    # 6. Parse the CSV blocks
                    csv_blocks = re.findall(r'```csv\n(.*?)\n```', response.text, re.DOTALL)
                    
                    if not csv_blocks:
                        st.warning("Could not detect any CSV blocks in the response. The model might not have found tables or formatted them incorrectly.")
                        with st.expander("View Raw Model Output"):
                            st.write(response.text)
                    else:
                        st.success(f"Successfully extracted {len(csv_blocks)} table(s)!")
                        
                        # 7. Convert to DataFrames and display
                        for i, csv_data in enumerate(csv_blocks):
                            df = pd.read_csv(io.StringIO(csv_data))
                            
                            st.subheader(f"Table {i+1}")
                            st.dataframe(df, use_container_width=True) 

                except Exception as e:
                    st.error(f"An error occurred: {e}")