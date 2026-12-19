#!/usr/bin/env python3
"""
Guild Roster Manager (GRM) - Automated Localization & Audit Tool (v3)
- Live streaming progress counter (X/40 strings), elapsed timer, and overall progress bar.
- Disables heavy reasoning/thinking overhead for 5x-10x faster translation batches.
- Saves target .lua file after EVERY batch (100% Ctrl+C safe at any moment!).
- Safe Mode by default: skips writing translations that fail token checks or exceed UI width.
"""

import argparse
import json
import os
import re
import shutil
import sys
import threading
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# =====================================================================
# CONFIGURATION & WOW GLOSSARIES
# =====================================================================

TARGET_LANGUAGES: Dict[str, Dict[str, str]] = {
    "German": {
        "name": "German (deDE)",
        "glossary": (
            "Alt = Twink, Main = Main, UI = UI, Sync = Sync, Log = Log, Lvl = Lvl, "
            "Guild Roster = Gildenliste, Officer = Offizier, Officer's Note = Offiziersnotiz, "
            "Public Note = Öffentl. Notiz / Notiz, Kick = Kicken, Ban = Bannen, "
            "Promote = Befördern, Demote = Degradieren, Realm = Realm, Guild Rep = Gildenruf."
        ),
    },
    "French": {
        "name": "French (frFR)",
        "glossary": (
            "Alt = Reroll / Alt, Main = Main, UI = UI, Sync = Sync, Log = Log / Journal, Lvl = Niv, "
            "Guild Roster = Effectif / Liste, Officer = Officier, Officer's Note = Note d'officier, "
            "Public Note = Note publique, Kick = Exclure, Ban = Bannir, "
            "Promote = Promouvoir, Demote = Rétrograder, Realm = Royaume, HourBreak = 'h'."
        ),
    },
    "SpanishEU": {
        "name": "European Spanish (esES)",
        "glossary": (
            "Alt = Alter, Main = Main, UI = IU / UI, Sync = Sinc / Sync, Log = Registro / Log, Lvl = Niv, "
            "Guild = Hermandad, Guild Roster = Lista de hermandad, Officer = Oficial, "
            "Officer's Note = Nota de oficial, Public Note = Nota pública, Kick = Expulsar, "
            "Ban = Vetar / Ban, Promote = Ascender, Demote = Degradar, Realm = Reino."
        ),
    },
    "SpanishMX": {
        "name": "Latin American Spanish (esMX)",
        "glossary": (
            "Alt = Alter, Main = Main, UI = IU / UI, Sync = Sinc / Sync, Log = Registro / Log, Lvl = Niv, "
            "Guild = Hermandad, Guild Roster = Lista de hermandad, Officer = Oficial, "
            "Officer's Note = Nota de oficial, Public Note = Nota pública, Kick = Expulsar, "
            "Ban = Vetar / Ban, Promote = Ascender, Demote = Degradar, Realm = Reino."
        ),
    },
    "Italian": {
        "name": "Italian (itIT)",
        "glossary": (
            "Alt = Alt, Main = Main, UI = UI, Sync = Sync / Sinc, Log = Log / Registro, Lvl = Liv, "
            "Guild = Gilda, Guild Roster = Elenco gilda, Officer = Ufficiale, "
            "Officer's Note = Nota ufficiale, Public Note = Nota pubblica, Kick = Espelli, "
            "Ban = Banna, Promote = Promuovi, Demote = Degrada, Realm = Reame."
        ),
    },
    "Portuguese": {
        "name": "European Portuguese (ptPT)",
        "glossary": (
            "Alt = Alt, Main = Main, UI = UI / IU, Sync = Sync / Sinc, Log = Registo / Log, Lvl = Nív, "
            "Guild = Guilda, Guild Roster = Membros, Officer = Oficial, "
            "Officer's Note = Nota de oficial, Public Note = Nota pública, Kick = Expulsar, "
            "Ban = Banir, Promote = Promover, Demote = Despromover, Realm = Reino."
        ),
    },
    "PortugueseBR": {
        "name": "Brazilian Portuguese (ptBR)",
        "glossary": (
            "Alt = Alt, Main = Main, UI = UI / IU, Sync = Sync / Sinc, Log = Log / Registro, Lvl = Nív, "
            "Guild = Guilda, Guild Roster = Membros, Officer = Oficial, "
            "Officer's Note = Nota do oficial, Public Note = Nota pública, Kick = Expulsar, "
            "Ban = Banir, Promote = Promover, Demote = Rebaixar, Realm = Reino."
        ),
    },
    "Russian": {
        "name": "Russian (ruRU)",
        "glossary": (
            "Alt = Альт / Твинк, Main = Мейн, UI = ИП / UI, Sync = Синхр., Log = Лог / Журнал, Lvl = Ур., "
            "Guild = Гильдия, Guild Roster = Состав, Officer = Офицер, "
            "Officer's Note = Офиц. заметка, Public Note = Заметка, Kick = Исключить, "
            "Ban = Бан, Promote = Повысить, Demote = Понизить, Right-Click = ПКМ, Left-Click = ЛКМ."
        ),
    },
    "Korean": {
        "name": "Korean (koKR)",
        "glossary": (
            "Alt = 부캐, Main = 본캐, UI = UI, Sync = 동기화, Log = 로그 / 기록, Lvl = 레벨, "
            "Guild = 길드, Guild Roster = 길드 명단, Officer = 관리자, "
            "Officer's Note = 관리자 쪽지, Public Note = 길드원 쪽지, Kick = 추방, "
            "Ban = 차단, Promote = 진급, Demote = 강등, Realm = 서버."
        ),
    },
    "MandarinCN": {
        "name": "Simplified Chinese (zhCN)",
        "glossary": (
            "Alt = 小号, Main = 大号, UI = 界面 / UI, Sync = 同步, Log = 日志, Lvl = 等级, "
            "Guild = 公会, Guild Roster = 公会名单, Officer = 官员, "
            "Officer's Note = 官员备注, Public Note = 公众备注, Kick = 踢出, "
            "Ban = 封禁, Promote = 提升, Demote = 降级, Realm = 服务器."
        ),
    },
    "MandarinTW": {
        "name": "Traditional Chinese (zhTW)",
        "glossary": (
            "Alt = 分身, Main = 本尊, UI = 介面 / UI, Sync = 同步, Log = 日誌, Lvl = 等級, "
            "Guild = 公會, Guild Roster = 公會名單, Officer = 幹部, "
            "Officer's Note = 幹部註記, Public Note = 公會註記, Kick = 踢出, "
            "Ban = 封鎖, Promote = 晉升, Demote = 降階, Realm = 伺服器."
        ),
    },
    "Dutch": {
        "name": "Dutch (nlNL)",
        "glossary": (
            "Alt = Alt, Main = Main, UI = UI, Sync = Sync, Log = Log, Lvl = Lvl, "
            "Guild = Gilde, Guild Roster = Ledenlijst, Officer = Officier, "
            "Officer's Note = Officiersnotitie, Public Note = Publieke notitie, "
            "Kick = Kicken, Ban = Verbannen, Promote = Promoveren, Demote = Degraderen."
        ),
    },
    "Danish": {
        "name": "Danish (daDK)",
        "glossary": (
            "Alt = Alt, Main = Main, UI = UI, Sync = Sync, Log = Log, Lvl = Lvl, "
            "Guild = Guild / Klan, Guild Roster = Medlemsliste, Officer = Officer, "
            "Officer's Note = Officersnote, Public Note = Offentlig note, "
            "Kick = Smid ud, Ban = Udeluk, Promote = Forfrem, Demote = Degrader."
        ),
    },
}

DO_NOT_TRANSLATE_KEYS = {
    "/XXXX",
    "/YYYY",
    "{num} {custom1}",
}

SPLIT_SENTENCE_KEYS = {
    "Before Scan Timer",
    "After Scan Timer",
    "Before Inactive Timer",
    "After Inactive Timer",
    "Before Auto Trigger",
    "After Auto Trigger",
}

STRICT_TOKENS_REGEX = re.compile(r"(\{name\}|\{name2\}|\{num\}|\{custom1\}|\{custom2\})")
COLOR_CODE_REGEX = re.compile(r"(\|[cC][0-9a-fA-F]{8}|\|[rR])")
ENTRY_LINE_RE = re.compile(r'^(\s*)GRM_L\[\s*"((?:[^"\\]|\\.)*)"\s*\]\s*=\s*(.+?)\s*$')
FUNC_HEADER_RE = re.compile(r"^(\s*GRML\.)([A-Za-z]+)(\s*=\s*function\s*\(\).*)$")
STREAM_ID_RE = re.compile(r'"id"\s*:\s*\d+')


@dataclass
class TemplateLine:
    line_type: str  # "RAW", "FUNC_HEADER", "ENTRY"
    raw_text: str
    indent: str = ""
    raw_key: str = ""
    occurrence: int = 1
    eng_raw_val: str = ""
    eng_is_global: bool = False
    eng_source_text: str = ""
    has_semicolon: bool = False
    inline_comment: str = ""


@dataclass
class GlobalProgress:
    total_to_translate: int = 0
    completed_so_far: int = 0
    start_time: float = 0.0
    current_lang_idx: int = 1
    total_langs: int = 1


class TranslationItem(BaseModel):
    id: int = Field(description="The exact numeric ID from the input prompt.")
    translation: str = Field(description="The concise localized string in the target language.")


class TranslationBatchResponse(BaseModel):
    items: List[TranslationItem]


# =====================================================================
# HELPER FUNCTIONS FOR LUA STRINGS & FORMATTING
# =====================================================================

def format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:d}h {m:02d}m {s:02d}s"
    return f"{m:02d}m {s:02d}s"


def split_lua_value_and_comment(rhs: str) -> Tuple[str, bool, str]:
    in_quotes = False
    escape = False
    val_end_idx = len(rhs)
    comment_str = ""

    for i, ch in enumerate(rhs):
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_quotes = not in_quotes
            continue
        if not in_quotes and rhs[i:i+2] == "--":
            val_end_idx = i
            comment_str = rhs[i:]
            break

    val_part = rhs[:val_end_idx].strip()
    has_semi = False
    if val_part.endswith(";"):
        has_semi = True
        val_part = val_part[:-1].strip()

    return val_part, has_semi, comment_str


def unescape_lua_string(raw_inner: str) -> str:
    out = []
    i = 0
    n = len(raw_inner)
    while i < n:
        if raw_inner[i] == "\\" and i + 1 < n:
            nxt = raw_inner[i + 1]
            if nxt == "n":
                out.append("\n")
            elif nxt == '"':
                out.append('"')
            elif nxt == "'":
                out.append("'")
            elif nxt == "\\":
                out.append("\\")
            else:
                out.append("\\" + nxt)
            i += 2
        else:
            out.append(raw_inner[i])
            i += 1
    return "".join(out)


def escape_lua_string(py_str: str) -> str:
    s = py_str.replace("\\", "\\\\")
    s = s.replace('"', '\\"')
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")
    return s


# =====================================================================
# PARSING ENGLISH TEMPLATE & TARGET FILES
# =====================================================================

def parse_english_template(english_path: Path) -> Tuple[List[TemplateLine], List[str]]:
    lines = english_path.read_text(encoding="utf-8-sig").splitlines()
    template: List[TemplateLine] = []
    key_counts: Dict[str, int] = {}
    duplicates: List[str] = []

    for line in lines:
        func_match = FUNC_HEADER_RE.match(line)
        if func_match:
            template.append(TemplateLine(line_type="FUNC_HEADER", raw_text=line))
            continue

        entry_match = ENTRY_LINE_RE.match(line)
        if entry_match:
            indent, raw_key, rhs = entry_match.groups()
            val_part, has_semi, comment = split_lua_value_and_comment(rhs)
            norm_key = unescape_lua_string(raw_key)

            occ = key_counts.get(raw_key, 0) + 1
            key_counts[raw_key] = occ
            if occ > 1:
                duplicates.append(norm_key)
                if norm_key != "May":
                    continue

            is_global = False
            if val_part == "true":
                source_text = norm_key
            elif val_part.startswith('"') and val_part.endswith('"'):
                source_text = unescape_lua_string(val_part[1:-1])
            else:
                is_global = True
                source_text = val_part

            template.append(
                TemplateLine(
                    line_type="ENTRY",
                    raw_text=line,
                    indent=indent,
                    raw_key=raw_key,
                    occurrence=occ,
                    eng_raw_val=val_part,
                    eng_is_global=is_global,
                    eng_source_text=source_text,
                    has_semicolon=has_semi,
                    inline_comment=comment,
                )
            )
        else:
            template.append(TemplateLine(line_type="RAW", raw_text=line))

    return template, duplicates


def parse_target_file(target_path: Path) -> Tuple[Dict[Tuple[str, int], str], Dict[str, str], List[str]]:
    if not target_path.exists():
        return {}, {}, []

    lines = target_path.read_text(encoding="utf-8-sig").splitlines()
    occ_map: Dict[Tuple[str, int], str] = {}
    fallback_map: Dict[str, str] = {}
    key_counts: Dict[str, int] = {}

    last_end_idx = -1
    for idx, line in enumerate(lines):
        if line.strip() == "end":
            last_end_idx = idx

        entry_match = ENTRY_LINE_RE.match(line)
        if entry_match:
            _, raw_key, rhs = entry_match.groups()
            val_part, _, _ = split_lua_value_and_comment(rhs)
            norm_key = unescape_lua_string(raw_key)

            occ = key_counts.get(norm_key, 0) + 1
            key_counts[norm_key] = occ

            if val_part.startswith('"') and val_part.endswith('"'):
                trans_val = unescape_lua_string(val_part[1:-1])
                occ_map[(norm_key, occ)] = trans_val
                fallback_map[norm_key] = trans_val

    footer_lines: List[str] = []
    if last_end_idx != -1 and last_end_idx + 1 < len(lines):
        footer_lines = lines[last_end_idx + 1:]
        while footer_lines and not footer_lines[0].strip():
            footer_lines.pop(0)
        while footer_lines and not footer_lines[-1].strip():
            footer_lines.pop()

    return occ_map, fallback_map, footer_lines


# =====================================================================
# VALIDATION & VISUAL WIDTH CALCULATION
# =====================================================================

def validate_translation(eng_str: str, trans_str: str, is_existing_human: bool = False) -> List[str]:
    issues = []

    eng_tokens = sorted(STRICT_TOKENS_REGEX.findall(eng_str))
    trans_tokens = sorted(STRICT_TOKENS_REGEX.findall(trans_str))
    if eng_tokens != trans_tokens:
        if is_existing_human and eng_tokens == ["{num}"] and trans_tokens == []:
            pass
        elif is_existing_human and eng_tokens == ["{name}", "{num}"] and trans_tokens == ["{name}"]:
            pass
        else:
            issues.append(f"Token mismatch: expected {eng_tokens}, got {trans_tokens}")

    all_braces = re.findall(r"\{[^}]+\}", trans_str)
    for b in all_braces:
        if b not in ("{name}", "{name2}", "{num}", "{custom1}", "{custom2}") and "{rank}" not in eng_str:
            issues.append(f"Invalid placeholder '{b}' (must remain exact English token)")

    eng_colors = [c.upper() for c in COLOR_CODE_REGEX.findall(eng_str)]
    trans_colors = [c.upper() for c in COLOR_CODE_REGEX.findall(trans_str)]
    if not is_existing_human and sorted(eng_colors) != sorted(trans_colors):
        issues.append(f"Color code mismatch: expected {eng_colors}, got {trans_colors}")

    if re.search(r"\|\s+[cCrR]", trans_str):
        issues.append("Malformed WoW color code with spaces after '|'")

    return issues


def strip_invisible_wow_codes(text: str) -> str:
    s = COLOR_CODE_REGEX.sub("", text)
    s = s.replace("{name}", "PlayerName").replace("{name2}", "PlayerTwo")
    s = s.replace("{num}", "99")
    return s


def estimate_visual_width(text: str) -> float:
    clean = strip_invisible_wow_codes(text)
    lines = clean.split("\n")
    max_w = 0.0

    for line in lines:
        w = 0.0
        for ch in line:
            ea = unicodedata.east_asian_width(ch)
            if ea in ("W", "F"):
                w += 1.65
            elif ch in "ilI1|.,!':; ":
                w += 0.55
            elif ch in "mwMW@%":
                w += 1.35
            else:
                w += 1.0
        if w > max_w:
            max_w = w
    return max_w


def is_ui_width_violation(norm_key: str, eng_str: str, trans_str: str) -> Tuple[bool, float, float, int]:
    if norm_key in SPLIT_SENTENCE_KEYS:
        return False, 0.0, 0.0, 0

    eng_w = estimate_visual_width(eng_str)
    trans_w = estimate_visual_width(trans_str)
    if eng_w <= 0:
        return False, eng_w, trans_w, 0

    ratio = trans_w / eng_w
    growth_pct = int((ratio - 1.0) * 100)
    diff = trans_w - eng_w

    if eng_w <= 6.0 and ratio > 1.45 and diff > 3.0:
        return True, eng_w, trans_w, growth_pct

    if 6.0 < eng_w <= 25.0 and ratio > 1.30 and diff > 4.5:
        return True, eng_w, trans_w, growth_pct

    return False, eng_w, trans_w, growth_pct


# =====================================================================
# LIVE STREAMING GEMINI TRANSLATOR WITH REAL-TIME COUNTER
# =====================================================================

def sleep_with_countdown(seconds: float, prefix_msg: str) -> None:
    """Shows a live countdown timer in the terminal while waiting between retries or batches."""
    end_t = time.time() + seconds
    while True:
        rem = end_t - time.time()
        if rem <= 0:
            break
        sys.stdout.write(f"\r{prefix_msg} ({rem:.1f}s remaining)...   ")
        sys.stdout.flush()
        time.sleep(min(0.2, rem))
    sys.stdout.write("\r" + " " * (len(prefix_msg) + 28) + "\r")
    sys.stdout.flush()

class DailyQuotaExhaustedError(Exception):
    """Raised when the Gemini API returns a 429 Daily Quota limit so we can save and exit immediately."""
    pass

def translate_batch_with_gemini(
    client: genai.Client,
    model_name: str,
    lang_key: str,
    batch: List[Tuple[int, str, str, str]],
    batch_num: int,
    total_batches: int,
    g_prog: GlobalProgress,
    thinking_level: str = "LOW",  # Options: MINIMAL, LOW, MEDIUM, HIGH
) -> Dict[int, str]:
    lang_info = TARGET_LANGUAGES[lang_key]
    target_name = lang_info["name"]
    glossary = lang_info["glossary"]
    batch_len = len(batch)

    system_instruction = f"""You are an expert World of Warcraft UI localizer translating 'Guild Roster Manager' (GRM) from English into {target_name}.

STRICT UI & BREVITY RULES (CRITICAL!):
1. SHORTHAND & ACRONYMS: If the English text is a gamer acronym, shorthand, or profession abbreviation (e.g., `UI`, `Sync`, `Log`, `Lvl`, `M+`, `GC`, `MOTD`, `AFK`, `BS`, `LW`, `Alc`, `Herb`, `Mine`, `TL`, `Eng`, `Ench`, `Skin`, `JC`, `Insc`, `Prof`, `Opt`), KEEP IT ULTRA-SHORT (same acronym or a 2-4 letter abbreviation in {target_name}). NEVER expand an abbreviation into a full formal word!
2. UI BUTTONS & HEADERS (< 25 chars): Space on WoW buttons, tabs, and column headers is extremely tight! Your translation MUST be approximately the same character length or shorter than the English text. Use natural abbreviations (e.g., in Russian use 'ПКМ'/'ЛКМ' for Right-Click/Left-Click, 'Синхр.' for Sync, 'Ур.' for Lvl) if the full phrase is >25% longer than English.
3. PRESERVE PLACEHOLDERS EXACTLY: Never translate or alter `{{name}}`, `{{name2}}`, `{{num}}`, `{{custom1}}`, or `{{custom2}}`.
4. EXCEPTION FOR `{{rank}}`: The tag `{{rank}}` is a user-typed bracket tag for demotion notes. DO translate the word 'rank' inside `{{rank}}` to match {target_name} (e.g., `{{rang}}` in German, `{{rango}}` in Spanish).
5. PRESERVE WOW COLOR CODES & NEWLINES: Keep `|CFFE6CC7F`, `|cffff0000`, `|r`, etc. (with NO spaces after `|`), and line breaks (`\\n`) in their exact logical positions.
6. WOW TERMINOLOGY GLOSSARY ({target_name}):
   {glossary}
7. SLASH COMMANDS: Single lowercase command words (like 'dead', 'audit', 'help', 'prof', 'altlimit') must be translated as a single lowercase word with no spaces.
"""

    prompt_lines = [f"Translate these items into {target_name} (keep short UI strings within the target max length!):\n"]
    for item_id, key_name, eng_text, comment in batch:
        ctx = f" [Context: {comment}]" if comment else ""
        key_ctx = f" [Key: {key_name}]" if key_name != eng_text else ""
        len_hint = f" [MaxChars: ~{int(len(eng_text) * 1.25)}]" if len(eng_text) <= 25 else ""
        escaped_eng = eng_text.replace("\n", "\\n")
        prompt_lines.append(f"ID {item_id}:{len_hint}{key_ctx}{ctx} {escaped_eng}")

    prompt_text = "\n".join(prompt_lines)

    use_custom_thinking = True
    max_retries = 4

    for attempt in range(1, max_retries + 1):
        stream_state = {
            "items_done": 0,
            "active": True,
            "phase": f"Thinking ({thinking_level})" if use_custom_thinking else "Waiting for API",
            "start_ts": time.time(),
        }

        def live_ticker():
            spin_chars = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
            s_idx = 0
            while stream_state["active"]:
                elapsed = time.time() - stream_state["start_ts"]
                total_elapsed = format_duration(time.time() - g_prog.start_time)
                done_in_batch = min(stream_state["items_done"], batch_len)
                overall_done = g_prog.completed_so_far + done_in_batch
                overall_total = max(1, g_prog.total_to_translate)
                pct = (overall_done / overall_total) * 100.0

                retry_tag = f" (Retry {attempt}/{max_retries})" if attempt > 1 else ""
                spin = spin_chars[s_idx % len(spin_chars)]
                s_idx += 1

                status_line = (
                    f"\r  {spin} [{lang_key} {g_prog.current_lang_idx}/{g_prog.total_langs}] "
                    f"Batch {batch_num}/{total_batches}{retry_tag} | "
                    f"{done_in_batch:>2}/{batch_len} strings ({stream_state['phase']}) | "
                    f"{elapsed:>4.1f}s | "
                    f"Overall: {overall_done}/{g_prog.total_to_translate} ({pct:.1f}%) [{total_elapsed}]   "
                )
                sys.stdout.write(status_line)
                sys.stdout.flush()
                time.sleep(0.15)

        ticker_thread = threading.Thread(target=live_ticker, daemon=True)
        ticker_thread.start()

        try:
            cfg_kwargs = dict(
                system_instruction=system_instruction,
                temperature=0.15,
                response_mime_type="application/json",
                response_schema=TranslationBatchResponse,
            )
            if use_custom_thinking and thinking_level:
                level_enum = getattr(types.ThinkingLevel, thinking_level.upper(), types.ThinkingLevel.LOW)
                cfg_kwargs["thinking_config"] = types.ThinkingConfig(
                    thinking_level=level_enum
                )

            config = types.GenerateContentConfig(**cfg_kwargs)

            accumulated_json = []
            response_stream = client.models.generate_content_stream(
                model=model_name,
                contents=prompt_text,
                config=config,
            )

            for chunk in response_stream:
                chunk_text = getattr(chunk, "text", None)
                if chunk_text:
                    stream_state["phase"] = "Streaming"
                    accumulated_json.append(chunk_text)
                    full_so_far = "".join(accumulated_json)
                    stream_state["items_done"] = len(STREAM_ID_RE.findall(full_so_far))

            stream_state["active"] = False
            ticker_thread.join()

            raw_json_str = "".join(accumulated_json).strip()
            parsed = TranslationBatchResponse.model_validate_json(raw_json_str)

            result_map: Dict[int, str] = {}
            if parsed and parsed.items:
                for item in parsed.items:
                    clean_trans = item.translation.replace("\\n", "\n")
                    result_map[item.id] = clean_trans

            elapsed = time.time() - stream_state["start_ts"]
            g_prog.completed_so_far += len(result_map)
            overall_pct = (g_prog.completed_so_far / max(1, g_prog.total_to_translate)) * 100.0
            total_elapsed = format_duration(time.time() - g_prog.start_time)

            sys.stdout.write(
                f"\r  [✓] [{lang_key} {g_prog.current_lang_idx}/{g_prog.total_langs}] "
                f"Batch {batch_num}/{total_batches} | "
                f"{len(result_map)}/{batch_len} strings complete in {elapsed:.1f}s | "
                f"Overall: {g_prog.completed_so_far}/{g_prog.total_to_translate} ({overall_pct:.1f}%) [{total_elapsed}]      \n"
            )
            sys.stdout.flush()
            return result_map

        except Exception as e:
            stream_state["active"] = False
            ticker_thread.join()
            err_msg = str(e)

            if use_custom_thinking and ("thinking" in err_msg.lower() or "400" in err_msg):
                use_custom_thinking = False
                sys.stdout.write(f"\r  [i] Model requires default thinking config; adjusting and retrying immediately...\n")
                sys.stdout.flush()
                continue

            if "402" in err_msg or "prepayment credits are depleted" in err_msg.lower():
                raise DailyQuotaExhaustedError("AI Studio Prepay balance is $0 (HTTP 402). Add funds at https://aistudio.google.com/billing.")
            
            if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                is_daily_limit = (
                    "per day" in err_msg.lower()
                    or "PerDay" in err_msg
                    or "free_tier_requests" in err_msg
                )
                retry_match = re.search(r"Please retry in ([0-9a-zA-Z\.]+)", err_msg)
                limit_match = re.search(r"limit:\s*(\d+)", err_msg)
                wait_str = retry_match.group(1) if retry_match else "unknown time"
                limit_str = f" (Daily Free Tier Limit: {limit_match.group(1)} requests/day)" if limit_match else ""

                if is_daily_limit:
                    raise DailyQuotaExhaustedError(
                        f"Daily API Quota Exhausted for model '{model_name}'{limit_str}.\n"
                        f"             Google API says: Please retry in {wait_str}.\n"
                        f"             Tip: Increase --batch-size to 150, switch --model, or use your paid key with Pro credits."
                    )

            sys.stdout.write(f"\n  [!] API Error on Batch {batch_num}/{total_batches} (Attempt {attempt}/{max_retries}): {err_msg}\n")
            sys.stdout.flush()

            if attempt < max_retries:
                sleep_time = 6 * attempt
                sleep_with_countdown(sleep_time, f"      Waiting to retry Batch {batch_num}/{total_batches}")
            else:
                print(f"  [X] Batch {batch_num} failed after {max_retries} attempts. Leaving these {batch_len} items as `= true` for next run.")
                return {}

    return {}


# =====================================================================
# FILE BUILDER & INCREMENTAL CHECKPOINT SAVER
# =====================================================================

def build_and_save_target_file(
    lang_key: str,
    target_path: Path,
    template: List[TemplateLine],
    resolved_translations: Dict[int, str],
    is_newly_generated: Dict[int, bool],
    footer_lines: List[str],
    override_width: bool,
    write_to_disk: bool = True,
) -> Tuple[int, List[Dict], List[Dict], List[Tuple]]:
    """
    Rebuilds the target .lua file content from the master template + current resolved translations.
    Can be called after EVERY batch so progress is checkpointed to disk immediately!
    """
    newly_accepted_count = 0
    skipped_ai_translations = []
    existing_token_warnings = []
    existing_ui_overflow = []
    output_lines: List[str] = []

    for idx, tline in enumerate(template):
        if tline.line_type == "RAW":
            output_lines.append(tline.raw_text)
        elif tline.line_type == "FUNC_HEADER":
            new_header = FUNC_HEADER_RE.sub(rf"\1{lang_key}\3", tline.raw_text)
            output_lines.append(new_header)
        elif tline.line_type == "ENTRY":
            norm_key = unescape_lua_string(tline.raw_key)

            if tline.eng_is_global:
                val_out = tline.eng_raw_val
            elif idx in resolved_translations:
                trans_str = resolved_translations[idx]
                is_new = is_newly_generated.get(idx, False)

                token_issues = validate_translation(
                    tline.eng_source_text, trans_str, is_existing_human=(not is_new)
                )
                width_violation, eng_w, trans_w, growth_pct = is_ui_width_violation(
                    norm_key, tline.eng_source_text, trans_str
                )

                if is_new:
                    if token_issues or (width_violation and not override_width):
                        reason = "; ".join(token_issues) if token_issues else f"UI Width +{growth_pct}% ({eng_w:.1f} -> {trans_w:.1f})"
                        skipped_ai_translations.append({
                            "key": norm_key,
                            "eng": tline.eng_source_text,
                            "proposed": trans_str,
                            "reason": reason,
                        })
                        val_out = "true"
                    else:
                        val_out = f'"{escape_lua_string(trans_str)}"'
                        newly_accepted_count += 1
                else:
                    if token_issues:
                        existing_token_warnings.append({
                            "key": norm_key,
                            "eng": tline.eng_source_text,
                            "trans": trans_str,
                            "issues": token_issues,
                        })
                    if width_violation:
                        existing_ui_overflow.append(
                            (norm_key, tline.eng_source_text, trans_str, eng_w, trans_w, growth_pct)
                        )
                    val_out = f'"{escape_lua_string(trans_str)}"'
            else:
                val_out = "true"

            semi_str = ";" if tline.has_semicolon else ""
            if tline.inline_comment:
                line_out = f'{tline.indent}GRM_L["{tline.raw_key}"] = {val_out}{semi_str}    {tline.inline_comment}'
            else:
                line_out = f'{tline.indent}GRM_L["{tline.raw_key}"] = {val_out}{semi_str}'
            output_lines.append(line_out)

    if footer_lines:
        output_lines.append("")
        output_lines.extend(footer_lines)
    output_lines.append("")

    if write_to_disk:
        target_path.write_text("\n".join(output_lines), encoding="utf-8")

    return newly_accepted_count, skipped_ai_translations, existing_token_warnings, existing_ui_overflow


# =====================================================================
# MAIN PROCESSING PIPELINE PER LANGUAGE
# =====================================================================

def prepare_language_queue(
    lang_key: str,
    locales_dir: Path,
    template: List[TemplateLine],
) -> Tuple[Path, Dict[int, str], List[Tuple[int, str, str, str]], List[str], int, int]:
    """Pre-scans a language file so we can calculate the exact global string count before starting."""
    target_path = locales_dir / f"{lang_key}.lua"
    occ_map, fallback_map, footer_lines = parse_target_file(target_path)

    resolved_translations: Dict[int, str] = {}
    to_translate_queue: List[Tuple[int, str, str, str]] = []
    existing_count = 0
    missing_count = 0

    for idx, tline in enumerate(template):
        if tline.line_type != "ENTRY" or tline.eng_is_global:
            continue

        norm_key = unescape_lua_string(tline.raw_key)

        if norm_key == "24HR_Notation" and (norm_key, tline.occurrence) not in occ_map and norm_key not in fallback_map:
            resolved_translations[idx] = ""
            existing_count += 1
            continue
        if norm_key == "HourBreak" and (norm_key, tline.occurrence) not in occ_map and norm_key not in fallback_map:
            resolved_translations[idx] = "h" if lang_key == "French" else ":"
            existing_count += 1
            continue

        existing_val = occ_map.get((norm_key, tline.occurrence))
        if existing_val is None and tline.occurrence == 1:
            existing_val = fallback_map.get(norm_key)
        elif existing_val is None and tline.occurrence > 1 and norm_key != "May":
            existing_val = fallback_map.get(norm_key)

        if existing_val is not None:
            # Preserves existing custom values (including "/грм" for "/XXXX")!
            resolved_translations[idx] = existing_val
            existing_count += 1
        else:
            # Do not queue keys in DO_NOT_TRANSLATE_KEYS for AI translation; leave them as `= true`
            if norm_key in DO_NOT_TRANSLATE_KEYS:
                continue
            missing_count += 1
            clean_comment = tline.inline_comment.lstrip("- ").strip()
            to_translate_queue.append((idx, norm_key, tline.eng_source_text, clean_comment))

    return target_path, resolved_translations, to_translate_queue, footer_lines, existing_count, missing_count


def process_language(
    lang_key: str,
    locales_dir: Path,
    template: List[TemplateLine],
    prepared_data: Tuple,
    client: Optional[genai.Client],
    args: argparse.Namespace,
    g_prog: GlobalProgress,
) -> Tuple[Dict, Optional[str]]:
    """
    Processes a single language and returns (stats_dict, abort_reason_or_None).
    If DailyQuotaExhaustedError or Ctrl+C occurs mid-language, it still builds and returns
    the partial stats for this language so the Markdown report includes everything done so far!
    """
    target_path, resolved_translations, to_translate_queue, footer_lines, existing_count, missing_count = prepared_data
    is_newly_generated: Dict[int, bool] = {idx: False for idx in resolved_translations}
    abort_reason: Optional[str] = None

    print(f"\n[{lang_key}.lua ({g_prog.current_lang_idx}/{g_prog.total_langs})] Existing: {existing_count} | Needs Translation: {missing_count}")

    if not args.dry_run and args.backup and target_path.exists():
        backup_dir = locales_dir / "backups"
        backup_dir.mkdir(exist_ok=True)
        shutil.copy2(target_path, backup_dir / f"{lang_key}.lua.bak")

    if to_translate_queue and not args.dry_run and not args.sync_only and client is not None:
        unique_requests: List[Tuple[int, str, str, str]] = []
        seen_req_map: Dict[Tuple[str, str], int] = {}
        duplicate_idx_links: Dict[int, List[int]] = {}

        for idx, norm_key, eng_src, comment in to_translate_queue:
            req_sig = (norm_key, eng_src)
            if req_sig in seen_req_map:
                primary_idx = seen_req_map[req_sig]
                duplicate_idx_links.setdefault(primary_idx, []).append(idx)
            else:
                seen_req_map[req_sig] = idx
                unique_requests.append((idx, norm_key, eng_src, comment))

        total_batches = (len(unique_requests) + args.batch_size - 1) // args.batch_size
        try:
            for b_idx in range(total_batches):
                batch = unique_requests[b_idx * args.batch_size : (b_idx + 1) * args.batch_size]

                batch_results = translate_batch_with_gemini(
                    client=client,
                    model_name=args.model,
                    lang_key=lang_key,
                    batch=batch,
                    batch_num=b_idx + 1,
                    total_batches=total_batches,
                    g_prog=g_prog,
                )

                for idx, _, _, _ in batch:
                    if idx in batch_results:
                        resolved_translations[idx] = batch_results[idx]
                        is_newly_generated[idx] = True
                        for dup_idx in duplicate_idx_links.get(idx, []):
                            resolved_translations[dup_idx] = batch_results[idx]
                            is_newly_generated[dup_idx] = True
                            g_prog.completed_so_far += 1

                # Checkpoint save after every batch
                build_and_save_target_file(
                    lang_key=lang_key,
                    target_path=target_path,
                    template=template,
                    resolved_translations=resolved_translations,
                    is_newly_generated=is_newly_generated,
                    footer_lines=footer_lines,
                    override_width=args.override,
                    write_to_disk=True,
                )

                if b_idx + 1 < total_batches and args.rpm_delay > 0:
                    sleep_with_countdown(args.rpm_delay, "  [Rate Limit Pause]")

        except DailyQuotaExhaustedError as qe:
            abort_reason = f"[QUOTA LIMIT REACHED] {qe}"
        except KeyboardInterrupt:
            abort_reason = "[Interrupted] Ctrl+C detected! Saving partial progress and generating report..."

    # Always run final build & audit for this language (even if interrupted mid-way!)
    newly_accepted_count, skipped_ai_translations, existing_token_warnings, existing_ui_overflow = (
        build_and_save_target_file(
            lang_key=lang_key,
            target_path=target_path,
            template=template,
            resolved_translations=resolved_translations,
            is_newly_generated=is_newly_generated,
            footer_lines=footer_lines,
            override_width=args.override,
            write_to_disk=(not args.dry_run),
        )
    )

    if not args.dry_run:
        status_tag = " (PARTIAL - Stopped Early)" if abort_reason else ""
        print(
            f"  [Saved{status_tag}] {target_path.name} "
            f"(+{newly_accepted_count} written | {len(skipped_ai_translations)} skipped for manual review)"
        )

    stats = {
        "lang": lang_key,
        "existing": existing_count,
        "missing_before": missing_count,
        "newly_accepted": newly_accepted_count,
        "skipped_ai": skipped_ai_translations,
        "existing_token_warnings": existing_token_warnings,
        "existing_ui_overflow": sorted(existing_ui_overflow, key=lambda x: x[5], reverse=True),
    }
    return stats, abort_reason


# =====================================================================
# REPORT GENERATOR (SAVED TO PYTHON SCRIPT ROOT)
# =====================================================================

def generate_markdown_report(
    report_path: Path,
    duplicates_in_english: List[str],
    lang_stats: List[Dict],
) -> None:
    lines = [
        "# Guild Roster Manager - Localization & UI Width Audit Report",
        "",
        "## 1. Summary Table",
        "| Language | Existing | Newly Written | Skipped (Left `= true` for Manual Review) | Still Untranslated | Existing Broken Tokens | Existing UI Width Risks |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for st in lang_stats:
        still_missing = st["missing_before"] - st["newly_accepted"]
        lines.append(
            f"| **{st['lang']}** | {st['existing']} | +{st['newly_accepted']} | "
            f"**{len(st['skipped_ai'])}** | {still_missing} | "
            f"{len(st['existing_token_warnings'])} | {len(st['existing_ui_overflow'])} |"
        )

    if duplicates_in_english:
        lines.extend([
            "",
            "## 2. Duplicate Keys Cleaned from Target Files (Found in `English.lua`)",
            "*(Note: `May` is kept twice for Full vs Shorthand month; accidental duplicates were automatically deduplicated in target files)*",
        ])
        for d in duplicates_in_english:
            lines.append(f"- `GRM_L[\"{d}\"]`")

    lines.extend(["", "## 3. Per-Language Manual Review & QA Details"])

    for st in lang_stats:
        lines.append(f"\n### {st['lang']} ({TARGET_LANGUAGES[st['lang']]['name']})")

        if not st["skipped_ai"] and not st["existing_token_warnings"] and not st["existing_ui_overflow"]:
            lines.append("- All strings clean! No skipped AI translations, broken tokens, or UI overflow risks.")
            continue

        if st["skipped_ai"]:
            lines.append("\n#### 🛑 Skipped AI Translations (Left as `= true` in Lua file — Review & Copy if OK)")
            lines.append("| English Key | Proposed AI Translation | Reason Skipped |")
            lines.append("| :--- | :--- | :--- |")
            for item in st["skipped_ai"]:
                c_eng = item["eng"].replace("\n", "\\n").replace("|", "\\|")
                c_prop = item["proposed"].replace("\n", "\\n").replace("|", "\\|")
                lines.append(f"| `{c_eng}` | `\"{c_prop}\"` | {item['reason']} |")

        if st["existing_token_warnings"]:
            lines.append("\n#### ⚠️ Existing Human Translations with Broken `{tokens}` or `|c` Color Codes")
            for w in st["existing_token_warnings"]:
                issue_str = "; ".join(w["issues"])
                lines.append(f"- **Key:** `{w['key']}`")
                lines.append(f"  - **Issue:** {issue_str}")
                lines.append(f"  - **Current Value:** `{w['trans']}`")

        if st["existing_ui_overflow"]:
            lines.append("\n#### 📏 Existing Human Translations with High UI Width Expansion")
            lines.append("| English Source | Current Localized Text | Est. Width (EN -> Loc) | Growth |")
            lines.append("| :--- | :--- | :---: | :---: |")
            for key, eng, trans, ew, tw, pct in st["existing_ui_overflow"][:35]:
                clean_eng = eng.replace("\n", "\\n").replace("|", "\\|")
                clean_trans = trans.replace("\n", "\\n").replace("|", "\\|")
                lines.append(f"| `{clean_eng}` | `{clean_trans}` | {ew:.1f} -> {tw:.1f} | **+{pct}%** |")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n[Report] Saved QA & Manual Review Report to: {report_path}")


# =====================================================================
# CLI ENTRY POINT
# =====================================================================

def load_dotenv_file() -> None:
    """Automatically loads KEY=VALUE pairs from a .env file next to this script."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
            
def main():
    load_dotenv_file()
    parser = argparse.ArgumentParser(description="GRM Automated WoW Addon Localizer & QA Tool (v3)")
    parser.add_argument(
        "--dir",
        type=str,
        default=".",
        help="Path to the GRM 'locales' directory containing English.lua",
    )
    parser.add_argument(
        "--lang",
        type=str,
        nargs="+",
        help="Specific language(s) to process (e.g. --lang German French). Use --all for all 13 languages.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all 13 target languages.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Audit files without calling the Gemini API or writing .lua files.",
    )
    parser.add_argument(
        "--sync-only",
        action="store_true",
        help="Re-order target .lua files, remove duplicates, and insert missing keys (= true) to match English.lua without calling the AI API.",
    )
    parser.add_argument(
        "--override",
        action="store_true",
        help="Override UI width checks and write AI translations even if they are wider than the English UI threshold.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=40,
        help="Number of strings per Gemini API request (default: 40).",
    )
    parser.add_argument(
        "--rpm-delay",
        type=float,
        default=0.5,
        help="Seconds to pause between API requests for Free Tier rate limits (default: 0.5s).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gemini-helium",
        help="Gemini model to use (default: gemini-helium).",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="Gemini API Key (if not set via GEMINI_API_KEY environment variable).",
    )
    parser.add_argument(
        "--no-backup",
        dest="backup",
        action="store_false",
        help="Disable creating .bak files in locales/backups/ before overwriting.",
    )
    parser.add_argument(
        "--thinking-budget",
        type=int,
        default=1024,
        help="Token budget for AI reasoning per batch (0 = off/fastest, 1024 = balanced sweet spot, 4096 = deep). Default: 1024.",
    )


    args = parser.parse_args()
    locales_dir = Path(args.dir).resolve()
    english_path = locales_dir / "English.lua"

    if not english_path.exists():
        print(f"[Error] Could not find English.lua in: {locales_dir}")
        sys.exit(1)

    if args.all:
        selected_langs = list(TARGET_LANGUAGES.keys())
    elif args.lang:
        selected_langs = []
        for l in args.lang:
            if l not in TARGET_LANGUAGES:
                print(f"[Error] Unknown language '{l}'. Valid options: {', '.join(TARGET_LANGUAGES.keys())}")
                sys.exit(1)
            selected_langs.append(l)
    else:
        print("[Info] No language specified. Defaulting to --dry-run across all 13 languages.")
        args.dry_run = True
        selected_langs = list(TARGET_LANGUAGES.keys())

    client = None
    if not args.dry_run and not args.sync_only:
        api_key = args.api_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("[Error] GEMINI_API_KEY not found! Set it as an environment variable or pass --api-key.")
            sys.exit(1)
        client = genai.Client(api_key=api_key)

    print(f"Loading Master Template: {english_path}")
    template, duplicates = parse_english_template(english_path)
    total_entries = sum(1 for t in template if t.line_type == "ENTRY")

    # Pre-scan all selected languages to calculate total overall strings to translate
    prepared_by_lang = {}
    total_missing_across_all = 0
    for lang_key in selected_langs:
        prep = prepare_language_queue(lang_key, locales_dir, template)
        prepared_by_lang[lang_key] = prep
        total_missing_across_all += prep[5]

    print(
        f"Found {total_entries} unique entries in English.lua | "
        f"Total strings queued across {len(selected_langs)} language(s): {total_missing_across_all}"
    )

    g_prog = GlobalProgress(
        total_to_translate=total_missing_across_all,
        completed_so_far=0,
        start_time=time.time(),
        current_lang_idx=1,
        total_langs=len(selected_langs),
    )

    all_stats = []
    for idx, lang_key in enumerate(selected_langs, start=1):
        g_prog.current_lang_idx = idx
        stats, abort_reason = process_language(
            lang_key=lang_key,
            locales_dir=locales_dir,
            template=template,
            prepared_data=prepared_by_lang[lang_key],
            client=client,
            args=args,
            g_prog=g_prog,
        )
        all_stats.append(stats)
        if abort_reason:
            print(f"\n{abort_reason}")
            print("[Saved] All completed batches up to this point have been saved and added to the report!")
            break

    if all_stats:
        script_root = Path(__file__).resolve().parent
        report_path = script_root / "GRM_Localization_Report.md"
        generate_markdown_report(report_path, duplicates, all_stats)


if __name__ == "__main__":
    main()