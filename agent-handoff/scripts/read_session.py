"""Find and read the last user turn in a local coding-agent transcript."""

import argparse
import io
import json
import os
import re
import sqlite3
import sys
from collections import deque
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname


TEXT_LIMIT = 12_000
EVENT_LIMIT = 16
TEXT_TYPES = {"text", "input_text", "output_text"}
INJECTED_PREFIXES = (
    "<environment_context>", "# AGENTS.md instructions", "<system-reminder>",
    "<local-command-caveat>", "<local-command-stdout>", "<command-name>",
)
DSH_LOG = re.compile(r"session(?:\.v([1-9][0-9]*))?\.jsonl(?:\.zstd)?\Z")


@contextmanager
def zstd_stream(raw):
    try:
        from compression import zstd
    except ImportError:
        try:
            import zstandard
        except ImportError as error:
            raise ValueError("DeepSeek Harness .zstd logs need Python 3.14+ or the zstandard package.") from error
        stream = zstandard.ZstdDecompressor().stream_reader(raw, read_across_frames=True)
        decoding_error = zstandard.ZstdError
    else:
        stream = zstd.ZstdFile(raw, "rb")
        decoding_error = zstd.ZstdError
    try:
        with stream:
            yield stream
    except (decoding_error, EOFError) as error:
        raise OSError("Could not decompress the DeepSeek Harness log.") from error


def jsonl(path):
    with path.open("rb") as raw:
        decoder = zstd_stream(raw) if path.suffix.lower() == ".zstd" else closing(raw)
        with decoder as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", errors="replace") as stream:
            for number, line in enumerate(stream, 1):
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if isinstance(record, dict):
                    yield number, record


def blocks(content):
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    if isinstance(content, list):
        return [block for block in content if isinstance(block, dict)]
    return []


def message_text(content, skip_injected=False):
    return "\n".join(
        block["text"] for block in blocks(content)
        if block.get("type") in TEXT_TYPES and isinstance(block.get("text"), str)
        and not (skip_injected and block["text"].lstrip().startswith(INJECTED_PREFIXES))
    ).strip()


def bounded(text, limit):
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + "\n[... truncated ...]\n" + text[-half:]


def metadata(path):
    with closing(jsonl(path)) as records:
        for _, record in islice(records, 64):
            kind = record.get("type")
            header = record.get("header", record)
            if (isinstance(header, dict) and isinstance(header.get("version"), int)
                    and isinstance(header.get("id"), str) and "createdAt" in header):
                if header.get("origin") in ("subagent", "side"):
                    return None
                return "deepseek", header["id"], header.get("cwd")
            if "step_index" in record and kind in ("USER_INPUT", "PLANNER_RESPONSE", "SYSTEM_MESSAGE"):
                log_dir = path.parent
                session_id = log_dir.parent.parent.name if log_dir.parent.name == ".system_generated" else None
                return "antigravity", session_id, None
            if kind == "session_meta":
                payload = record.get("payload") or {}
                source = payload.get("source")
                if (payload.get("thread_source") in ("subagent", "guardian_review")
                        or source == "subagent"
                        or isinstance(source, dict) and "subagent" in source):
                    return None
                return ("codex", payload.get("id") or payload.get("session_id"),
                        payload.get("cwd"))
            if kind in ("user", "assistant") and "message" in record and record.get("cwd"):
                if record.get("isSidechain"):
                    continue
                return "claude", record.get("sessionId") or path.stem, record["cwd"]
    return None


def workspace_key(path):
    return os.path.normcase(os.path.realpath(path))


def session_info(path, identity):
    provider, session_id, workspace = identity
    path = path.resolve()
    modified = path.stat().st_mtime
    return {
        "provider": provider,
        "session_id": session_id,
        "workspace": workspace,
        "path": str(path),
        "modified_at": datetime.fromtimestamp(modified, timezone.utc).isoformat(),
    }


def file_uri_path(uri):
    url = urlsplit(uri)
    if url.scheme != "file":
        return None
    host = "" if url.netloc in ("", "localhost") else "//" + url.netloc
    return url2pathname(host + url.path)


def antigravity_sessions(home, target):
    gemini = home / ".gemini"
    for surface in ("antigravity", "antigravity-ide", "antigravity-cli"):
        root = gemini / surface
        database = root / "conversation_summaries.db"
        mapping = root / "cache" / "last_conversations.json"
        indexed = {}
        if database.is_file():
            try:
                with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
                    indexed = {key: uris for key, uris in db.execute(
                        "SELECT conversation_id, workspace_uris FROM conversation_summaries "
                        "WHERE parent_conversation_id IS NULL OR parent_conversation_id = ''"
                    )}
            except sqlite3.Error:
                pass  # Some versions provide only the CLI cache.
        workspaces = {}
        for session_id, uris in indexed.items():
            try:
                workspaces[session_id] = [path for uri in json.loads(uris)
                                          if (path := file_uri_path(uri))]
            except (TypeError, ValueError):
                continue
        if mapping.is_file():
            try:
                cache = json.loads(mapping.read_text(encoding="utf-8-sig"))
                for workspace, session_id in cache.items():
                    if isinstance(session_id, str) and (session_id not in indexed or not workspaces.get(session_id)):
                        workspaces.setdefault(session_id, []).append(workspace)
            except (AttributeError, OSError, ValueError):
                pass
        for session_id, paths in workspaces.items():
            if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", session_id):
                continue
            workspace = next((path for path in paths if workspace_key(path) == target), None)
            if not workspace:
                continue
            log_dir = root / "brain" / session_id / ".system_generated" / "logs"
            logs = [path for path in (log_dir / "transcript_full.jsonl", log_dir / "transcript.jsonl")
                    if path.is_file()]
            if logs:
                yield logs[0], ("antigravity", session_id, workspace)


def deepseek_logs(home):
    root = Path(os.environ.get("DSH_HOME") or home / ".dsh").expanduser() / "sessions"
    latest = {}
    for path in root.glob("*/*/session*.jsonl*"):
        match = DSH_LOG.fullmatch(path.name)
        if match and path.is_file():
            generation = int(match[1] or "0")
            try:
                modified = path.stat().st_mtime_ns
            except OSError:
                continue
            previous = latest.get(path.parent)
            if previous is None or (generation, modified) > previous[:2]:
                latest[path.parent] = generation, modified, path
    for _, _, path in latest.values():
        yield path


def discover(args):
    home = Path.home()
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude").expanduser()
    roots = {
        "codex": [(codex / "sessions", "**/rollout-*.jsonl"),
                  (codex / "archived_sessions", "rollout-*.jsonl")],
        "claude": [(claude / "projects", "*/*.jsonl")],
    }
    current_id = os.environ.get("CODEX_THREAD_ID", "").lower()
    target = workspace_key(args.workspace)
    candidates = []
    for provider, locations in roots.items():
        if args.provider and provider != args.provider:
            continue
        for root, pattern in locations:
            for path in root.glob(pattern):
                try:
                    identity = metadata(path)
                    if not identity:
                        continue
                    source, session_id, workspace = identity
                    if source != provider or not workspace or workspace_key(workspace) != target:
                        continue
                    log_id = (session_id or "").lower()
                    if source == "codex" and current_id and log_id == current_id:
                        continue
                    if args.session_id and log_id != args.session_id.lower():
                        continue
                    candidates.append(session_info(path, identity))
                except OSError:
                    continue  # A live log can disappear while being listed.
    if args.provider in (None, "antigravity"):
        for path, identity in antigravity_sessions(home, target):
            if not args.session_id or identity[1].lower() == args.session_id.lower():
                try:
                    candidates.append(session_info(path, identity))
                except OSError:
                    continue
    if args.provider in (None, "deepseek"):
        for path in deepseek_logs(home):
            try:
                identity = metadata(path)
            except OSError:
                continue
            except ValueError as error:
                if args.provider or args.session_id:
                    raise
                print(error, file=sys.stderr)
                break
            if identity and identity[0] == "deepseek" and identity[2] and workspace_key(identity[2]) == target:
                if not args.session_id or identity[1].lower() == args.session_id.lower():
                    try:
                        candidates.append(session_info(path, identity))
                    except OSError:
                        continue
    return sorted(candidates, key=lambda item: (item["modified_at"], item["path"]), reverse=True)


def codex_events(record):
    payload = record.get("payload") or {}
    kind = payload.get("type", "")
    if record.get("type") == "response_item":
        if kind == "message":
            role = payload.get("role")
            if role in ("user", "assistant"):
                text = message_text(payload.get("content"), skip_injected=role == "user")
                yield role, text, payload.get("phase")
        elif kind in ("function_call", "custom_tool_call", "tool_search_call"):
            yield "tool_call", payload.get("name") or kind, None
        elif kind in ("function_call_output", "custom_tool_call_output", "tool_search_output"):
            yield "tool_result", "", None
    elif record.get("type") == "event_msg":
        if kind == "user_message":
            yield "user_event", message_text(payload.get("message")), None
        elif kind == "agent_message":
            yield "assistant_event", message_text(payload.get("message")), payload.get("phase")
        elif kind in ("task_complete", "turn_complete", "turn_aborted"):
            yield "turn_status", kind, None


def claude_events(record):
    if record.get("isSidechain") or record.get("isCompactSummary") or record.get("isMeta"):
        return
    role = record.get("type")
    if role not in ("user", "assistant"):
        return
    content = (record.get("message") or {}).get("content")
    text = message_text(content, skip_injected=role == "user")
    if text:
        yield role, text, None
    for block in blocks(content):
        if block.get("type") == "tool_use":
            yield "tool_call", block.get("name") or "tool_use", None
        elif block.get("type") == "tool_result":
            result = "error" if block.get("is_error") else ""
            yield "tool_result", result, None


def antigravity_events(record):
    kind = record.get("type")
    source = record.get("source")
    status = record.get("status") or ""
    if kind == "USER_INPUT" and source == "USER_EXPLICIT":
        text = message_text(record.get("content"))
        if text.startswith("<USER_REQUEST>"):
            text = text[len("<USER_REQUEST>"):].partition("</USER_REQUEST>")[0].strip()
        yield "user", text, None
        if not text and status in ("CLEARED", "ERROR", "CANCELLED"):
            yield "turn_status", f"USER_INPUT: {status}", None
    elif kind == "PLANNER_RESPONSE" and source == "MODEL":
        yield "assistant", message_text(record.get("content")), None
        for call in record.get("tool_calls") or []:
            if isinstance(call, dict) and call.get("name"):
                yield "tool_call", call["name"], None
    elif kind == "ERROR_MESSAGE" or status in ("ERROR", "CLEARED", "CANCELLED"):
        yield "turn_status", f"{kind}: {status or 'ERROR'}", None


def deepseek_events(record):
    kind = record.get("type")
    data = record.get("data") or {}
    if kind in ("user/message", "assistant/message", "tool/result"):
        if record.get("surfaceOp", "append") != "append":
            return
        message = data.get("message", data)
        if kind == "user/message":
            source = message.get("source")
            if source is None or source == "user" or isinstance(source, dict) and source.get("kind") == "user":
                yield "user", message_text(message.get("content")), None
        elif kind == "assistant/message":
            yield "assistant", message_text(message.get("content")), None
            if data.get("interrupted"):
                yield "turn_status", "interrupted", None
        else:
            yield "tool_result", "error" if message.get("isError") else "", None
    elif kind == "tool/call":
        yield "tool_call", data.get("name") or "tool/call", None
    elif kind == "turn/end":
        reason = data.get("reason") or ""
        yield "turn_status", reason.get("kind", "turn/end") if isinstance(reason, dict) else reason, None


EVENT_READERS = {
    "codex": codex_events,
    "claude": claude_events,
    "antigravity": antigravity_events,
    "deepseek": deepseek_events,
}


def recent_turns(path, provider, count):
    extract = EVENT_READERS[provider]
    turns = deque(maxlen=count)
    previous_message = None
    for line_number, record in jsonl(path):
        for kind, text, phase in extract(record):
            if kind in ("user", "user_event", "assistant", "assistant_event"):
                role = kind.replace("_event", "")
                if not text:
                    continue
                duplicate = (kind == "user_event" and previous_message == ("user", text)
                             or kind == "user" and previous_message == ("user_event", text)
                             or kind == "assistant_event" and previous_message == ("assistant", text)
                             or kind == "assistant" and previous_message == ("assistant_event", text))
                if duplicate:
                    # The response item can supply a phase missing from the duplicate event.
                    if role == "assistant" and phase and turns and turns[-1]["events"]:
                        last = turns[-1]["events"][-1]
                        if last["type"] == "assistant":
                            last["phase"] = phase
                    previous_message = None
                    continue
                previous_message = (kind, text)
                if role == "user":
                    turns.append({
                        "user_line": line_number,
                        "user": bounded(text, TEXT_LIMIT),
                        "events": deque(maxlen=EVENT_LIMIT),
                        "omitted_events": 0,
                    })
                    continue
                kind = role
            else:
                previous_message = None
            if turns:
                event = {"line": line_number, "type": kind}
                if text:
                    event["text"] = bounded(text, 3_000)
                if phase:
                    event["phase"] = phase
                if len(turns[-1]["events"]) == EVENT_LIMIT:
                    turns[-1]["omitted_events"] += 1
                turns[-1]["events"].append(event)

    for turn in turns:
        turn["events"] = list(turn["events"])
    return list(turns)


def read_file(path, turns):
    path = path.expanduser().resolve()
    suffix = path.suffix.lower()
    if suffix in (".md", ".txt"):
        with path.open("rb") as stream:
            size = stream.seek(0, os.SEEK_END)
            offset = max(0, size - 4 * TEXT_LIMIT)
            stream.seek(offset)
            text = stream.read(4 * TEXT_LIMIT).decode("utf-8-sig", errors="replace")
        return {"provider": "export", "path": str(path), "tail": text[-TEXT_LIMIT:],
                "truncated": offset > 0 or len(text) > TEXT_LIMIT}
    identity = metadata(path) if suffix == ".jsonl" or path.name.lower().endswith(".jsonl.zstd") else None
    if not identity:
        raise ValueError("Unrecognized transcript. Supply a supported JSONL, DeepSeek .jsonl.zstd, or UTF-8 .md/.txt export.")
    return read_candidate(session_info(path, identity), turns)


def read_candidate(candidate, turns):
    items = recent_turns(Path(candidate["path"]), candidate["provider"], turns)
    return {**candidate, "turns": items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--provider", choices=EVENT_READERS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--session-id", help="Select an exact session ID in the workspace.")
    mode.add_argument("--file", type=Path, help="Read an explicitly selected local transcript.")
    mode.add_argument("--list", action="store_true", help="List up to 10 workspace sessions without messages.")
    parser.add_argument("--turns", type=int, choices=range(1, 6), default=1)
    args = parser.parse_args()
    if args.file and args.provider:
        parser.error("--file detects its format automatically and cannot be combined with --provider.")
    try:
        if args.file:
            result = read_file(args.file, args.turns)
            if result.get("turns") == []:
                raise ValueError("The transcript has no readable user turn.")
        else:
            candidates = discover(args)
            if args.list:
                result = {"sessions": candidates[:10]}
            else:
                for candidate in candidates:
                    try:
                        result = read_candidate(candidate, args.turns)
                    except OSError:
                        continue
                    if result["turns"]:
                        break
                else:
                    raise ValueError("No readable session matches the workspace and filters. Check --list or specify --file.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
