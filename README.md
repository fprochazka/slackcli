# slackcli

A command-line interface for Slack, designed for both humans and AI agents.

## Not the Official Slack CLI

This project is **not** affiliated with Slack or Salesforce. If you're looking to build Slack apps with workflows, triggers, and datastores, check out the [official Slack CLI](https://api.slack.com/automation/cli).

**What's the difference?**

| Feature | slackcli (this project) | Official Slack CLI |
|---------|-------------------------|-------------------|
| **Purpose** | Direct API access for automation & scripting | Build and deploy Slack apps |
| **Use cases** | Read messages, search channels, AI agent integration | Workflows, triggers, datastores, app development |
| **Authentication** | Bot/User OAuth tokens | Slack app credentials |
| **Complexity** | Simple Python CLI | Full development framework |

**When to use slackcli:**
- Reading and searching Slack messages
- Sending, editing, and deleting messages
- Sending direct messages to users
- Uploading files to channels
- Adding and removing reactions
- Pinning and unpinning messages
- Scheduling messages for later delivery
- Watching channels and threads for new, edited and deleted messages
- Managing and searching users
- Automating channel exploration
- Integrating Slack into AI agents and scripts
- Quick API interactions from the terminal

## Installation

First clone the repository, then:

```bash
# Install globally with uv (editable mode)
uv tool install -e .
```

Editable mode means updates are automatic after `git pull` - no reinstall needed.

## Configuration

Create a configuration file at `~/.config/slackcli/config.toml`:

```toml
# Default organization (optional)
default_org = "myworkspace"

# How messages from an AI agent are signed (optional, default "marketing")
agent_signature = "marketing"  # off | plain | marketing

# Seconds to keep between Slack API calls (optional, default 0 = no pacing)
min_request_interval = 0.5

[orgs.myworkspace]
token = "xoxp-your-user-token-here"

[orgs.another-workspace]
token = "xoxp-another-token"
```

### Agent signature

Messages sent by an AI coding agent carry a small grey footer naming it, so a reader can tell them from what a person wrote:

```
— sent from Claude Code
```

```toml
agent_signature = "marketing"  # off | plain | marketing
```

`marketing` (the default) links the agent's name to this project, `plain` prints the name alone, and `off` never signs anything. `SLACK_AGENT_SIGNATURE` takes the same three values and wins over the config key, so one command or one shell can sign differently. An unset or empty variable leaves the config file in charge. The footer is a `context` block, which Slack never unfurls, and it is added only when the CLI is running under an agent: a person typing the same command signs nothing.

Detection reads the environment variables the known harnesses set — Claude Code, Gemini CLI, Codex, Cursor, Cline, OpenCode, Goose, Antigravity, Augment, Junie, Kimi Code, Grok Build, OpenClaw, Trae, Pi — plus the generic `AGENT=<slug>` and `AI_AGENT=<slug>`, and the file Devin leaves behind. Harnesses that announce nothing (GitHub Copilot, Aider, Windsurf, Warp) are not guessed at. `src/slackcli/signature.py` holds the table and is the one place to extend.

Signing turns a plain message into a section block plus the footer, so a signed message reads exactly like an unsigned one with a line of grey type under it. A body too long for a single section keeps its plain form and takes the footer as a trailing italic line instead.

### Request pacing

```toml
min_request_interval = 0.5  # seconds, default 0
```

`min_request_interval` keeps at least that many seconds between the end of one Slack API call and the start of the next, so a long listing such as `messages list --with-threads` stays under Slack's rate limits instead of running into them. `SLACK_MIN_REQUEST_INTERVAL` takes the same value and wins over the config key; an unset or empty variable leaves the config file in charge. When Slack rate-limits a call anyway, the retry follows the Retry-After wait directly, without the pacing interval added on top. The pacing applies within one process only: two slackcli commands running at the same time each keep their own spacing and can still hit the limit together.

### Rate limit class

```toml
rate_limit = "internal"  # internal | unlisted, default internal
```

Since May 2025 Slack gives a commercially distributed app that is not in the Marketplace 1 call a minute, at most 15 messages a call, on `conversations.history` and `conversations.replies`. An internal app, one a workspace built for itself as the [setup guide](docs/creating-slack-api-app.md) describes, keeps 50+ calls a minute. `slack watch` paces itself on the internal limits; set `rate_limit = "unlisted"` when your token belongs to a distributed app, top-level or in one `[orgs.<name>]` table, and each channel or thread watch then polls once a minute. The API offers no way to ask which class an app is in.

### Workspaces

On Slack Enterprise Grid one token serves the grid org and the workspaces inside it, and each of them has its own host name. Add the extra names under `workspaces` so a single entry answers to all of them:

```toml
[orgs.acme]
token = "xoxp-your-user-token-here"
workspaces = ["acme-eng"]
```

With this entry, `--org=acme`, `--org=acme-eng`, `SLACK_ORG=acme-eng`, and a URL on either `acme.enterprise.slack.com` or `acme-eng.slack.com` all select the same token and the same cache. A workspace name must not repeat an org name, and two orgs must not claim the same workspace name.

### Token Types

- `xoxp-*` - User token (recommended, full visibility)
- `xoxb-*` - Bot token (limited to channels where bot is invited)

See [Creating a Slack API App](docs/creating-slack-api-app.md) for detailed setup instructions.

## Claude Code Plugin

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) plugin is bundled with this repository, providing a skill that teaches Claude how to use the `slack` CLI autonomously.

```bash
# Install the slackcli CLI (if not already)
uv tool install -e .

# Add the marketplace and install the plugin
claude plugin marketplace add fprochazka/slackcli
claude plugin install slackcli@fprochazka-slackcli
```

To upgrade after a new release:

```bash
claude plugin marketplace update fprochazka-slackcli
claude plugin update slackcli@fprochazka-slackcli
```

The plugin's `slack-watch` skill teaches the agent to start `slack watch` in the background and react to its messages. Once installed, the skill auto-approves read-only commands (`conversations list`, `messages list`, `search messages`, `users list`, `resolve`, `watch channel`, `watch thread`, etc.). Write operations (`messages send`, `messages edit`, `reactions add`, etc.) still require manual approval.

## Usage

### Global Options

```bash
slack --org=myworkspace <command>  # Use specific organization
slack --verbose <command>          # Enable debug logging
slack --help                       # Show help
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `SLACK_ORG` | Default organization name (alternative to `--org`) |
| `SLACK_CONFIG` | Path to config file (alternative to `--config`) |
| `SLACK_AGENT_SIGNATURE` | How messages from an AI agent are signed: `off`, `plain` or `marketing`; overrides the `agent_signature` config key |
| `SLACK_MIN_REQUEST_INTERVAL` | Seconds to keep between Slack API calls, such as `0.5`; overrides the `min_request_interval` config key |

```bash
# Using environment variables
export SLACK_ORG=myworkspace
slack conversations list

# Or inline
SLACK_ORG=myworkspace slack conversations list
```

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Success |
| `1` | Any other failure, such as a Slack API error or a missing config |
| `2` | Usage error reported by the argument parser, such as an unknown option or a missing argument |
| `75` | Slack kept rate-limiting a call after the automatic retries ran out |

Errors go to stderr, also under `--json`: no error object is ever written to stdout. A rate-limit failure adds one line that a script can parse, naming how long Slack asked to wait and the API method that was limited:

```
Slack API error: ratelimited
Retry-After: 30s (method: conversations.history)
```

Before giving up, slackcli waits out a rate limit up to three times, for as long as Slack's Retry-After asks. Each wait prints a notice on stderr, so a slow command is not mistaken for a hung one:

```
Rate limited on conversations.history, retrying in 30s (attempt 1/3)
```

### Conversations

```bash
# List all conversations (cached for 6 hours)
slack conversations list

# Filter by type
slack conversations list --public          # Public channels only
slack conversations list --private         # Private channels only (group DMs are under --dms)
slack conversations list --dms             # DMs and group DMs only

# Filter by membership
slack conversations list --member          # Channels you're a member of
slack conversations list --non-member      # Channels you're not a member of

# Filter by archive state
slack conversations list --no-archived     # Hide archived channels
slack conversations list --archived        # Archived channels only

# Force refresh cache
slack conversations list --refresh

# JSON output
slack conversations list --json
slack conversations list --json --public --no-archived
```

Archived channels are listed by default, with `archived` next to their type, as in `C0123456789: old-project (Public Channel, archived)`. `--archived` and `--no-archived` combine with the other filters, so `--public --no-archived` lists the public channels still in use.

`--json` prints `{"conversations": [...], "count": N}`, after the filters and in the same order as the text output. Progress lines go to stderr, so stdout holds only the JSON, also when the cache is refreshed. Each row carries `id`, `name`, `type` (`public_channel`, `private_channel`, `mpim` or `im`), `display_name` (the channel name, the other person's handle for a DM, or the sorted member handles for a group DM), `is_private`, `is_channel`, `is_group`, `is_im`, `is_mpim`, `is_member`, `is_archived`, `topic`, `purpose`, `num_members`, `created`, `user_id` (the other person in a DM) and `member_ids` (the members of a group DM).

#### Membership

```bash
# Invite one or more users to a channel
slack conversations invite '#general' @john.doe
slack conversations invite '#general' @john.doe @jane@example.com U0123456789

# Continue inviting valid users when some IDs fail (already-in-channel, guest limits, etc.)
slack conversations invite '#general' @john @already-member --force

# JSON output (includes per-user errors[] on partial success)
slack conversations invite '#general' @john --json

# Join a public channel (private channels require an invite)
slack conversations join '#general'

# Leave a channel
slack conversations leave '#general'
```

`invite` resolves each user reference (`@handle`, email, or `U…` ID) to a user ID locally before calling the API, so unknown users fail fast with a clear error. Up to 1000 users per call.

### Messages

```bash
# List messages in a channel (default: last 25 messages, i.e. --tail 25)
slack messages list '#general'
slack messages list C0123456789

# Direction flags
slack messages list '#general' --tail 5                             # last 5 messages
slack messages list '#general' --head 5                             # first 5 in window
slack messages list '#general' --after 1234567890.123456            # messages after cursor (default 25, override with --head N)
slack messages list '#general' --before 1234567890.123456           # messages before cursor (default 25, override with --tail N)
slack messages list '#general' --after 1234567890.123456 --head 5   # next 5 newer
slack messages list '#general' --before 1234567890.123456 --tail 5  # previous 5 older

# Compose with time windows
slack messages list '#general' --today
slack messages list '#general' --last-7d
slack messages list '#general' --last-30d
slack messages list '#general' --since 2024-01-15
slack messages list '#general' --since 7d --until 3d
slack messages list '#general' --head 100 --since 2024-01-01 --until 2024-02-01
slack messages list '#general' --since 1700000000 --until 1700086400.000000   # epoch seconds or Slack ts

# Include thread replies inline
slack messages list '#general' --with-threads

# Show reactions
slack messages list '#general' --reactions=counts   # :+1: 3
slack messages list '#general' --reactions=names    # :+1: alice, bob

# View a specific thread
slack messages list '#general' 1234567890.123456
slack messages list '#general' 1234567890.123456 --tail 10  # last 10 replies;
                                                            # if the thread
                                                            # overflows, the
                                                            # root is shown as
                                                            # a placeholder
                                                            # line — use --head
                                                            # to see it.

# JSON output
slack messages list '#general' --json

# Pagination output: when more messages exist inside the window on either side
# of the returned slice, the text output prints a trailing footer such as
#     [older: --before 1234.5678 --since 2024-01-15T00:00:00Z | newer: --after 2345.6789 --since 2024-01-15T00:00:00Z]
# and the JSON envelope includes `has_more_before`, `has_more_after`,
# `next_before_ts`, `next_after_ts`, and the window as `since` and `until`
# (UTC, null when unbounded). Pass the cursor together with the window to
# page further without leaving it.

# Send a message to a channel
slack messages send '#general' "Hello world"

# Send a direct message (DM)
slack messages send '@john.doe' "Hello via DM"
slack messages send '@john@example.com' "Hello by email"
slack messages send 'U0123456789' "Hello by user ID"

# Reply in a thread
slack messages send '#general' --thread 1234567890.123456 "Reply in thread"
slack messages send '#general' --thread 1234567890.123456 --broadcast "Reply also sent to the channel"

# Read message from stdin
echo "Hello" | slack messages send '#general' --stdin

# Upload a file
slack messages send '#general' --file ./report.pdf

# Upload a file with a message
slack messages send '#general' "Here's the report" --file ./report.pdf

# Upload multiple files
slack messages send '#general' --file ./a.csv --file ./b.csv

# Edit an existing message
slack messages edit '#general' 1234567890.123456 "Updated message"

# Remove the link previews from a message, keeping its content
slack messages edit '#general' 1234567890.123456 --remove-link-previews

# Same for a thread reply (--thread locates it)
slack messages edit '#general' 1234567890.123456 --remove-link-previews --thread 1234567890.000001

# Change the text and remove the previews in one edit
slack messages edit '#general' 1234567890.123456 "Updated message" --remove-link-previews

# Delete a message (with confirmation prompt)
slack messages delete '#general' 1234567890.123456

# Skip confirmation
slack messages delete '#general' 1234567890.123456 --force
```

The window is `--since <= ts < --until`, and `--after` / `--before` are exclusive. `--since` and `--until` take an ISO date or datetime, a relative time such as `7d`, `1h` or `2w`, `today` / `yesterday`, or epoch seconds and Slack message timestamps (`1700000000`, `1700000000.123456`, at least 10 digits). Every time is UTC: an ISO value without a zone is read as UTC, not local time. `--head` returns the oldest messages of the window, `--tail` the newest, whichever bounds are given: `--head 5` alone is the first five messages of the channel, and `--today` (tail 25) the newest 25 of today. `has_more_before` and `has_more_after` count only messages inside the window.

Messages with file attachments will show the file name, size, and download URL.

`--remove-link-previews` drops the previews Slack and other apps unfurled into a message. The message text is optional there: without it the message keeps the content it has and only loses the previews. The removal sticks — a link left in the text is not unfurled again — although a later edit that changes the links may produce a fresh preview. A preview an app posted (Linear, GitHub, ...) cannot be brought back at all: only deleting the message and posting it again restores it. Use `--thread <parent ts>` when the message is a thread reply and you are not passing new text, because a reply cannot be found without knowing its thread.

#### Message formatting

Message bodies are written in Markdown. When a body looks like Markdown, it is converted to Slack rich text before it is sent: `**bold**`, `~~strike~~`, `` `code` ``, `-` and `1.` lists (nested ones included), ```` ```sql ```` fences with syntax highlighting, `>` quotes, `[label](url)` links and `#` headings, which render bold. A Markdown table becomes a monospace block, because Slack has no table element, so its columns stay aligned.

```bash
# Write a multi-line body to a file and pipe it in; a "\n" inside a shell argument is not a newline
cat deploy-report.md | slack messages send '#general' --stdin
```

where `deploy-report.md` holds:

```markdown
## Deploy report

Shipped **v2.4.0**, see [the release](https://example.com/releases/2.4.0).

- migrations: none
- rollback: `git revert abc123`
```

Slack's own syntax keeps working inside a Markdown body, and is still the only way to write a mention: `<@U0123456789>`, `<#C0123456789|general>`, `<!here>`, `<!subteam^S0123456|@backend>`, `:white_check_mark:` and `<https://example.com|labelled link>`. Any other `<...>` form, such as `<#G0123456>` or `<!date^1234567890^{date}>`, is sent as literal text. Slack syntax inside a code fence or a backtick span is left exactly as written.

`--format` decides how the body is read:

| Value | Meaning |
|-------|---------|
| `auto` (default) | Markdown when the body carries a Markdown signal, otherwise sent as it stands |
| `markdown` | Always convert, even when the body has no obvious signal |
| `mrkdwn` | Never convert: the body goes out in Slack's own mrkdwn, exactly as today |

Detection only reacts to syntax the two dialects do not share, so a plain Slack message with `*bold*`, `_italic_` or `<url|label>` is never mistaken for Markdown. Mind the difference when you write one: `*x*` is bold in mrkdwn but italic in Markdown. `send`, `edit` and `scheduled create` all take `--format`, and report the path taken in `--json` as `"format": "markdown" | "mrkdwn" | "blocks"`. Anything the converter cannot express is what `--blocks` is for.

#### Sending rich blocks

```bash
# Post a Block Kit payload built by hand or by the Block Kit Builder
slack messages send '#general' --blocks ./blocks.json

# Read the blocks from stdin
cat blocks.json | slack messages send '#general' --blocks -

# Give the message its own fallback text (otherwise it is derived from the blocks)
slack messages send '#general' "Deploy report" --blocks ./blocks.json

# The same option works on edit and on scheduled create
slack messages edit '#general' 1234567890.123456 --blocks ./blocks.json
slack scheduled create '#general' "in 1h" --blocks ./blocks.json
```

The file holds either a JSON array of blocks or a Block Kit Builder export, an object with a `blocks` key. Slack's limits are checked before the call: at most 50 blocks, 3000 characters of text per `section` or `context` block, and roughly 12,000 characters of rich text per message. Every message that carries blocks also carries a fallback text, which is what Slack shows in notifications, in search results and in clients that cannot render blocks. `--blocks` is the escape hatch for hand-built payloads; a plain message body needs none of this.

#### Limits

A message is at most 4000 characters. Slack does not refuse a longer one on send: it silently splits it into several posts and reports only the last part's timestamp, and `messages edit` then rejects it outright. `send`, `edit` and `scheduled create` therefore check the length before calling the API and fail without posting anything, so split a long message yourself, for example into a thread.

### Watching channels and threads

`slack watch` follows channels and threads and reports each new, edited or deleted message as one JSON event per line on stdout, or, under Claude Code, as a message into the session that started it. It only reads Slack.

```bash
slack watch channel '#general' '#random' C0123456789          # top-level messages and thread broadcasts, never other replies
slack watch channel '#general' --recheck-window 1h            # notice edits and deletions up to an hour back (default 10m, 0 = none)
slack watch thread '#general' 1700000000.123456 1700000500.000100   # replies of two threads; the channel applies to the timestamps after it
slack watch thread 'https://myworkspace.slack.com/archives/C0123456789/p1700000900000200'   # a link carries its own channel
slack watch channel '#general' --include-own                  # also report your own messages
slack watch daemon status|stop|logs
```

A channel watch never reports thread replies, and a thread watch never reports the channel's other messages. A reply also sent to the channel (`thread_broadcast`) is a channel message with `broadcast: true`.

- The watch starts silently: what is in the channel or thread when it starts is the baseline, and only what happens after it is reported. To see what came before, start the watch, wait for its `watch_started` event, then read once with `slack messages list`.
- Events: `message_posted`, `message_edited`, `message_deleted`, `messages_skipped`, and `channel_event` for joins, topic and name changes and pins. `channel_event` is left out unless `--events` names it (`--events=messages,system`). `--events` / `--exclude-events` take kinds or the groups `messages` and `system`; `--until`, `--timeout` and `--idle-after` end a watch early. The token's own messages are left out unless `--include-own` is given.
- A message event carries `message`, the same object `messages list --json` prints, plus `channel`, `channel_name`, `permalink`, `broadcast` and `own`; an edit also carries `edited` (`ts`, `user`, `user_name`). Slack keeps no earlier text of an edited message, so an edit shows only the new text. A deletion carries the `ts`, the author and the last text the watch saw.
- Slack reports no edits or deletions in channel history. A channel watch finds them by reading the last `--recheck-window` of the channel again on every poll, so an edit or deletion of an older message is not reported. A thread watch reads the whole thread every poll and sees every edit and deletion.
- A channel watch ends when the channel is archived or the token loses access to it (`not_in_channel` for a bot that is not invited); a thread watch ends when the thread is gone. Otherwise both run until stopped.
- After a sleep, a channel watch reads forward from the last message it saw. Up to 50 missed messages are reported one by one; more become one `messages_skipped` with the count and the oldest and newest ts, so you can read them with `slack messages list --after <ts>`.
- All watches on the machine share one daemon, which polls each channel and thread once for all its watchers, every 20 s. Slack limits each API method on its own, per app and workspace, so channels and threads have separate budgets: at most 25 calls a minute each, half of Slack's Tier 3 limit, to leave room for your other `slack` commands. Up to 8 channels poll every 20 s; with more, every channel polls less often (20 channels every 48 s). A rate-limited call blocks only its own method. `--no-daemon` polls inside the watcher instead.
- Files: `<base>/<org>/channels/<C…>` and `<base>/<org>/threads/<C…>-<ts>`, each with `events.jsonl`, `state.json` and `baseline.json`. The base is the Claude Code session's scratchpad, else a temp dir, or `--base-dir`.

Built on [cli-watch-kit](https://github.com/fprochazka/cli-watch-kit).

#### bypassPermissions sessions

Claude Code holds a message for its user's approval when the receiving session runs in `bypassPermissions` mode and cannot verify the sender. The events then show up as "Held peer message … The sender did not attest its permission mode" instead of reaching the model. Sessions in other modes, auto included, deliver them.

Start `slack watch` from the receiving session's own Bash tool. Claude Code delivers messages from its own child processes even in bypass mode: on Linux it checks the process tree, and on macOS and in containers where `claude` runs as PID 1 the watcher also proves it with the session's `CLAUDE_CODE_MESSAGING_TOKEN`, which cc-blackbox 0.14.1 and later sends. A watcher started from another terminal or another session stays held.

If the events are still held, avoid setting `"crossSessionInbound": "accept"` in your user settings. It lets every bypass session take messages from any local sender, other Claude Code sessions included, so a session that read untrusted input, such as a Slack message, could drive one that runs commands without asking. Limit it to one run with `claude --settings '{"crossSessionInbound":"accept"}'`, or run the watching session in auto mode. See [cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging) and [`crossSessionInbound`](https://code.claude.com/docs/en/settings-reference#crosssessioninbound).

### Reactions

```bash
# Add a reaction
slack reactions add '#general' 1234567890.123456 thumbsup
slack reactions add '#general' 1234567890.123456 :+1:  # Colons are stripped

# Remove a reaction
slack reactions remove '#general' 1234567890.123456 thumbsup
```

### Pins

```bash
# List pinned messages in a channel
slack pins list '#general'

# JSON output
slack pins list '#general' --json

# Pin a message
slack pins add '#general' 1234567890.123456

# Unpin a message
slack pins remove '#general' 1234567890.123456
```

### Scheduled Messages

```bash
# Schedule a message for a specific time
slack scheduled create '#general' "2025-02-03 09:00" "Good morning!"

# Schedule relative to now
slack scheduled create '#general' "in 1h" "Reminder"

# Schedule for tomorrow
slack scheduled create '#general' "tomorrow 9am" "Daily standup"

# List scheduled messages
slack scheduled list

# List scheduled messages for a specific channel
slack scheduled list '#general'

# Delete a scheduled message
slack scheduled delete '#general' <scheduled_message_id>
```

### Files

```bash
# Download by file ID
slack files download F0ABC123DEF

# Download by URL (from message output)
slack files download 'https://files.slack.com/files-pri/T0XXX-F0XXX/download/file.txt'

# JSON output
slack files download F0ABC123DEF --json
```

Files are downloaded to a unique directory `/tmp/slackcli-<random>/` using the original filename. The full path is printed after download.

### Search

```bash
# Search for messages
slack search messages "quarterly report"

# Filter by channel
slack search messages "bug fix" --in '#engineering'

# Filter by sender
slack search messages "deadline" --from '@john.doe'

# Filter by date
slack search messages "meeting" --after 7d
slack search messages "project" --before 2024-01-15 --after 2024-01-01

# Sort by timestamp instead of relevance
slack search messages "update" --sort timestamp --sort-dir desc

# Pagination
slack search messages "report" --limit 50 --page 2

# Search for files
slack search files "report.pdf"
slack search files "spreadsheet" --in '#finance'
slack search files "presentation" --from '@jane.doe'
slack search files "budget" --after 30d

# JSON output
slack search messages "test" --json
```

**Note:** Search requires the `search:read` OAuth scope. If you get a missing scope error, add this scope in your Slack app settings at https://api.slack.com/apps and reinstall the app.

### Users

```bash
# List all users
slack users list

# List users as JSON
slack users list --json

# Search for users by handle, display name, real name, job title or email
slack users search "john"
slack users search "product manager"

# Get user details by username
slack users get @john.doe

# Get user details by ID
slack users get U0123456789
```

User output, text and `--json`, includes the job title from the Slack profile as `title`, an empty string when it is not set.

### Utilities

```bash
# Resolve a Slack message URL to see its content
slack resolve 'https://myworkspace.slack.com/archives/C0123456789/p1234567890123456'

# Thread reply URL
slack resolve 'https://myworkspace.slack.com/archives/C0123456789/p1234567890123456?thread_ts=1234567890.123456'

# Channel URL - prints channel metadata, also for channels you are not a member of
slack resolve 'https://myworkspace.slack.com/archives/C0123456789'

# Legacy channel URL
slack resolve 'https://myworkspace.slack.com/messages/C0123456789'

# Web client URL (app.slack.com) - channel and thread
slack resolve 'https://app.slack.com/client/T0123456789/C0123456789'
slack resolve 'https://app.slack.com/client/T0123456789/C0123456789/thread/C0123456789-1234567890.123456'

# User profile URL
slack resolve 'https://myworkspace.slack.com/team/U0123456789'

# File URL
slack resolve 'https://myworkspace.slack.com/files/U0123456789/F0123456789/report.pdf'

# JSON output
slack resolve 'https://...' --json

# Show the current configuration
slack config
```

The `resolve` command extracts the workspace from the URL, so `--org` is optional. An `app.slack.com` URL names no workspace, so it uses the default org or `--org`.

The JSON output carries a `type` field with the value `message`, `conversation`, `user` or `file`.

## Output Formats

### Text Output (Default)

Human-readable format with resolved usernames and mentions:

```
2024-01-15 10:30:45  @john.doe
  Hello team, here's the update...
  [3 replies, last reply 2024-01-15 11:02:13, thread_ts=1234567890.123456]
  :+1: 5 :heart: 2

2024-01-15 10:32:10  @jane.smith
  Thanks for sharing!

2024-01-15 10:40:00  Build Pipeline
  Build #42 passed
```

A message posted by a webhook or a legacy integration has no user. Its header shows the name the bot posted under, or else the bot's profile name, without the `@`, because that name is not a handle you can pass back to the CLI.

### JSON Output

Machine-readable format for AI agents:

```json
{
  "channel": "C0123456789",
  "channel_name": "general",
  "messages": [
    {
      "ts": "1234567890.123456",
      "user_id": "U0123456789",
      "user_name": "john.doe",
      "bot_id": null,
      "bot_name": null,
      "username": null,
      "subtype": null,
      "text": "Hello team...",
      "thread_ts": null,
      "reply_count": 3,
      "reply_users_count": 2,
      "reply_user_ids": ["U0123456789", "B0123456789"],
      "latest_reply": "1234567890.987654",
      "reactions": [{"name": "thumbsup", "count": 5, "users": ["alice", "bob"]}],
      "files": [
        {
          "id": "F0123456789",
          "name": "report.pdf",
          "size": 102400,
          "url_private_download": "https://files.slack.com/..."
        }
      ],
      "attachments": [
        {
          "id": 1,
          "from_url": "https://linear.app/acme/issue/ENG-1",
          "is_app_unfurl": true,
          "app_id": "A0123456789",
          "service_name": "Linear",
          "title": "ENG-1 Fix the thing",
          "title_link": "https://linear.app/acme/issue/ENG-1",
          "text": "Reported by @alice"
        }
      ]
    }
  ]
}
```

`text` is what the author wrote. `attachments` holds the link previews Slack and other apps added to the message, which nobody typed. Text output still prints the two together, so a message reads the same as in Slack.

Every message carries every field below, `null`, `0` or `[]` when Slack sent nothing for it:

- `user_name` is the author's Slack handle, which you can pass back as `@name`, or the raw user ID when it cannot be resolved, or `null` when the message has no user. It is never filled from a bot's name.
- `bot_id`, `bot_name` and `username` identify a bot. `bot_name` is the name of the bot's profile. `username` is the free-text name a webhook or legacy integration posted under, such as `Build Pipeline`; such a message has no `user_id`.
- `edited` is `{"ts": ..., "user": ...}` for a message that was edited, with the time of the last edit and who made it, and `null` otherwise. Slack keeps no earlier text.
- `subtype` is Slack's message subtype, such as `bot_message`, `thread_broadcast` or `channel_join`, and `null` for an ordinary message.
- `reply_users_count`, `reply_user_ids` and `latest_reply` summarize a thread on its root. `reply_user_ids` lists the raw IDs of the repliers as Slack sends them, which are not resolved to names. In the responses checked, the list was not cut off at a few IDs, and it included `B…` IDs for bots that posted without a user next to the `U…` IDs of people; Slack does not document either. `latest_reply` is the timestamp of the newest reply, also when the replies shown are only a slice of the thread.

With `--with-threads`, each thread root carries its `replies`. When a thread's replies could not be loaded, the root carries `"replies_error": "<slack error code>"` instead, and text output prints `[replies not loaded: <code>]` under it. The command prints every message it has, then exits with 75 when the cause was a rate limit, or 1 for any other error. After a rate limit the remaining threads are not fetched, and they carry the same `replies_error`.

## Developing

### Setup

```bash
# Clone and install dependencies
git clone <repo>
cd slackcli
uv sync
```

### Running

```bash
# Run the CLI
uv run slack --help

# Run a command
uv run slack --org=myworkspace conversations list
```

### Tests, linting and type checking

slackcli needs Python 3.12 or newer. CI runs the same checks as below, with the tests on Python 3.12, 3.13, 3.14 and 3.15.

```bash
# Run the tests
uv run pytest

# Format code
uv run ruff format .

# Lint code
uv run ruff check .

# Lint and auto-fix
uv run ruff check --fix .

# Type-check with strict mypy
uv run mypy
```

### Commit hooks

slackcli is developed against real workspaces, so workspace names, channel IDs and user IDs from them end up in terminals, scratch files and test runs, and from there they can slip into a commit. `scripts/hooks` holds a pre-commit and a commit-msg hook that refuse a commit when a staged line or the commit message matches a private identifier. The identifiers live in a file outside the repository, because listing them here would publish the very strings the hooks exist to keep out. Set it up once per clone:

```bash
git config core.hooksPath scripts/hooks
git config hooks.forbiddenPatternsFile ~/.config/git/forbidden-patterns.txt  # any path outside the repo
```

The file holds one extended regex per line, matched case-insensitively; blank lines and `#` comments are ignored. Until `hooks.forbiddenPatternsFile` points at a file with at least one pattern, both hooks refuse every commit and print how to fix it. Tests and docs use placeholder IDs such as `U0123456789` and `C0123456789`.

### Project Structure

```
src/slackcli/
├── __init__.py         # Package version
├── cli.py              # Main CLI entry point
├── client.py           # SlackCli class (API access)
├── config.py           # Configuration loading
├── context.py          # CLI context (org, token)
├── cache.py            # Cache utilities
├── models.py           # Data classes
├── output.py           # Output formatting
├── users.py            # User info resolution
├── blocks.py           # Block Kit rendering
├── logging.py          # Logging setup
├── errors.py           # Custom exceptions
├── retry.py            # Retry utilities for API calls
├── watch/              # `slack watch`, on cli-watch-kit (source, diff, CLI, daemon)
└── commands/
    ├── conversations.py  # Conversation list/filter
    ├── messages.py       # List, send, edit, delete messages
    ├── reactions.py      # Add/remove reactions
    ├── pins.py           # List, add, remove pins
    ├── scheduled.py      # List, create, delete scheduled messages
    ├── search.py         # Search messages and files
    ├── files.py          # Download files
    ├── users.py          # List, search, get users
    └── resolve.py        # URL resolution
```

## Releasing

1. Bump the version in **both** plugin manifest files so they stay in lockstep:
   - `.claude-plugin/marketplace.json`
   - `coding-agent-plugins/claude-code/.claude-plugin/plugin.json`

2. Commit and push the bump.

3. **Wait for CI to pass on `master`** — never tag a red build.

4. Review changes since the last release and draft release notes:

   ```bash
   git log $(git describe --tags --abbrev=0)..HEAD --oneline
   ```

5. Tag and push:

   ```bash
   git tag -a v<version> -F /tmp/release-notes.md
   git push origin v<version>
   ```

6. Create the GitHub release:

   ```bash
   gh release create v<version> -F /tmp/release-notes.md --title v<version>
   ```

## License

MIT
