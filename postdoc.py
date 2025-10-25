import streamlit as st
import json
import webbrowser
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

st.set_page_config(page_title="Postdoc Links Launcher", layout="wide")

LINKS_FILE = "saved_links.json"

# Load saved links
if os.path.exists(LINKS_FILE):
    with open(LINKS_FILE, "r") as f:
        saved_links = json.load(f)
else:
    saved_links = []

st.title("🔗 Postdoc Links Launcher")

# --- Add new link ---
st.subheader("Add a new postdoc link")

# Initialize session state for clearing input and undo
if 'clear_input' not in st.session_state:
    st.session_state.clear_input = False
if 'input_key' not in st.session_state:
    st.session_state.input_key = 0
if 'deleted_links' not in st.session_state:
    st.session_state.deleted_links = []

new_link = st.text_input("Enter URL:", key=f"url_input_{st.session_state.input_key}")
if st.button("Add Link"):
    if new_link and new_link not in saved_links:
        saved_links.append(new_link)
        with open(LINKS_FILE, "w") as f:
            json.dump(saved_links, f, indent=2)
        st.success("✅ Link added successfully!")
        # Clear the input by incrementing the key
        st.session_state.input_key += 1
        st.rerun()
    elif new_link in saved_links:
        st.warning("⚠️ Link already exists!")
    else:
        st.error("Please enter a valid link.")

# --- Analyze Link Function ---
@st.cache_data(ttl=3600)
def analyze_link(url):
    """Fetch metadata from a URL"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract title
        title = None
        if soup.find('meta', property='og:title'):
            title = soup.find('meta', property='og:title').get('content')
        elif soup.find('title'):
            title = soup.find('title').string
        
        # Extract description
        description = None
        if soup.find('meta', property='og:description'):
            description = soup.find('meta', property='og:description').get('content')
        elif soup.find('meta', attrs={'name': 'description'}):
            description = soup.find('meta', attrs={'name': 'description'}).get('content')
        
        # Extract domain
        domain = urlparse(url).netloc
        
        return {
            'title': title or 'No title found',
            'description': description or 'No description available',
            'domain': domain,
            'status': 'success'
        }
    except Exception as e:
        return {
            'title': 'Unable to fetch',
            'description': str(e),
            'domain': urlparse(url).netloc if url else 'Unknown',
            'status': 'error'
        }

# --- Extract Job Positions with AI ---
@st.cache_data(ttl=3600)
def extract_positions(url):
    """Extract job positions from a URL using AI-powered text analysis"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text content
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        # Look for common job position keywords
        positions = []
        keywords = ['postdoc', 'post-doc', 'position', 'researcher', 'scientist', 'fellow', 
                   'phd', 'doctoral', 'research associate', 'faculty', 'professor', 'opening']
        
        # Split text into sentences
        sentences = text.split('.')
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            # Check if sentence contains job-related keywords
            if any(keyword in sentence_lower for keyword in keywords):
                # Clean and limit length
                cleaned = sentence.strip()
                if 20 < len(cleaned) < 300:  # Reasonable length for a position description
                    positions.append(cleaned)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_positions = []
        for pos in positions:
            if pos.lower() not in seen:
                seen.add(pos.lower())
                unique_positions.append(pos)
        
        return unique_positions[:10]  # Return top 10 positions
    except Exception as e:
        return [f"Error extracting positions: {str(e)}"]


# --- Display saved links ---
st.subheader("Saved Links")

# Toggle for analysis view
if 'show_analysis' not in st.session_state:
    st.session_state.show_analysis = False

col_toggle, col_refresh = st.columns([3, 1])
with col_toggle:
    show_analysis = st.toggle("📊 Show Link Analysis", value=st.session_state.show_analysis)
    st.session_state.show_analysis = show_analysis

with col_refresh:
    if st.button("🔄 Refresh Analysis"):
        st.cache_data.clear()
        st.success("Cache cleared! Analysis will refresh.")
        st.rerun()

if saved_links:
    for i, link in enumerate(saved_links):
        if show_analysis:
            # Analysis view in styled box with two columns
            with st.spinner("Analyzing..."):
                metadata = analyze_link(link)
                positions = extract_positions(link)
            
            # Create two-column layout: left for metadata, right for positions
            left_col, right_col = st.columns([3, 2])
            
            with left_col:
                # Create a styled container box for metadata
                with st.container():
                    st.markdown(f"""
                    <div style="
                        border: 2px solid #4CAF50;
                        border-radius: 10px;
                        padding: 20px;
                        margin: 10px 0;
                        background-color: #f9f9f9;
                        box-shadow: 2px 2px 8px rgba(0,0,0,0.1);
                    ">
                        <h4 style="margin-top: 0; color: #2c3e50;">🔗 Link #{i+1}</h4>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    if metadata['status'] == 'success':
                        st.markdown(f"**📌 Title:** {metadata['title']}")
                        st.markdown(f"**🌐 Domain:** {metadata['domain']}")
                        description = metadata['description'][:200] + "..." if len(metadata['description']) > 200 else metadata['description']
                        st.markdown(f"**📝 Description:** {description}")
                    else:
                        st.error(f"❌ Could not analyze: {metadata['description']}")
                    
                    st.markdown(f"**🔗 URL:** [{link}]({link})")
                    
                    if st.button("🗑️ Delete", key=f"delete_exp_{i}"):
                        deleted_link = saved_links.pop(i)
                        st.session_state.deleted_links.append(deleted_link)
                        with open(LINKS_FILE, "w") as f:
                            json.dump(saved_links, f, indent=2)
                        st.rerun()
            
            with right_col:
                # Create a styled box for positions on the right
                st.markdown(f"""
                <div style="
                    border: 2px solid #FF9800;
                    border-radius: 10px;
                    padding: 15px;
                    margin: 10px 0;
                    background-color: #fff3e0;
                    box-shadow: 2px 2px 8px rgba(0,0,0,0.1);
                    min-height: 200px;
                ">
                    <h4 style="margin-top: 0; color: #e65100;">💼 Positions Found</h4>
                </div>
                """, unsafe_allow_html=True)
                
                if positions:
                    for idx, position in enumerate(positions, 1):
                        st.markdown(f"**{idx}.** {position}")
                        st.markdown("")
                else:
                    st.info("No positions detected on this page.")
            
            st.markdown("---")  # Separator between boxes
        else:
            # Simple view
            col1, col2 = st.columns([5, 1])
            with col1:
                st.write(f"{i+1}. [{link}]({link})")
            with col2:
                if st.button("🗑️", key=f"delete_{i}"):
                    deleted_link = saved_links.pop(i)
                    st.session_state.deleted_links.append(deleted_link)
                    with open(LINKS_FILE, "w") as f:
                        json.dump(saved_links, f, indent=2)
                    st.rerun()
else:
    st.info("No links saved yet.")

# --- Open all links ---
col_open, col_undo = st.columns([1, 1])

with col_open:
    if st.button("🚀 Open All Links in Browser"):
        if saved_links:
            for link in saved_links:
                webbrowser.open_new_tab(link)
            st.success("Opened all links in your browser!")
        else:
            st.warning("No links to open.")

with col_undo:
    if st.button("↩️ Undo Last Deletion"):
        if st.session_state.deleted_links:
            restored_link = st.session_state.deleted_links.pop()
            saved_links.append(restored_link)
            with open(LINKS_FILE, "w") as f:
                json.dump(saved_links, f, indent=2)
            st.success(f"✅ Restored: {restored_link}")
            st.rerun()
        else:
            st.warning("No deleted links to restore.")

# Show deleted links history
if st.session_state.deleted_links:
    with st.expander("📋 Recently Deleted Links"):
        for idx, link in enumerate(reversed(st.session_state.deleted_links), 1):
            st.write(f"{idx}. {link}")
        if st.button("🗑️ Clear Deletion History"):
            st.session_state.deleted_links = []
            st.rerun()
