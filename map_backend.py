import requests
import json
from PIL import Image
from io import BytesIO
from openai import OpenAI # OpenRouter is OpenAI-compatible

# --- GENERATION LOGIC (Bria API - Unchanged) ---
def generate_single_texture(api_key, asset_name, global_style):
    """
    Generates a single asset using the Interceptor Pattern.
    """
    headers = {"api_token": api_key, "Content-Type": "application/json"}
    base_url = "https://engine.prod.bria-api.com/v2"

    # Construct prompt with all style details
    prompt_text = (
        f"texture of {asset_name}, {global_style['art_style']}, "
        f"lighting: {global_style['lighting']['conditions']}, "
        f"{global_style['lighting']['direction']}"
    )
    
    try:
        # Step A: Get Skeleton
        resp_sp = requests.post(f"{base_url}/structured_prompt/generate", headers=headers, json={"prompt": prompt_text, "sync": True})
        resp_sp.raise_for_status()
        structure = json.loads(resp_sp.json()["result"]["structured_prompt"])

        # Step B: Intercept & Inject Global Style
        if "photographic_characteristics" not in structure: structure["photographic_characteristics"] = {}
        structure["photographic_characteristics"]["camera_angle"] = global_style["camera"]["angle"]
        structure["photographic_characteristics"]["depth_of_field"] = global_style["camera"]["depth_of_field"]
        
        if "lighting" not in structure: structure["lighting"] = {}
        structure["lighting"]["conditions"] = global_style["lighting"]["conditions"]
        structure["lighting"]["direction"] = global_style["lighting"]["direction"]
        structure["lighting"]["shadows"] = global_style["lighting"]["shadows"]

        if "aesthetics" not in structure: structure["aesthetics"] = {}
        structure["aesthetics"]["mood_atmosphere"] = global_style["theme_name"]

        # Step C: Render
        payload_img = {
            "structured_prompt": json.dumps(structure),
            "aspect_ratio": "1:1",
            "sync": True
        }
        resp_img = requests.post(f"{base_url}/image/generate", headers=headers, json=payload_img)
        resp_img.raise_for_status()
        image_url = resp_img.json()["result"]["image_url"]

        # Step D: Download
        img_data = requests.get(image_url).content
        image_obj = Image.open(BytesIO(img_data))
        tiff_buffer = BytesIO()
        image_obj.save(tiff_buffer, format="TIFF", compression="tiff_lzw")
        return tiff_buffer.getvalue(), image_obj

    except Exception as e:
        print(f"Error generating {asset_name}: {e}")
        return None, None

# --- LLM LOGIC (Updated for OpenRouter) ---
def imagine_game_config(user_description, openrouter_key, model_name):
    """
    Uses an LLM via OpenRouter to dream up the Global Style and Manifest.
    Includes Few-Shot examples to ensure consistent JSON structure.
    """
    
    # OpenRouter Configuration
    client = OpenAI(
        api_key=openrouter_key,
        base_url="https://openrouter.ai/api/v1",
        default_headers={
            "HTTP-Referer": "http://localhost:8501", # Required by OpenRouter for rankings
            "X-Title": "BiomeForge Studio"
        }
    )

    # 1. DEFINE EXAMPLES (Critical for Schema Compliance)
    example_cyberpunk = json.dumps({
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
        "art_style": "Hyper-realistic, dirty, gritty, 8k resolution",
        "asset_manifest": ["cracked asphalt road", "graffiti covered concrete wall", "rusty metal floor grate", "wet muddy ground with trash"]
    })

    example_candy = json.dumps({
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
        "art_style": "Pink, sugary, cartoon, vibrant",
        "asset_manifest": ["chocolate bar road", "gummy bear wall", "lollipop fence", "cotton candy bush"]
    })

    # 2. CONSTRUCT SYSTEM PROMPT
    system_prompt = f"""
    You are a Lead Game Technical Artist.
    Your job is to generate a JSON configuration for a texture pack based on a user's description.
    
    Use these EXACT examples as your guide for the JSON structure:
    
    EXAMPLE 1 (User: "A dark cyberpunk city"):
    {example_cyberpunk}
    
    EXAMPLE 2 (User: "A sweet candy land"):
    {example_candy}
    
    RULES:
    1. Output ONLY valid JSON.
    2. Ensure "camera" settings match the examples exactly (Orthographic).
    3. Ensure "shadows" are always "None" or "Minimal".
    """

    # 3. CALL OPENROUTER
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Game Idea: {user_description}"}
        ],
        response_format={"type": "json_object"}
    )
    
    # 4. PARSE & RETURN
    content = response.choices[0].message.content
    return json.loads(content)