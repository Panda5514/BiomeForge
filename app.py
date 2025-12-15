import streamlit as st
import pandas as pd
from map_backend import generate_single_texture, imagine_game_config
import os
from dotenv import load_dotenv

load_dotenv()

LLM_API_KEY = os.getenv("llm_api")
MODEL_NAME = os.getenv("model_name")
BRIA_API_KEY = os.getenv("bria_api")

# --- DEFINING PRESETS ---
PRESET_STYLES = {
    "Cyberpunk_Slums": {
        "theme_name": "Cyberpunk_Slums",
        "lighting": {
            "conditions": "Neon ambient lighting, night time",
            "direction": "Diffuse and soft",
            "shadows": "None"
        },
        "camera": {
            "angle": "Top-down, orthographic 90 degree view",
            "depth_of_field": "Deep, everything in focus"
        },
        "art_style": "Hyper-realistic, dirty, gritty, 8k resolution"
    },
    "Candy_Kingdom": {
        "theme_name": "Candy_Kingdom",
        "lighting": {
            "conditions": "Bright sunny day",
            "direction": "Top-down sun",
            "shadows": "Minimal"
        },
        "camera": {
            "angle": "Top-down, orthographic 90 degree view",
            "depth_of_field": "Deep, everything in focus"
        },
        "art_style": "Pink, sugary, cartoon, vibrant"
    }
}

# --- PAGE CONFIG ---
st.set_page_config(page_title="BiomeForge Studio", page_icon="🏭", layout="wide")

st.title("🏭 BiomeForge: AI Asset Pipeline")
st.markdown("Generate coherent, production-ready texture packs for Unity/Unreal.")

# --- SIDEBAR: API KEYS ---
with st.sidebar:
    st.header("ℹ️ Runtime Info")
    st.markdown("API keys are loaded securely from `.env`.")
    st.code(f"Model: {MODEL_NAME}")

# --- SESSION STATE INITIALIZATION ---
# 1. Initialize the Preset Selector State
if "preset_selection" not in st.session_state:
    st.session_state["preset_selection"] = "Cyberpunk_Slums" # Default start

# 2. Initialize Global Style based on the default preset
if "global_style" not in st.session_state:
    st.session_state["global_style"] = PRESET_STYLES["Cyberpunk_Slums"].copy()

if "manifest" not in st.session_state:
    st.session_state["manifest"] = ["cracked asphalt road", "graffiti covered concrete wall", "rusty metal floor grate", "wet muddy ground with trash"]

if "generated_assets" not in st.session_state:
    st.session_state["generated_assets"] = []

# --- HELPER: FUNCTION TO APPLY PRESET ---
def apply_preset():
    """Callback when dropdown changes"""
    selection = st.session_state["preset_selection"]
    if selection != "Custom":
        st.session_state["global_style"] = PRESET_STYLES[selection].copy()
        # If user picks a preset, we usually keep the manifest, 
        # or you could reset it. Here we keep it flexible.

# --- SECTION 1: THE IMAGINATION ENGINE ---
st.subheader("🧠 1. Imagine Your Game")
with st.container(border=True):
    col1, col2 = st.columns([3, 1])
    with col1:
        game_idea = st.text_input("Describe your game world:", placeholder="E.g., A post-apocalyptic bike racing game in a flooded neon city.")
    with col2:
        st.write("") # Spacer
        if st.button("✨ Dream it Up", use_container_width=True):
            if not LLM_API_KEY or not MODEL_NAME:
                st.error("Missing llm_api or model_name in .env")
            else:
                with st.spinner("Consulting the Lead Technical Artist..."):
                    try:
                        ai_config = imagine_game_config(game_idea, openrouter_key=LLM_API_KEY, model_name=MODEL_NAME)
                        
                        # --- CRITICAL FIX START ---
                        # 1. Update the Data
                        st.session_state["manifest"] = ai_config["asset_manifest"]
                        st.session_state["global_style"] = {
                            "theme_name": ai_config["theme_name"],
                            "lighting": ai_config["lighting"],
                            "camera": ai_config["camera"],
                            "art_style": ai_config["art_style"]
                        }
                        
                        # 2. Force Dropdown to 'Custom'
                        # This ensures the UI knows we are no longer using 'Cyberpunk' or 'Candy'
                        st.session_state["preset_selection"] = "Custom"
                        
                        st.success(f"✅ Generated Theme: {ai_config['theme_name']}")
                        st.rerun()
                        # --- CRITICAL FIX END ---
                        
                    except Exception as e:
                        st.error(f"Imagination failed: {e}")

# --- SECTION 2: THE CONTROLS (EDITABLE) ---
st.subheader("🎛️ 2. Configure Global Style")

# PRESET SELECTOR
# We bind this directly to the session_state key we manipulated above
st.selectbox(
    "Load Preset Theme:", 
    options=["Custom"] + list(PRESET_STYLES.keys()),
    key="preset_selection",
    on_change=apply_preset  # Run this function instantly when changed
)

# CONTROLS LAYOUT
c1, c2, c3, c4 = st.columns(4)

# A. Theme Name
with c1:
    st.markdown("**Theme Details**")
    st.session_state["global_style"]["theme_name"] = st.text_input("Theme Name", value=st.session_state["global_style"]["theme_name"])

# B. Lighting (Detailed View)
with c2:
    st.markdown("**Lighting Engine**")
    
    # Conditions
    st.session_state["global_style"]["lighting"]["conditions"] = st.text_input(
        "Conditions", 
        value=st.session_state["global_style"]["lighting"]["conditions"],
        help="E.g., Neon night, Sunny day"
    )
    
    # Direction & Shadows (Smaller inputs to fit)
    c2a, c2b = st.columns(2)
    with c2a:
        st.session_state["global_style"]["lighting"]["direction"] = st.text_input(
            "Direction", 
            value=st.session_state["global_style"]["lighting"]["direction"]
        )
    with c2b:
        st.session_state["global_style"]["lighting"]["shadows"] = st.text_input(
            "Shadows", 
            value=st.session_state["global_style"]["lighting"]["shadows"]
        )

# C. Camera (Locked)
with c3:
    st.markdown("**Camera Settings**")
    st.info(f"📐 {st.session_state['global_style']['camera']['angle']}")
    st.caption("Locked to ensure tileability")

# D. Art Style
with c4:
    st.markdown("**Art Direction**")
    st.session_state["global_style"]["art_style"] = st.text_area(
        "Style Prompt", 
        value=st.session_state["global_style"]["art_style"],
        height=100
    )

# --- SECTION 3: ASSET MANIFEST ---
st.subheader("📋 3. Asset Manifest")
with st.expander("Manage Assets", expanded=True):
    df = pd.DataFrame(st.session_state["manifest"], columns=["Asset Name"])
    edited_df = st.data_editor(df, num_rows="dynamic", use_container_width=True)
    st.session_state["manifest"] = edited_df["Asset Name"].tolist()

# --- SECTION 4: GENERATION ---
st.divider()
if st.button("🚀 Forge Texture Pack", type="primary", use_container_width=True):
    if not BRIA_API_KEY:
        st.error("Missing bria_api in .env")
    else:
        st.session_state["generated_assets"] = [] 
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        total = len(st.session_state["manifest"])
        
        for i, asset_name in enumerate(st.session_state["manifest"]):
            if asset_name: 
                status_text.text(f"Forging: {asset_name}...")
                
                # Pass the full global_style dictionary (including new lighting fields)
                tiff_bytes, img_obj = generate_single_texture(BRIA_API_KEY, asset_name, st.session_state["global_style"])
                
                if tiff_bytes:
                    st.session_state["generated_assets"].append({
                        "name": asset_name,
                        "preview": img_obj,
                        "tiff": tiff_bytes
                    })
                
                progress_bar.progress((i + 1) / total)
        
        status_text.text("✅ Forging Complete!")

# --- SECTION 5: GALLERY ---
if st.session_state["generated_assets"]:
    st.subheader("📦 Generated Pack")
    
    cols = st.columns(4)
    for idx, asset in enumerate(st.session_state["generated_assets"]):
        with cols[idx % 4]:
            st.image(asset["preview"], caption=asset["name"], use_container_width=True)
            
            file_name = f"{st.session_state['global_style']['theme_name']}_{asset['name'].replace(' ', '_')}.tiff"
            st.download_button(
                label="⬇️ Download TIFF",
                data=asset["tiff"],
                file_name=file_name,
                mime="image/tiff"
            )