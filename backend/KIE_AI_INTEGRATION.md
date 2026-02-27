# kie.ai Nano Banana Pro Integration Notes

## API Endpoints

### Submit Task
```
POST https://api.kie.ai/api/v1/jobs/createTask
Authorization: Bearer {KIE_API_KEY}
Content-Type: application/json

{
    "model": "nano-banana-pro",
    "input": {
        "prompt": "your prompt here",
        "aspect_ratio": "9:16",
        "resolution": "1K",
        "output_format": "png"
    }
}
```

Response:
```json
{
    "code": 200,
    "msg": "success",
    "data": {
        "taskId": "abc123...",
        "recordId": "abc123..."
    }
}
```

### Poll for Results
**IMPORTANT: Use camelCase `recordInfo`, NOT kebab-case `record-info`**

```
GET https://api.kie.ai/api/v1/jobs/recordInfo?taskId={taskId}
Authorization: Bearer {KIE_API_KEY}
```

Response when waiting:
```json
{
    "code": 200,
    "msg": "success",
    "data": {
        "taskId": "...",
        "model": "nano-banana-pro",
        "state": "waiting",
        "resultJson": "",
        ...
    }
}
```

Response when complete:
```json
{
    "code": 200,
    "msg": "success",
    "data": {
        "taskId": "...",
        "model": "nano-banana-pro",
        "state": "success",
        "resultJson": "{\"resultUrls\":[\"https://tempfile.aiquickdraw.com/images/xxx.png\"]}",
        "costTime": 94,
        ...
    }
}
```

## Key Implementation Details

1. **Poll endpoint is camelCase**: `recordInfo` NOT `record-info`
2. **Check `state` field**: Use `state == "success"` NOT `successFlag == 1`
3. **Parse `resultJson`**: The URLs are in a JSON string, must be parsed:
   ```python
   result_json = json.loads(data.get("resultJson", ""))
   result_urls = result_json.get("resultUrls", [])
   ```
4. **Poll interval**: 5 seconds is appropriate
5. **Timeout**: Allow up to 60 attempts (5 minutes) - some generations take longer

## Common Mistakes to Avoid

- Using kebab-case endpoints (404 errors)
- Checking `successFlag` instead of `state`
- Not parsing `resultJson` as JSON string
- Not waiting long enough (some generations take 2+ minutes)
