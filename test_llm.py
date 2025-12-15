from openai import OpenAI
import json
import os
from dotenv import load_dotenv

load_dotenv()

LLM_API_KEY = os.getenv("llm_api")
MODEL_NAME = os.getenv("model_name")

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


print(imagine_game_config("a bike racing gaming in a old ruins of a city", LLM_API_KEY, MODEL_NAME))