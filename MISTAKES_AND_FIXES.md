# Mistakes and Fixes Log

This document tracks recurring issues and their fixes to prevent repeating the same mistakes.

---

## 1. Speaker-to-Avatar Mapping Not Working

**Symptom:** Wrong avatar used for clips - Person 1's avatar speaks Person 2's lines.

**Root Cause:** Generation code uses single `avatar_id` without checking the `speaker` field in each clip.

**Fix Pattern:**
```python
# Build speaker-to-avatar mapping from creators
speaker_to_avatar = {}
creators = script.get("creators", [])
if len(creators) >= 2:
    creator1_name = creators[0].get("name", "").upper()
    creator2_name = creators[1].get("name", "").upper()
    speaker_to_avatar[creator1_name] = guest_avatar
    speaker_to_avatar[creator2_name] = host_avatar

# In clip generation, select avatar based on speaker
speaker = clip.get("speaker", "").upper()
if speaker in speaker_to_avatar:
    avatar_path = speaker_to_avatar[speaker]
```

**Files affected:** `server.py` (Stage VSL, Debate, Podcast endpoints)

---

## 2. Clip ID Mismatch Between Frontend and Backend

**Symptom:** Clicking "Generate" on a scene does nothing, server logs show "0 clips to generate".

**Root Cause:**
- Frontend shows scenes as "Scene 1", "Scene 2" with IDs like `scene_01`
- Backend expands scenes into clips with IDs like `scene_01a`, `scene_01b` (split clips)
- Exact match filter `clip_id == req.clip_id` finds nothing

**Fix Pattern:**
```python
# Match exact OR prefix (scene_01 matches scene_01a, scene_01b, etc.)
expanded_clips = [c for c in expanded_clips
    if c.get("clip_id") == req.clip_id
    or c.get("clip_id", "").startswith(req.clip_id)]
```

**Better Fix:** Populate `expandedClips` in frontend so UI shows actual clip IDs (scene_01a, scene_01b).

---

## 3. Wrong Conditional Logic (else vs elif)

**Symptom:** Error "No avatar_id or avatar_spec provided" even when avatar IS selected.

**Root Cause:** Bad conditional structure:
```python
if req.avatar_id:
    # load avatar
if not req.avatar_id and req.avatar_spec:
    # generate avatar
else:  # THIS RUNS WHEN avatar_id IS PROVIDED!
    error("No avatar_id or avatar_spec")
```

**Fix Pattern:**
```python
if req.avatar_id:
    # load avatar
elif req.avatar_spec:
    # generate avatar
elif not req.avatar_id and not req.avatar_spec:
    # Only error if NEITHER provided
    error("No avatar_id or avatar_spec")
```

---

## 4. Server Not Restarting / Old Code Running

**Symptom:** Fix was made but behavior unchanged.

**Root Cause:** Python server needs restart for code changes. Server wasn't killed properly.

**Fix Pattern:**
```bash
# Kill all python servers
pkill -f "server.py"

# Verify killed
lsof -i :8000 | grep python  # should be empty

# Start fresh
python3 server.py > /tmp/mtrx-server.log 2>&1 &

# Verify running
curl -s http://localhost:8000/api/scripts | head -c 50
```

---

## 5. Frontend State Not Updating (Button Appears Unresponsive)

**Symptom:** Click button, nothing visible happens, but API call succeeds.

**Root Cause:**
- State update happens but component doesn't re-render
- Or state is being reset by another useEffect

**Debug Pattern:**
```javascript
// Add useEffect to log state changes
useEffect(() => {
    console.log("[Debug] stateVar changed:", stateVar);
}, [stateVar]);

// Add logging in click handler
onClick={() => {
    console.log("[Debug] Button clicked!");
    setState(prev => {
        console.log("[Debug] setState called, prev:", prev);
        return [...prev, newItem];
    });
}}
```

---

## 6. API Returns Error But Frontend Shows Success

**Symptom:** Generation appears to start but immediately stops.

**Root Cause:** Backend returns 200 OK to start job, but job fails internally.

**Debug Pattern:**
- Check frontend console for poll results: `status: 'error'`
- Check server logs: `tail -f /tmp/mtrx-server.log`
- Look for the `stage:` field to see where it failed

---

## 7. Speaker-to-Avatar: Use Script Creators, Not Gender Detection

**Symptom:** Wrong avatar speaks the lines. Overcomplicated gender detection code.

**Root Cause:** Tried to detect gender from speaker names instead of using the simple creator mapping from the script.

**The Simple Truth:**
- Script has `creators: [{id: 'him'}, {id: 'her'}]`
- Scenes have `speaker: 'Her'`
- Avatar 1 = Creator 0, Avatar 2 = Creator 1
- Just match `speaker` to `creator.id`

**Fix Pattern:**
```python
# Get creator IDs from script
creators = script.get("creators", [])
creator_ids = [c.get("id", "").upper() for c in creators]

# In clip generation - simple match:
clip_speaker = clip.get("speaker", "").upper()
if len(creator_ids) >= 2 and clip_speaker == creator_ids[1]:
    use_avatar_2  # Host avatar
else:
    use_avatar_1  # Main avatar
```

**DO NOT:** Add gender detection, female hints, male hints, etc. Keep it simple!

---

## 8. Redo Button Doesn't Regenerate (File Exists Skip)

**Symptom:** Click Redo, nothing happens. Server logs show "SKIP: Clip already exists".

**Root Cause:** `generate_clip_kling()` skips if output file exists. Redo needs to delete first.

**Fix Pattern:**
```python
# Before calling generate function, delete existing file
if output_path.exists():
    output_path.unlink()
    print(f"Deleted existing clip for redo: {output_path.name}")

video = generate_clip_kling(...)
```

---

## 9. Frontend Button Calls Non-Existent Backend Endpoint

**Symptom:** Button does nothing, no error in console, but feature doesn't work.

**Root Cause:** Frontend calls an API endpoint that was never created in the backend.

**Example:** "Download All" button called `/api/stage-vsl/download/{scriptId}` but endpoint didn't exist.

**Fix Pattern:**
1. Check what URL the frontend is calling
2. Search backend for that route: `grep -n "stage-vsl/download" server.py`
3. If not found, add the endpoint

```python
@app.get("/api/stage-vsl/download/{script_id}")
async def download_stage_vsl_videos(script_id: str):
    # Create zip of all videos
    ...
```

**Prevention:** When adding frontend features, always check backend has corresponding endpoint.

---

## 10. Expanded Clips Not Showing in UI (Shows Scenes Instead)

**Symptom:** UI shows "Scene 1, Scene 2" instead of "Scene 1a, Scene 1b, Scene 1c" (split clips).

**Root Cause:**
- Backend expands scenes into clips (splits long dialogue)
- Frontend has `expandedClips` state but it's not populated
- UI falls back to `scenes` when `expandedClips` is empty

**Fix Pattern:**
- Ensure `loadExpandedClips()` is called when entering the generation step
- Check the `/scripts/{id}/clips-preview` endpoint works
- UI should use: `{(expandedClips.length > 0 ? expandedClips : scenes).map(...)}`

---

## 11. Clip ID Mismatch When Filtering

**Symptom:** Click generate on "Scene 1", server says "0 clips to generate".

**Root Cause:**
- Frontend sends `clip_id: "scene_01"`
- Backend expanded clips have IDs like `scene_01a`, `scene_01b`
- Exact match filter finds nothing

**Fix Pattern:**
```python
# Match exact OR prefix
expanded_clips = [c for c in expanded_clips
    if c.get("clip_id") == req.clip_id
    or c.get("clip_id", "").startswith(req.clip_id)]
```

**Better Fix:** Show expanded clips in UI so user clicks "Scene 1a" not "Scene 1".

---

## Checklist Before Deploying Fixes

1. [ ] Verify fix is in the file: `grep -n "fix pattern" file.py`
2. [ ] Restart server: `pkill -f server.py && python3 server.py &`
3. [ ] Verify server running: `curl http://localhost:8000/api/scripts`
4. [ ] Refresh frontend: Cmd+R
5. [ ] Check console for errors before testing
6. [ ] Watch server logs during test: `tail -f /tmp/mtrx-server.log`
