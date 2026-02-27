# Character Consistency Learnings

## Problem
When generating multiple scenes with the same character, the character's appearance (outfit, logo, face) keeps changing.

## Root Cause (CRITICAL FIX - Feb 2026)
**We were using the WRONG API parameter!**

- ❌ `ip_adapter_image` / `ip_adapter_scale` - **NOT real parameters** (kie.ai ignores them completely)
- ✅ `image_input` - **Correct parameter** for passing reference images

Nano Banana Pro API only supports these parameters:
- `prompt` (required)
- `image_input` (array of up to 8 reference images)
- `aspect_ratio`
- `resolution` (1K, 2K, 4K)
- `output_format` (png, jpg)

## Solution

### 1. Use `image_input` Parameter
```python
input_data = {
    "prompt": prompt,
    "image_input": reference_images[:8],  # Array of image URLs
    "aspect_ratio": "9:16",
    "resolution": "1K",
}
```

### 2. Prompt Must Request Consistency
```
A reference image is provided. You MUST keep ALL appearance features EXACTLY consistent:
- SAME face, hair color, hairstyle, skin tone as the reference image
- SAME outfit, clothing colors, and design as the reference image
- SAME logo/emblem shape and position as the reference image
- This is THE SAME CHARACTER from the reference - maintain their EXACT identity

DO NOT modify, reinterpret, or change ANY visual details from the reference.
Only change: pose, expression, camera angle, and background as needed for this scene.
```

### 3. Workflow
1. Generate character reference images FIRST (standalone portraits)
2. User approves the look (outfit, logo, etc.)
3. Reference images are uploaded to kie.ai and URLs stored
4. All scene generations pass those URLs via `image_input` parameter
5. Prompt explicitly tells AI to maintain exact consistency

## What NOT to Do
- ❌ Don't use `ip_adapter_image` - not a real parameter
- ❌ Don't use `ip_adapter_scale` - not a real parameter
- ❌ Don't describe outfit details that differ from the reference image
- ❌ Don't use complex text logos (hard to reproduce consistently)

## Sources
- https://kie.ai/nano-banana-pro (official API docs)
- https://help.apiyi.com/en/nano-banana-pro-seed-parameter-not-supported-alternatives-en.html
