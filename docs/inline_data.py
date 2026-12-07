import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INLINE_COMMENT = "// ========== 内联数据（用于 file:// 协议本地查看）=========="
DATA_LOAD_MARKER = "// ========== 数据加载 =========="
INLINE_BLOCK_PATTERN = re.compile(
    r"<script>\s*// ========== 内联数据（用于 file:// 协议本地查看）==========.*?const INLINE_HISTORY_DATA = .*?;\s*</script>",
    re.S,
)


def _read_json_text(filename):
    path = os.path.join(BASE_DIR, "data", filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def _build_inline_block():
    steam_json = _read_json_text("steam_data.json")
    czr_json = _read_json_text("chaoziran_data.json")
    hist_json = _read_json_text("history.json")
    return (
        "<script>\n"
        f"        {INLINE_COMMENT}\n"
        f"        const INLINE_STEAM_DATA = {steam_json};\n"
        f"        const INLINE_CHAOZIRAN_DATA = {czr_json};\n"
        f"        const INLINE_HISTORY_DATA = {hist_json};\n"
        "    </script>"
    )


def _ensure_load_data_fallback(html):
    old_load = '''async function loadData(bustCache = false) {
            const suffix = bustCache ? `?t=${Date.now()}` : '';
            try {
                const steamResp = await fetch('./data/steam_data.json' + suffix);
                steamData = await steamResp.json();
            } catch(e) {
                console.warn('Steam数据加载失败:', e);
            }

            try {
                const czrResp = await fetch('./data/chaoziran_data.json' + suffix);
                chaoziranData = await czrResp.json();
            } catch(e) {
                console.warn('超自然行动组数据加载失败:', e);
            }

            try {
                const histResp = await fetch('./data/history.json' + suffix);
                historyData = await histResp.json();
            } catch(e) {
                console.warn('历史数据加载失败:', e);
            }

            renderAll();
        }'''

    new_load = '''async function loadData(bustCache = false) {
            const suffix = bustCache ? `?t=${Date.now()}` : '';
            const isFileProtocol = window.location.protocol === 'file:';

            try {
                const steamResp = await fetch('./data/steam_data.json' + suffix);
                steamData = await steamResp.json();
            } catch(e) {
                console.warn('Steam数据加载失败:', e);
                if (isFileProtocol && typeof INLINE_STEAM_DATA !== 'undefined') steamData = INLINE_STEAM_DATA;
            }

            try {
                const czrResp = await fetch('./data/chaoziran_data.json' + suffix);
                chaoziranData = await czrResp.json();
            } catch(e) {
                console.warn('超自然行动组数据加载失败:', e);
                if (isFileProtocol && typeof INLINE_CHAOZIRAN_DATA !== 'undefined') chaoziranData = INLINE_CHAOZIRAN_DATA;
            }

            try {
                const histResp = await fetch('./data/history.json' + suffix);
                historyData = await histResp.json();
            } catch(e) {
                console.warn('历史数据加载失败:', e);
                if (isFileProtocol && typeof INLINE_HISTORY_DATA !== 'undefined') historyData = INLINE_HISTORY_DATA;
            }

            renderAll();
        }'''

    if old_load in html:
        return html.replace(old_load, new_load, 1)
    return html


def update_inline_data(html_path=None):
    html_path = html_path or os.path.join(BASE_DIR, "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    updated = _ensure_load_data_fallback(html)
    inline_block = _build_inline_block()

    if INLINE_BLOCK_PATTERN.search(updated):
        updated = INLINE_BLOCK_PATTERN.sub(lambda _: inline_block, updated, count=1)
    else:
        if DATA_LOAD_MARKER not in updated:
            raise RuntimeError("Marker not found")
        updated = updated.replace(DATA_LOAD_MARKER, inline_block + "\n    <script>\n        " + DATA_LOAD_MARKER, 1)

    changed = updated != html
    if changed:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(updated)
    return changed


if __name__ == "__main__":
    changed = update_inline_data()
    print("Updated inline data" if changed else "Inline data already up to date")
