import json
import uuid

import streamlit.components.v1 as components


def render_copy_bar(text: str, sources: list[str] | None = None, height: int = 40) -> None:
    button_id = f"copyBtn_{uuid.uuid4().hex}"
    safe_text = json.dumps(text)
    source_text = f'<span><b>File:</b> {", ".join(sources)}</span>' if sources else ""

    components.html(
        f"""
        <style>
        body {{
            margin: 0;
            padding: 0;
            background: transparent;
        }}

        .bottom-bar {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 13px;
            color: #555;
            margin-top: 6px;
        }}

        .copy-btn {{
            background: none;
            border: none;
            font-size: 16px;
            cursor: pointer;
        }}
        </style>

        <div class="bottom-bar">
            <div>{source_text}</div>
            <button id="{button_id}" class="copy-btn" title="Copy answer">Copy</button>
        </div>

        <script>
        const textToCopy = {safe_text};
        const btn = document.getElementById("{button_id}");

        btn.onclick = function() {{
            navigator.clipboard.writeText(textToCopy).then(() => {{
                btn.innerHTML = "Copied";

                setTimeout(() => {{
                    btn.innerHTML = "Copy";
                }}, 2000);
            }});
        }};
        </script>
        """,
        height=height,
    )
