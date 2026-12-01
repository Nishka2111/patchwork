CSS = """
<style>
:root { --pw-bg:#0a0c0f; --pw-panel:#101318; --pw-panel-2:#14181e; --pw-line:#242a32; --pw-text:#e8ebef; --pw-muted:#88919e; --pw-soft:#b9c0ca; --pw-accent:#a8e45c; --pw-purple:#9c8df5; }
.stApp { background:var(--pw-bg); color:var(--pw-text); font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
[data-testid="stHeader"] { background:rgba(10,12,15,.92); border-bottom:1px solid rgba(255,255,255,.035); }
[data-testid="stToolbar"] { right:1.5rem; }
button[data-testid="stAppDeployButton"], button[data-testid="stMainMenu"] { display:none!important; }
[data-testid="stSidebar"] { background:#0d1014; border-right:1px solid var(--pw-line); min-width:280px; }
[data-testid="stSidebar"] > div:first-child { padding-top:1.25rem; }
[data-testid="stSidebar"] * { color:var(--pw-text); }
[data-testid="stMain"] .block-container { max-width:1500px; padding:2.2rem 3.1rem 4rem; }
h1,h2,h3,h4 { color:var(--pw-text)!important; letter-spacing:-.035em!important; }
h1 { font-weight:650!important; }
h2,h3 { font-weight:600!important; }
p,li { color:var(--pw-soft); }
.pw-brand { display:flex; align-items:center; gap:10px; padding:3px 0 2px; }
.pw-mark { width:28px; height:28px; display:grid; place-items:center; border-radius:8px; color:#0a0c0f; background:var(--pw-accent); font-size:10px; font-weight:850; letter-spacing:-.07em; }
.pw-brand-name { color:#f0f2f5; font-size:15px; font-weight:700; letter-spacing:.13em; }
.pw-brand-sub { margin:4px 0 0 38px; color:#7c8591; font-size:11px; letter-spacing:.025em; }
.pw-section-label { color:#737d89; font-size:10px; font-weight:700; letter-spacing:.15em; text-transform:uppercase; margin:19px 0 9px; }
.pw-repo-card { background:linear-gradient(145deg,#151a20,#11151a); border:1px solid #29313a; border-radius:11px; padding:13px 14px; margin:9px 0 13px; }
.pw-repo-kicker { color:#7c8794; text-transform:uppercase; font-size:9px; letter-spacing:.14em; font-weight:700; }
.pw-repo-name { color:#ecf0f4; font-size:13px; font-weight:600; margin-top:5px; overflow-wrap:anywhere; }
.pw-repo-meta { color:#909aa6; font-size:11px; margin-top:5px; }
.pw-status { display:inline-flex; align-items:center; gap:7px; color:#b4c9a0; font-size:10px; letter-spacing:.08em; text-transform:uppercase; font-weight:650; }
.pw-status-dot { width:6px; height:6px; border-radius:100%; background:var(--pw-accent); box-shadow:0 0 9px rgba(168,228,92,.35); }
.pw-eyebrow { color:var(--pw-accent); font-size:10px; font-weight:700; letter-spacing:.19em; text-transform:uppercase; }
.pw-hero { padding:65px 0 44px; max-width:840px; }
.pw-hero h1 { font-size:clamp(40px,5.4vw,66px)!important; line-height:1.04!important; letter-spacing:-.065em!important; margin:17px 0 17px!important; }
.pw-hero-copy { max-width:660px; color:#9ba4af; font-size:16px; line-height:1.65; }
.pw-hero-rule { height:1px; background:linear-gradient(90deg,#303841,transparent); margin:25px 0 0; }
.pw-step { display:grid; grid-template-columns:36px 1fr; gap:11px; align-items:start; padding:15px 0; border-bottom:1px solid #20262d; }
.pw-step:last-child { border:0; }
.pw-step-no { color:var(--pw-accent); font:11px ui-monospace,monospace; padding-top:2px; }
.pw-step-title { color:#dfe4e9; font-size:13px; font-weight:600; }
.pw-step-copy { color:#858f9b; font-size:12px; line-height:1.55; margin-top:4px; }
.pw-overview { display:flex; align-items:center; justify-content:space-between; gap:20px; padding:0 0 21px; border-bottom:1px solid var(--pw-line); margin-bottom:20px; }
.pw-overview-title { font-size:22px; font-weight:650; letter-spacing:-.045em; color:#edf0f4; }
.pw-overview-sub { color:#7f8995; font-size:11px; margin-top:5px; }
.pw-inline-status { border:1px solid #2c3830; background:#131a15; border-radius:6px; padding:6px 9px; white-space:nowrap; }
.pw-stats { display:flex; align-items:center; flex-wrap:wrap; gap:0; padding:13px 0 19px; border-bottom:1px solid var(--pw-line); margin-bottom:22px; }
.pw-stat-item { padding:0 19px; border-right:1px solid #242a32; }
.pw-stat-item:first-child { padding-left:0; }
.pw-stat-item:last-child { border:0; }
.pw-stat-value { color:#e4e8ec; font:600 15px ui-monospace,monospace; }
.pw-stat-label { color:#77818d; font-size:9px; letter-spacing:.11em; text-transform:uppercase; margin-top:4px; }
.pw-lang { display:inline-block; margin:0 5px 4px 0; padding:4px 8px; border:1px solid #2a313a; border-radius:5px; color:#a6afba; background:#11151a; font-size:10px; }
.pw-panel-title { color:#dfe3e8; font-size:13px; font-weight:650; letter-spacing:.005em; margin:0 0 11px; }
.pw-panel-sub { color:#78828d; font-size:11px; margin-top:-6px; margin-bottom:13px; }
.pw-activity { position:relative; border-left:1px solid #303740; padding:0 0 17px 15px; margin-left:4px; }
.pw-activity:last-child { border-color:transparent; padding-bottom:3px; }
.pw-activity:before { content:""; position:absolute; width:6px; height:6px; border-radius:50%; background:#879c68; left:-3.5px; top:4px; }
.pw-activity b { font-size:11px; color:#d1d7de; font-weight:600; }
.pw-activity div { color:#838d98; font-size:10px; line-height:1.5; margin-top:4px; overflow-wrap:anywhere; }
.pw-empty { border:1px dashed #303740; border-radius:10px; padding:20px; color:#78838f; font-size:12px; line-height:1.6; }
.pw-answer-note { color:#79838f; font-size:10px; letter-spacing:.03em; margin:4px 0 8px; }
.pw-evidence-meta { display:flex; justify-content:space-between; gap:12px; color:#7e8995; font:10px ui-monospace,monospace; }
.pw-evidence-why { color:#9ca5b0; font-size:11px; line-height:1.5; margin:7px 0 10px; }
.pw-footer-note { color:#69737f; font-size:10px; line-height:1.6; border-top:1px solid #20262d; padding-top:10px; margin-top:15px; }
div[data-testid="stChatMessage"] { background:#11151a; border:1px solid #232a32; border-radius:10px; padding:15px 17px; margin:0 0 10px; }
div[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p { font-size:13px; line-height:1.68; }
div[data-testid="stChatInput"] { border:1px solid #3a444f!important; border-radius:9px!important; background:#11171d!important; cursor:text!important; }
div[data-testid="stChatInput"]:focus-within { border-color:#a8e45c!important; box-shadow:0 0 0 2px rgba(168,228,92,.18)!important; }
div[data-testid="stChatInput"] textarea { color:#eff2f5!important; font-size:13px!important; caret-color:#a8e45c!important; cursor:text!important; }
div[data-testid="stChatInput"] textarea::placeholder { color:#aab4bf!important; opacity:1!important; }
div[data-testid="stExpander"] { background:#101419; border:1px solid #252c34; border-radius:8px; }
div[data-testid="stExpander"] summary { color:#d7dde4; font-size:11px; }
div[data-testid="stFileUploader"] { background:#11151a; border:1px dashed #363e48; border-radius:9px; padding:7px; }
div[data-testid="stFileUploader"] section { border:0; }
div[data-testid="stFileUploader"] button { border:1px solid #39434e; background:#171c22; color:#e8ebef; border-radius:6px; }
div[data-testid="stButton"] button { border:1px solid #303740; border-radius:7px; background:#151a20; color:#d4dae1; font-size:11px; transition:all .15s ease; }
div[data-testid="stButton"] button:hover { border-color:#63784a; color:#e7f2dc; background:#1a2117; }
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div { border-color:#2d343d; border-radius:7px; background:#11151a; font-size:11px; }
div[data-testid="stMetric"] { background:transparent; border:0; padding:0; box-shadow:none; }
div[data-testid="stMetricLabel"] { color:#77818d!important; font-size:9px!important; letter-spacing:.1em; text-transform:uppercase; }
div[data-testid="stMetricValue"] { color:#e4e8ec!important; font:600 15px ui-monospace,monospace!important; }
div[data-testid="stButton"] button[kind="primary"], div[data-testid="stButton"] button[kind="primary"] *, [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"] * { background-color:#a8e45c!important; border-color:#a8e45c!important; color:#17210d!important; -webkit-text-fill-color:#17210d!important; font-weight:700!important; opacity:1!important; }
div[data-testid="stButton"] button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover { background-color:#b7ee72!important; border-color:#b7ee72!important; }
hr { border-color:#242a32!important; }
@media(max-width:900px) { [data-testid="stMain"] .block-container { padding:1.4rem 1.1rem 3rem; } .pw-hero { padding-top:34px; } .pw-overview { align-items:flex-start; flex-direction:column; } .pw-stat-item { padding:0 11px; } }
</style>
"""
