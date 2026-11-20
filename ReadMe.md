# Guild Roster Manager (GRM) — Localization Tool Guide

`localize_grm.py` is an automated synchronization, translation, and UI width auditing tool for World of Warcraft addon localization files. It uses `English.lua` as the master template to keep all 13 target language `.lua` files ordered, deduplicated, validated, and localized.

---

## 1. Initial Setup

### Install Required Packages

    pip install google-genai pydantic

### Set Your Gemini API Key
You can set your API key as an environment variable in your terminal session (or pass it directly via `--api-key` in any command):

**PowerShell:**

    $env:GEMINI_API_KEY="your_api_key_here"

**Command Prompt (CMD):**

    set GEMINI_API_KEY=your_api_key_here

---

## 2. Common Terminal Commands

> **Note:** If `localize_grm.py` is located outside your addon's `locales` folder, add `--dir "C:\Path\To\Interface\AddOns\Guild_Roster_Manager\locales"` to any command below. If you run the script directly inside the `locales` folder, you can omit `--dir`.

### A. Audit Only (Dry Run — No API Calls, No File Changes)
Scans `English.lua` and all 13 target language files, then generates `GRM_Localization_Report.md` in the Python script's folder showing missing string counts, broken `{tokens}` or `|c` color codes, and UI overflow risks.

    python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --all --dry-run

### B. Sync Structure Only (No AI API Calls)
Rebuilds target `.lua` files to match the exact ordering and comment structure of `English.lua`, removes duplicate keys, preserves translator footer credits, and inserts any new keys as `= true` without translating them yet.

    python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --all --sync-only

### C. Translate a Single Language (Safe Mode — Default)
Translates all missing (`= true`) strings for a specific language (e.g., `German`).
* **Safe Mode Behavior:** Automatically writes all translations that pass token validation and fit within UI width thresholds. Any short UI button/tab translation that expands too much is safely left as `= true` in the `.lua` file and listed in `GRM_Localization_Report.md` under **"Skipped AI Translations"** for manual review.

    python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --lang German

You can also pass multiple specific languages at once:

    python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --lang German French Russian

### D. Translate All 13 Languages (Safe Mode — Default)
Runs the full sync and AI translation pipeline across all 13 supported languages, paced automatically for the Gemini Free Tier rate limits.

    python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --all

### E. Force Write All Translations (Override Width Filter)
If you want the script to write **all** valid AI translations into the `.lua` files even if a short string exceeds the UI width expansion threshold, add `--override`:

    python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --lang German --override

*(Note: Broken `{name}`/`{num}` tokens or malformed `|c` color codes are still blocked even with `--override` to prevent Lua errors in-game.)*

---

## 3. All CLI Arguments & Flags

| Flag / Argument | Default | Description |
| :--- | :--- | :--- |
| `--dir "<path>"` | `.` (Current Dir) | Path to the GRM `locales` folder containing `English.lua`. |
| `--lang <Lang1> ...` | *None* | One or more languages to process. Valid names: `German`, `French`, `SpanishEU`, `SpanishMX`, `Italian`, `Portuguese`, `PortugueseBR`, `Russian`, `Korean`, `MandarinCN`, `MandarinTW`, `Dutch`, `Danish`. |
| `--all` | `False` | Process all 13 target languages. |
| `--dry-run` | `False` | Audit files and generate `GRM_Localization_Report.md` without modifying `.lua` files or calling the Gemini API. |
| `--sync-only` | `False` | Align file order, clean duplicates, and add missing keys as `= true` without calling the Gemini API. |
| `--override` | `False` | Bypass the UI width filter and write AI translations even if they are wider than the English UI threshold. |
| `--batch-size <int>` | `40` | Number of strings sent per Gemini API request. |
| `--rpm-delay <float>` | `4.5` | Seconds to pause between API requests (4.5s keeps you safely under the 15 RPM Free Tier limit). |
| `--model <name>` | `gemini-2.5-flash` | Gemini model used for translation. |
| `--api-key "<key>"` | `env:GEMINI_API_KEY` | Pass your Gemini API key directly if not set in your environment variables. |
| `--no-backup` | `False` | Disable automatic backup creation in `locales/backups/<Lang>.lua.bak` before overwriting files. |

---

## 4. Recommended Workflow for New GRM Releases

1. **Add New Strings to `English.lua`:**
   Add your new `GRM_L["..."] = true` entries under a new version comment header in `English.lua`.
2. **Run the Localizer Across All Files:**

       python localize_grm.py --dir "C:\Path\To\Guild_Roster_Manager\locales" --all

3. **Check `GRM_Localization_Report.md`:**
   Open `GRM_Localization_Report.md` (located in the same directory as `localize_grm.py`).
   * Check the **"Skipped AI Translations"** table for any short UI button strings that were left as `= true` due to width expansion.
   * If a proposed translation looks fine for that UI element, copy-paste it into the `.lua` file (or abbreviate it).
4. **Delete Backups Before Packaging (Optional):**
   By default, the script creates `.bak` files in `locales/backups/`. Move or delete the `backups` folder if your packager zips the entire `locales` directory without an ignore rule, or run with `--no-backup` if you already use Git for version control.