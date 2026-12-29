"""Look & feel: light + dark palettes, one type scale, CSS (no external fonts/CDNs -> works offline)."""
from datetime import datetime

LIGHT = dict(
    bg="#FAFAFD", sidebar="#F2F2FA", surface="#FFFFFF", surface2="#F6F6FC", border="#E2E2EF",
    text="#1E1F33", muted="#6C6E88", accent="#4F46E5", accent_dark="#4338CA", on_accent="#FFFFFF",
    soft="#ECEBFD", soft_border="#D9D7F7", soft_text="#4338CA", hover="#E6E6F4", active="#E3E2F6",
    user_bubble="#ECEBFD", code_bg="#F1F1F8", shadow="rgba(30,31,51,.08)", glow="rgba(79,70,229,.15)",
    danger_bg="#FEE2E2", danger_border="#FCA5A5", danger_text="#B91C1C", ok="#15803D",
    err_bg="#FEECEC", err_text="#9B1C1C", info_bg="#EAF1FF", info_text="#1E429F",
    ok_bg="#E9F8EF", ok_text="#13613A", warn_bg="#FFF6DB", warn_text="#7A5200", track="rgba(30,31,51,.22)", code_str="#0F7B3D", scheme="light",
)
DARK = dict(
    bg="#0F1020", sidebar="#15162B", surface="#1C1D36", surface2="#222440", border="#33355A",
    text="#E9EAF6", muted="#A0A2C0", accent="#6C63F0", accent_dark="#5B52E0", on_accent="#FFFFFF",
    soft="#2A2B58", soft_border="#3C3E78", soft_text="#C9C6FF", hover="#262850", active="#2F3162",
    user_bubble="#2A2B58", code_bg="#16172E", shadow="rgba(0,0,0,.45)", glow="rgba(108,99,240,.35)",
    danger_bg="#4A1D24", danger_border="#8C3640", danger_text="#FFB4BC", ok="#4ADE80",
    err_bg="#3B1A22", err_text="#FFC2C9", info_bg="#1B2A4D", info_text="#B8D0FF",
    ok_bg="#153325", ok_text="#A7F0C4", warn_bg="#3B3010", warn_text="#FFE08A", track="rgba(160,162,192,.5)", code_str="#86EFAC", scheme="dark",
)
VIOLET = "#7C3AED"
COLUMN = "760px"   # width of the chat column AND the message box

BODY = """
/* ===== base typography (one scale for the whole app) ===== */
html, body, .stApp, button, input, textarea {
  font-family: "Segoe UI", -apple-system, Inter, Roboto, "Source Sans 3", "Source Sans Pro", sans-serif; }
.stApp { background: var(--bg); color: var(--text); font-size: 16px; }
h1, h2, h3, .hero-title, .brand { font-family: Georgia, "Times New Roman", serif !important;
  font-weight: 500 !important; letter-spacing: -.01em; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6, .stApp p, .stApp li, .stApp label,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stText"], .stApp strong, .stApp em { color: var(--text); }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p,
.stApp small { color: var(--muted); }
p, li { font-size: 1rem; line-height: 1.7; }
a { color: var(--accent); }
code, pre { font-family: "Cascadia Code", Consolas, "SFMono-Regular", monospace !important; font-size: .9rem; }
:not(pre) > code { background: var(--code_bg); color: var(--text); border-radius: 6px; padding: .1em .35em; }
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"] { display: none !important; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stHeader"] button, [data-testid="stHeader"] svg, [data-testid="stExpandSidebarButton"] svg,
[data-testid="stSidebarCollapseButton"] svg { color: var(--muted); fill: currentColor; }

/* ===== layout: one centred column shared by messages and the input ===== */
.block-container { max-width: var(--col) !important; padding: 2rem 1.25rem 5.5rem; margin: 0 auto; }
[data-testid="stBottomBlockContainer"] { max-width: var(--col) !important; margin: 0 auto; padding: .5rem 1.25rem 1.4rem; }
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }
[data-testid="stBottom"] > div::before { content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: linear-gradient(to top, var(--bg) 40%, transparent); }

/* ===== sidebar ===== */
[data-testid="stSidebar"] { background: var(--sidebar); border-right: 1px solid var(--border); font-size: .92rem; }
[data-testid="stSidebarUserContent"] { padding-top: 1rem; }
.brand { font-size: 1.5rem; color: var(--text); margin: .2rem 0 .9rem; white-space: nowrap; }
.brand span { color: var(--accent); }
.side-label { font-size: .7rem; font-weight: 600; letter-spacing: .09em; text-transform: uppercase;
  color: var(--muted); margin: 1.1rem 0 .35rem .2rem; }
[data-testid="stSidebar"] .stButton > button, [data-testid="stSidebar"] [data-testid="stPopover"] > button {
  justify-content: flex-start; border: none; background: transparent; color: var(--text);
  border-radius: 10px; padding: .45rem .75rem; font-weight: 400; font-size: .92rem; min-height: 2.4rem; }
[data-testid="stSidebar"] .stButton > button > div { width: 100%; justify-content: flex-start; text-align: left; }
[data-testid="stSidebar"] .stButton > button p { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; line-height: 1.4; color: inherit; }
[data-testid="stSidebar"] .stButton > button:hover, [data-testid="stSidebar"] [data-testid="stPopover"] > button:hover {
  background: var(--hover); color: var(--text); }
[data-testid="stSidebar"] .stButton > button[kind="primary"] { background: var(--active); font-weight: 600; }
[data-testid="stSidebar"] .st-key-new_chat button { background: var(--accent); color: var(--on_accent); justify-content: center;
  font-weight: 600; box-shadow: 0 2px 8px var(--glow); }
[data-testid="stSidebar"] .st-key-new_chat button p { color: var(--on_accent); }
[data-testid="stSidebar"] .st-key-new_chat button > div { justify-content: center; }
[data-testid="stSidebar"] .st-key-new_chat button:hover { background: var(--accent_dark); color: var(--on_accent); }
[data-testid="stSidebar"] .st-key-theme_toggle button { justify-content: center; padding: 0; width: 2.4rem !important; min-width: 2.4rem; height: 2.4rem; min-height: 2.4rem; aspect-ratio: 1 / 1; border-radius: 50% !important;
  border: 1px solid var(--border); background: var(--surface); }
[data-testid="stSidebar"] .st-key-theme_toggle button > div { justify-content: center; }
[data-testid="stSidebar"] .st-key-theme_toggle button, [data-testid="stSidebar"] .st-key-theme_toggle button * { color: var(--text) !important; }
[data-testid="stSidebar"] .st-key-theme_toggle button:hover, [data-testid="stSidebar"] .st-key-theme_toggle button:hover * { color: var(--accent) !important; }
[data-testid="stSidebar"] .st-key-theme_toggle button:hover { border-color: var(--accent); color: var(--accent); background: var(--surface); }
[data-testid="stSidebar"] [data-testid="stPopover"] > button { padding: .3rem; justify-content: center; color: var(--muted); min-height: 2.4rem; }
[data-testid="stSidebar"] [data-testid="stPopover"] > button svg { color: var(--muted); }
[data-testid="stSidebar"] [data-testid="stExpander"] details { border: 1px solid var(--border); border-radius: 12px; background: var(--surface); }
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button { border: 1px solid var(--border); background: var(--surface); justify-content: center; color: var(--text); }
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button > div { justify-content: center; }
.key-ok { font-size: .8rem; color: var(--ok); margin: .6rem 0 0 .2rem; }

/* ===== native widgets (inputs, dropdowns, expanders, alerts, code) ===== */
[data-testid="stExpander"] details { background: var(--surface); border-color: var(--border); }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span { color: var(--text); }
[data-testid="stExpander"] summary { background: transparent !important; border-radius: 12px; }
[data-testid="stExpander"] summary:hover, [data-testid="stExpander"] summary:focus-visible { background: var(--hover) !important; color: var(--accent); }
[data-testid="stTextArea"] textarea, [data-testid="stTextInput"] input { background: var(--surface) !important; color: var(--text) !important; }
[data-testid="stTextArea"] textarea::placeholder, [data-testid="stTextInput"] input::placeholder { color: var(--muted); opacity: 1; }
[data-testid="stCheckbox"] label:has(input:not(:checked)) > div:has(> div:only-child) { background: var(--track) !important; }
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"] {
  background: var(--surface) !important; border-color: var(--border) !important; color: var(--text) !important; }
[data-baseweb="select"] *, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea { color: var(--text) !important; }
[data-baseweb="select"] svg { fill: var(--muted); }
[data-baseweb="tag"] { background: var(--soft) !important; }
[data-baseweb="tag"] span, [data-baseweb="tag"] svg { color: var(--soft_text) !important; fill: var(--soft_text) !important; }
[data-baseweb="popover"] > div, [data-baseweb="menu"], [data-baseweb="popover"] ul { background: var(--surface) !important; border: 1px solid var(--border); }
[data-baseweb="popover"] li, [data-baseweb="popover"] li * { background: transparent; color: var(--text) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: var(--hover) !important; }
[data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"], [data-testid="stTextInput"] [role="group"], [data-testid="stNumberInput"] [role="group"] {
  background-color: var(--surface) !important; border-color: var(--border) !important; color: var(--text) !important; }
[data-testid="stSelectbox"] input, [data-testid="stMultiSelect"] input { color: var(--text) !important; background: transparent !important; }
[data-testid="stSelectbox"] button svg, [data-testid="stMultiSelect"] button svg { color: var(--muted); fill: currentColor; }
[data-testid="stSelectbox"] [data-baseweb="select"] div, [data-testid="stMultiSelect"] [data-baseweb="select"] > div, [data-testid="stMultiSelect"] [data-baseweb="select"] > div > div:not([data-baseweb="tag"]) { background-color: var(--surface) !important; }
[data-testid="stTextAreaRootElement"], [data-testid="stTextAreaRootElement"] > div, [data-testid="stTextAreaRootElement"] [data-baseweb] { background-color: var(--surface) !important; }
[data-testid="stSelectboxVirtualDropdown"], [data-testid="stSelectboxVirtualDropdown"] ul, [data-testid="stSelectboxVirtualDropdown"] li { background: var(--surface) !important; color: var(--text) !important; }
[data-testid="stSelectboxVirtualDropdown"] li:hover, [data-testid="stSelectboxVirtualDropdown"] li[aria-selected="true"] { background: var(--hover) !important; }
[data-testid="stSelectboxVirtualDropdown"] * { color: var(--text) !important; }
[data-testid="stPopoverBody"], [data-testid="stPopoverBody"] > div { background: var(--surface) !important; border-color: var(--border) !important; }
[data-testid="stTooltipContent"] { background: var(--surface2); color: var(--text); border: 1px solid var(--border); }
[data-testid="stSlider"] [data-testid="stTickBarMin"], [data-testid="stSlider"] [data-testid="stTickBarMax"],
[data-testid="stSlider"] [data-testid="stThumbValue"] { color: var(--muted); }
[data-testid="stRadio"] label, [data-testid="stRadio"] label p, [data-testid="stCheckbox"] label p, [data-testid="stToggle"] label p { color: var(--text); }
[data-testid="stFileUploaderDropzone"] { background: var(--surface); border-color: var(--border); }
[data-testid="stAlert"] { border-radius: 12px; border: 1px solid transparent; }
[data-testid="stAlert"] p, [data-testid="stAlert"] span { color: inherit; }
[data-testid="stAlert"] > div, [data-testid="stAlert"] [data-testid^="stAlertContent"] { background: transparent !important; }
[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) { background: var(--err_bg); color: var(--err_text); }
[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) { background: var(--info_bg); color: var(--info_text); }
[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) { background: var(--ok_bg); color: var(--ok_text); }
[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) { background: var(--warn_bg); color: var(--warn_text); }
[data-testid="stCode"], [data-testid="stCode"] pre, [data-testid="stCodeBlock"], [data-testid="stCodeBlock"] pre { background: var(--code_bg) !important; border-radius: 12px; }
[data-testid="stCode"] code, [data-testid="stCodeBlock"] code { color: var(--text); }
[data-testid="stMarkdownContainer"] table { border-color: var(--border); }
[data-testid="stMarkdownContainer"] th { background: var(--surface2); color: var(--text); border-color: var(--border); }
[data-testid="stMarkdownContainer"] td { border-color: var(--border); color: var(--text); }
[data-testid="stSpinner"] p, [data-testid="stSpinner"] { color: var(--muted); }
[data-testid="stCodeBlock"] .token.comment, [data-testid="stCode"] .token.comment { color: var(--muted) !important; }
pre .token.string { color: var(--code_str) !important; }
.dark-code [data-testid="stCodeBlock"] .token.keyword, .dark-code .token.keyword { color: #C4B5FD !important; }
.dark-code .token.string { color: #86EFAC !important; }
.dark-code .token.function, .dark-code .token.class-name { color: #93C5FD !important; }
.dark-code .token.number, .dark-code .token.boolean { color: #FCA5A5 !important; }
.dark-code .token.operator, .dark-code .token.punctuation, .dark-code .token.builtin { color: #E9EAF6 !important; }

/* ===== hero / empty state ===== */
.hero { text-align: center; margin: 9vh 0 1.8rem; }
.hero .spark { display: inline-flex; width: 56px; height: 56px; border-radius: 16px; align-items: center; justify-content: center;
  font-size: 1.7rem; color: #fff; background: linear-gradient(135deg, var(--accent), __VIOLET__); box-shadow: 0 8px 24px var(--glow); }
.hero-title { font-size: 2.4rem; line-height: 1.2; color: var(--text); margin: 1rem 0 .4rem; }
.hero-sub { color: var(--muted); font-size: 1rem; }
.feature-row { display: flex; flex-wrap: wrap; justify-content: center; gap: .5rem; margin: 1.3rem 0 0; }
.feature-row span { background: var(--surface); border: 1px solid var(--border); color: var(--muted); border-radius: 999px;
  padding: .28rem .85rem; font-size: .82rem; }
.block-container .stButton > button {
  border-radius: 14px; border: 1px solid var(--border); background: var(--surface); color: var(--text);
  justify-content: flex-start; padding: .8rem 1rem; font-weight: 400; transition: all .15s; }
.block-container .stButton > button > div { width: 100%; justify-content: flex-start; text-align: left; }
.block-container .stButton > button p { white-space: normal; line-height: 1.4; font-size: .95rem; color: inherit; }
.block-container .stButton > button:hover { border-color: var(--accent); color: var(--accent);
  transform: translateY(-1px); box-shadow: 0 6px 18px var(--glow); }
[class*="st-key-starter_"] button { min-height: 4.4rem; }
[class*="st-key-fu_"] button, [class*="st-key-qa_"] button { min-height: 0; padding: .45rem .95rem; border-radius: 999px; }
[class*="st-key-fu_"] button p, [class*="st-key-qa_"] button p { font-size: .88rem; }
[class*="st-key-qa_"] button { background: var(--soft); border-color: var(--soft_border); color: var(--soft_text); }
[data-testid="stDownloadButton"] button { background: var(--surface); border: 1px solid var(--border); color: var(--text); border-radius: 12px; }
[data-testid="stDownloadButton"] button p { color: inherit; }

/* ===== messages ===== */
[data-testid="stChatMessage"] { background: transparent; padding: .55rem 0; gap: .85rem; }
[data-testid="stChatMessage"] p { overflow-wrap: anywhere; }
[data-testid="stChatMessage"] pre { border-radius: 12px; overflow-x: auto; }
[data-testid="stChatMessage"] table { font-size: .92rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  background: var(--user_bubble); border-radius: 18px 18px 4px 18px; padding: .5rem 1rem;
  width: fit-content; max-width: 85%; margin-left: auto; box-sizing: border-box; }
[data-testid="stChatMessageAvatarUser"] { display: none; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stElementContainer"] { flex-shrink: 0; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] > [data-testid="stVerticalBlock"] { gap: 0; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"] > :last-child { margin-bottom: 0 !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"] p { line-height: 1.5; }
[data-testid="stChatMessageAvatarAssistant"], [data-testid="stChatMessageAvatarCustom"] { background: linear-gradient(135deg, var(--accent), __VIOLET__); color: #fff; border-radius: 10px; }

/* ===== hover toolbar on my messages (copy / edit) ===== */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { position: relative; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]):has([class*="st-key-actions_"]) { margin-bottom: 1.5rem; }
[class*="st-key-actions_"] { position: absolute; right: 6px; top: 100%; width: 84px !important;
  opacity: 0; pointer-events: none; transition: opacity .15s ease; z-index: 5; }
[data-testid="stChatMessage"]:hover [class*="st-key-actions_"], [class*="st-key-actions_"]:focus-within { opacity: 1; pointer-events: auto; }
[class*="st-key-actions_"] iframe { width: 84px; height: 34px; border: 0; background: transparent; display: block; }
[class*="st-key-editbtn_"] { display: none !important; }
@media (max-width: 700px), (hover: none) {
  [class*="st-key-actions_"] { position: static; transform: none; opacity: 1; pointer-events: auto; width: 100% !important; margin: -.2rem 0 -.4rem; }
  [class*="st-key-actions_"] iframe { width: 100%; height: 34px; }
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]):has(textarea) { width: min(85%, 640px); padding: .5rem .6rem .6rem; }
[data-testid="stChatMessage"]:has(textarea) [data-testid="stTextArea"] textarea { min-height: 3.2rem; border-radius: 12px; border: 1px solid var(--border) !important; font-size: .98rem; line-height: 1.5; }
[data-testid="stChatMessage"]:has(textarea) [data-testid="stBaseButton-secondary"], [data-testid="stChatMessage"]:has(textarea) [data-testid="stBaseButton-primary"] {
  min-height: 2rem; padding: .15rem .95rem; border-radius: 999px; font-size: .88rem; }
[data-testid="stChatMessage"]:has(textarea) [data-testid="stBaseButton-primary"] { background: var(--accent) !important; border: none !important; color: var(--on_accent) !important; }
[data-testid="stChatMessage"]:has(textarea) [data-testid="stBaseButton-primary"] p { color: var(--on_accent) !important; }

/* ===== chat history rows: flat list with a small ring bullet ===== */
[data-testid="stSidebar"] [class*="st-key-chat_"] button { min-height: 2rem; padding: .25rem .6rem; border-radius: 8px; }
[data-testid="stSidebar"] [class*="st-key-chat_"] button p { font-size: .9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; }
[data-testid="stSidebar"] [class*="st-key-chat_"] button p::before { content: ""; display: inline-block; width: 6px; height: 6px; border: 1.5px solid var(--muted);
  border-radius: 50%; margin-right: .75rem; vertical-align: middle; opacity: .8; }
[data-testid="stSidebar"] [class*="st-key-chat_"] button[kind="primary"] p::before { background: var(--accent); border-color: var(--accent); opacity: 1; }
[data-testid="stSidebar"] [class*="st-key-chat_"] button[kind="primary"] { font-weight: 500; }
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chat_"]) { gap: .1rem; margin-bottom: -.35rem; }
.side-label.chats { font-size: .95rem; font-weight: 600; letter-spacing: 0; text-transform: none; color: var(--text); margin: 1.2rem 0 .5rem .2rem; }

/* ===== chat history rows: pin + dots menu ===== */
[data-testid="stSidebar"] [class*="st-key-chat_"] button:not([kind="primary"]):hover { background: transparent !important; color: var(--text) !important; }
[data-testid="stSidebar"] [class*="st-key-pin_"] button, [data-testid="stSidebar"] [data-testid="stPopoverButton"] {
  border: none !important; background: transparent !important; box-shadow: none !important; width: 1.9rem; min-width: 1.9rem;
  min-height: 2rem; padding: 0 !important; border-radius: 8px; justify-content: center; }
[data-testid="stSidebar"] [class*="st-key-pin_"] button:hover, [data-testid="stSidebar"] [data-testid="stPopoverButton"]:hover { background: transparent !important; }
[data-testid="stSidebar"] [class*="st-key-pin_"] [data-testid="stIconMaterial"], [data-testid="stSidebar"] [data-testid="stPopoverButton"] [data-testid="stIconMaterial"] {
  color: var(--muted) !important; font-size: 1.15rem; }
[data-testid="stSidebar"] [class*="st-key-pin_"] button:hover [data-testid="stIconMaterial"], [data-testid="stSidebar"] [data-testid="stPopoverButton"]:hover [data-testid="stIconMaterial"] { color: var(--text) !important; }
[data-testid="stSidebar"] [class*="st-key-pin_on_"] [data-testid="stIconMaterial"] { color: var(--accent) !important; }
/* only one icon in the dots button (no arrow) */
[data-testid="stSidebar"] [data-testid="stPopoverButton"] svg { display: none !important; }
[data-testid="stSidebar"] [data-testid="stPopoverButton"] span:has(> [data-testid="stIconMaterial"]) ~ span:has(> [data-testid="stIconMaterial"]) { display: none; }
/* pin and dots only show while the row is hovered (or it is the open chat / pinned) */
@media (hover: hover) {
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chat_"]) [class*="st-key-pin_off_"],
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chat_"]) [data-testid="stPopover"] { opacity: 0; transition: opacity .12s; }
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chat_"]):hover [class*="st-key-pin_off_"],
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chat_"]):hover [data-testid="stPopover"],
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-chat_"] button[kind="primary"]) [data-testid="stPopover"],
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:focus-within [class*="st-key-pin_off_"],
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:focus-within [data-testid="stPopover"] { opacity: 1; }
}
/* the dots menu, like ChatGPT's: a clean list of actions */
[data-testid="stPopoverBody"] { min-width: 190px; max-width: 220px; border-radius: 14px !important; padding: .35rem !important; box-shadow: 0 12px 32px var(--shadow) !important; }
.pop-sep { height: 1px; background: var(--border); margin: .2rem .3rem; }
[data-testid="stPopoverBody"] button { border: none !important; background: transparent !important; justify-content: flex-start !important; border-radius: 9px;
  min-height: 2.3rem; padding: .3rem .65rem; color: var(--text) !important; font-weight: 400; box-shadow: none !important; }
[data-testid="stPopoverBody"] button > div { justify-content: flex-start !important; }
[data-testid="stPopoverBody"] button p { color: inherit !important; }
[data-testid="stPopoverBody"] button:hover { background: var(--hover) !important; }
[data-testid="stPopoverBody"] [class*="st-key-rm_"] button, [data-testid="stPopoverBody"] [class*="st-key-rm_"] button p { color: var(--danger_text) !important; }
[data-testid="stPopoverBody"] [class*="st-key-rm_"] button:hover { background: var(--danger_bg) !important; }
[data-testid="stSidebar"] [data-testid="stTextInput"] input { border-radius: 10px; font-size: .92rem; padding: .45rem .7rem; }

/* ===== pictures found by web search ===== */
.web-images { display: flex; gap: .5rem; flex-wrap: wrap; margin: .3rem 0 .6rem; }
.web-images a { display: block; height: 130px; border-radius: 12px; overflow: hidden; border: 1px solid var(--border); background: var(--surface2); }
.web-images img { height: 130px; width: auto; max-width: 240px; object-fit: cover; display: block; }
@media (max-width: 700px) { .web-images img { height: 96px; } .web-images a { height: 96px; } }

/* ===== attached-document bar ===== */
[class*="st-key-doc_"] button { border-radius: 999px !important; min-height: 2rem !important; padding: .15rem .8rem !important;
  background: var(--soft) !important; border: 1px solid var(--soft_border) !important; color: var(--soft_text) !important; }
[class*="st-key-doc_"] button p { font-size: .85rem !important; white-space: nowrap !important; }
[class*="st-key-doc_"] button:hover { background: var(--danger_bg) !important; border-color: var(--danger_border) !important; color: var(--danger_text) !important; transform: none !important; box-shadow: none !important; }
[data-testid="stImage"] img { border-radius: 14px; max-height: 560px; object-fit: contain; max-width: 100%; box-shadow: 0 4px 18px var(--shadow); }
[data-testid="stChatMessage"] iframe { border: 0; color-scheme: normal; }

/* ===== message box ===== */
[data-testid="stChatInput"] { border-radius: 24px; border: 1px solid var(--border); background: var(--surface);
  box-shadow: 0 6px 28px var(--shadow); }
[data-testid="stChatInput"]:focus-within { border-color: var(--accent); box-shadow: 0 6px 28px var(--glow); }
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea { background: var(--surface) !important; color: var(--text) !important; font-size: 1rem; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted); opacity: 1; }
[data-testid="stChatInput"] button svg, [data-testid="stChatInputFileUploadButton"] svg { color: var(--muted); fill: currentColor; }
[data-testid="stChatInput"] button[data-testid="stChatInputSubmitButton"] { background: var(--accent); color: #fff; border-radius: 12px; }
[data-testid="stChatInput"] button[data-testid="stChatInputSubmitButton"] svg { color: #fff; }

@media (max-width: 640px) {
  .hero-title { font-size: 1.8rem; }
  .block-container { padding: 1rem .8rem 5.5rem; }
  [data-testid="stBottomBlockContainer"] { padding: .5rem .8rem 1rem; }
  [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { max-width: 94%; }
}
"""


def message_actions_html(text: str, idx: int, dark: bool = False) -> str:
    """Copy / Edit icons shown beside one of my messages on hover (runs in a component iframe)."""
    import json
    payload = json.dumps({"text": text, "idx": idx}).replace("</", "<\\/")
    c = dict(fg="#A0A2C0", hv="#8F88FF", bg="#2A2B58", bd="#33355A", sf="#1C1D36") if dark else \
        dict(fg="#6C6E88", hv="#4F46E5", bg="#ECEBFD", bd="#E2E2EF", sf="#FFFFFF")
    return f"""<style>html,body{{margin:0;background:transparent}}
.w{{display:flex;gap:4px;justify-content:flex-end;padding:3px}}
button{{all:unset;box-sizing:border-box;width:30px;height:28px;display:flex;align-items:center;justify-content:center;cursor:pointer;
border-radius:8px;color:{c['fg']};background:{c['sf']};border:1px solid {c['bd']};transition:all .12s}}
button:hover,button:focus-visible{{color:{c['hv']};background:{c['bg']};border-color:{c['hv']}}}
svg{{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}}</style>
<div class="w"><button id="c" title="Copy" aria-label="Copy message"><svg viewBox="0 0 24 24"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg></button>
<button id="e" title="Edit" aria-label="Edit message"><svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg></button></div>
<script>
const D = {payload}, c = document.getElementById('c'), e = document.getElementById('e');
const OK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>', ICON = c.innerHTML;
function legacy() {{ const t = document.createElement('textarea'); t.value = D.text; t.style.position = 'fixed'; t.style.opacity = 0;
  document.body.appendChild(t); t.select(); try {{ document.execCommand('copy'); }} catch (x) {{}} t.remove(); }}
c.onclick = () => {{ const done = () => {{ c.innerHTML = OK; setTimeout(() => c.innerHTML = ICON, 1400); }};
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(D.text).then(done, () => {{ legacy(); done(); }});
  else {{ legacy(); done(); }} }};
e.onclick = () => {{ try {{ const b = window.parent.document.querySelector('.st-key-editbtn_' + D.idx + ' button'); if (b) b.click(); }} catch (x) {{}} }};
</script>"""


def css(dark: bool = False) -> str:
    pal = DARK if dark else LIGHT
    root = ";".join(f"--{k}:{v}" for k, v in pal.items() if k != "scheme")
    scheme = f"html{{color-scheme:{pal['scheme']}}}"
    wrapper = ".stApp{--col:%s}" % COLUMN
    body = BODY.replace("__VIOLET__", VIOLET)
    if dark:
        body = body.replace(".dark-code ", ".stApp ")
    else:
        body = "\n".join(l for l in body.splitlines() if not l.startswith(".dark-code"))
    return f"<style>:root{{{root}}}{scheme}{wrapper}{body}</style>"


def greeting(now: datetime | None = None) -> str:
    h = (now or datetime.now()).hour
    part = "morning" if h < 12 else "afternoon" if h < 18 else "evening"
    return f"Good {part}"
