# HeyRuby MCP examples

The HeyRuby MCP server lets Claude, Cursor, VS Code, Windsurf, Cline and other MCP clients list models, quote prices, generate videos and images, wait for results and fetch them, with the same account, prices and limits as the REST API.

- Endpoint: `https://platform.heyruby.studio/mcp` (Streamable HTTP)
- Auth: OAuth 2.1 (recommended), or `Authorization: Bearer <API key>`
- Docs: https://platform.heyruby.studio/docs/mcp

## Claude.ai and Claude Desktop (no key needed)

Settings > Connectors > Add custom connector. Name `HeyRuby Studio`, URL `https://platform.heyruby.studio/mcp`, then Connect, sign in and Approve. You pick Full access or Read-only and a daily credit cap (1,000 credits by default).

## Claude Desktop with an API key

`claude_desktop_config.json` uses the `mcp-remote` bridge (needs Node.js). Replace `YOUR_API_KEY` and restart Claude Desktop. See [claude_desktop_config.json](claude_desktop_config.json).

## Cursor

Copy [cursor_mcp.json](cursor_mcp.json) to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project) and replace `YOUR_API_KEY`.

## Claude Code

```bash
claude mcp add --transport http heyruby-studio https://platform.heyruby.studio/mcp
# then run /mcp inside Claude Code and choose Authenticate
```

For headless use add `--header "Authorization: Bearer $HEYRUBY_API_KEY"`.

## Stdio-only clients

`HEYRUBY_API_KEY=... npx -y @heyruby/mcp`, or `npx -y mcp-remote https://platform.heyruby.studio/mcp`.

## Tools

list_models, get_model, quote, get_balance, generate_video, generate_image, get_request, wait_for_request, wait_for_requests, list_requests, cancel_request, create_upload_url, recommend_model, compare_models, extract_frame, list_apps, motion_transfer, stitch_videos, upscale_video, open_composer.

## Upscale a video

Ask your assistant: "Upscale https://example.com/clip.mp4 to 1080p with Proteus." It calls `upscale_video` with `video_url` (or `request_id` of one of your own videos), `model` (`TopazProteus` by default; `BytedanceVideoUpscaler` / `BytedanceVideoUpscalerPro` = the ByteDance Seedance Upscaler, no prompt) and `resolution` (`720p`, `1080p`, `2k`, `4k`; the Seedance Upscaler offers `1080p`, `2k` (its default) and `4k`). Always quote first with `quote_only: true` (free), then call again without it and `max_credits` set to the quote:

```json
{ "video_url": "https://example.com/clip.mp4", "model": "TopazProteus", "resolution": "1080p", "quote_only": true }
```

Use `wait_for_request` with the returned `request_id` to get the upscaled MP4. `list_apps` shows every model and its limits.

## Spend safety

Keys created with the MCP preset can spend at most 1,000 credits per UTC day by default. Pass `max_credits` to `generate_video` or `generate_image` to refuse a call that quotes higher. Read-only keys can browse and read but not generate.

Never commit a real key. Keep `YOUR_API_KEY` as a placeholder in anything you push.
