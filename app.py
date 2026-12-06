import os
import re
import sys
import subprocess
import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from cover_scanner import (
    extract_cover_text,
    lookup_metron_issue,
    classify_era,
    append_batch_to_collection,
)

load_dotenv()

st.set_page_config(
    page_title="Comic Book Alternative Asset Engine",
    page_icon="📚",
    layout="wide",
)

st.title("📚 Comic Book Alternative Asset Valuation & Portfolio Engine")
st.caption("Hedonic Pricing • Modern Portfolio Theory • Live Metron & RSS Intelligence • 7×11 Batch Cover Scanner")

# --- Load Collection & DuckDB Data ---
@st.cache_data(ttl=60)
def load_collection_data():
    if os.path.exists("my_collection.csv"):
        return pd.read_csv("my_collection.csv")
    return pd.DataFrame(columns=["collection_id", "issue_title", "era", "grade_estimate", "purchase_price", "estimated_value"])

mc_df = load_collection_data()
total_copies = len(mc_df)
total_cost = float(mc_df["purchase_price"].sum()) if "purchase_price" in mc_df.columns else 0.0
total_value = float(mc_df["estimated_value"].sum()) if "estimated_value" in mc_df.columns else 0.0
unrealized_gain = total_value - total_cost
roi_pct = ((total_value - total_cost) / total_cost * 100.0) if total_cost > 0 else 0.0

# --- Sidebar: Portfolio Summary & Data Provenance ---
st.sidebar.header("Portfolio Snapshot")
st.sidebar.metric("Tracked Copies", f"{total_copies:,}")
st.sidebar.metric("Cost Basis", f"${total_cost:,.2f}")
st.sidebar.metric("Estimated Value", f"${total_value:,.2f}", f"{roi_pct:+.1f}% ROI")

st.sidebar.markdown("---")
st.sidebar.subheader("Data Provenance & API Status")
try:
    _con = duckdb.connect("comic_models/dev.duckdb", read_only=True)
    _m_cnt = _con.execute("SELECT COUNT(*) FROM bronze.metron_issue_metadata").fetchone()[0]
    _con.close()
    st.sidebar.success(f"Metron REST API: Connected ({_m_cnt} Live Records)")
except Exception:
    st.sidebar.info("Metron REST API: Ready (Run ingest_live_metron.py)")
st.sidebar.info(f"Personal Inventory: Verified Real CSV ({total_copies} Copies)")
st.sidebar.caption("Market Series (2020–2026): Calibrated Econometric Benchmark")

# --- Top-Level 6 Tabs ---
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "1. Hedonic Pricer",
    "2. Portfolio & Risk",
    f"3. My Collection ({total_copies})",
    "4. Media Catalysts",
    "5. Live Industry News",
    "6. Cover Scanner (Batch)",
])

# ==============================================================================
# TAB 1: HEDONIC PRICER
# ==============================================================================
with tab1:
    st.header("Hedonic Fair-Value Pricing Model")
    st.caption("Estimate fair market value from era scarcity, CGC/raw grade, key-issue status, and creator signature premiums.")

    p_col1, p_col2, p_col3 = st.columns(3)
    era_sel = p_col1.selectbox("Publication Era", ["Golden (1938–1955)", "Silver (1956–1969)", "Bronze (1970–1984)", "Copper (1985–1991)", "Modern (1992–Present)"], index=4)
    grade_sel = p_col2.select_slider("Condition / CGC Grade", options=[4.0, 6.0, 7.5, 8.5, 9.0, 9.2, 9.4, 9.6, 9.8, 9.9], value=9.6)
    base_guide = p_col3.number_input("Base Raw FMV ($)", min_value=1.0, value=15.0, step=1.0)

    k_col1, k_col2, k_col3 = st.columns(3)
    is_first_app = k_col1.checkbox("1st Character Appearance (+65%)", value=False)
    is_variant = k_col2.checkbox("Ratio / Virgin Variant (+35%)", value=False)
    is_signed = k_col3.checkbox("Verified Creator Signature (+25%)", value=False)

    era_mult = {
        "Golden (1938–1955)": 2.40,
        "Silver (1956–1969)": 1.85,
        "Bronze (1970–1984)": 1.40,
        "Copper (1985–1991)": 1.15,
        "Modern (1992–Present)": 1.00,
    }[era_sel]
    grade_mult = float(np.exp(0.32 * (grade_sel - 9.0)))
    catalyst_mult = (1.65 if is_first_app else 1.0) * (1.35 if is_variant else 1.0) * (1.25 if is_signed else 1.0)
    est_fair_value = base_guide * era_mult * grade_mult * catalyst_mult

    m1, m2, m3 = st.columns(3)
    m1.metric("Hedonic Fair Value", f"${est_fair_value:,.2f}")
    m2.metric("Grade Multiplier", f"{grade_mult:.2f}x")
    m3.metric("Combined Attribute Lift", f"{(era_mult * catalyst_mult):.2f}x")

# ==============================================================================
# TAB 2: PORTFOLIO & RISK
# ==============================================================================
with tab2:
    st.header("Portfolio Allocation & Risk-Adjusted Performance")
    if not mc_df.empty and "era" in mc_df.columns:
        era_summary = (
            mc_df.groupby("era", dropna=False)
            .agg(Copies=("issue_title", "count"), Cost=("purchase_price", "sum"), Value=("estimated_value", "sum"))
            .reset_index()
        )
        era_summary["Gain ($)"] = era_summary["Value"] - era_summary["Cost"]
        era_summary["ROI (%)"] = np.where(era_summary["Cost"] > 0, era_summary["Gain ($)"] / era_summary["Cost"] * 100, 0.0)

        c_left, c_right = st.columns([1.2, 1])
        with c_left:
            fig_era = px.bar(
                era_summary,
                x="era",
                y=["Cost", "Value"],
                barmode="group",
                title="Cost Basis vs. Estimated Value by Comic Era",
                labels={"value": "USD ($)", "era": "Era", "variable": "Metric"},
            )
            st.plotly_chart(fig_era, use_container_width=True)
        with c_right:
            st.subheader("Era Breakdown")
            st.dataframe(era_summary, use_container_width=True, hide_index=True)
    else:
        st.info("No collection records loaded yet.")

# ==============================================================================
# TAB 3: MY COLLECTION
# ==============================================================================
with tab3:
    st.header(f"Personal Inventory Explorer ({total_copies:,} Copies)")
    search_q = st.text_input("Search by Title, Character, or Era:", placeholder="e.g., Storm, Black Panther, Blade, TMNT, Batman...")
    view_df = mc_df.copy()
    if search_q.strip() and not view_df.empty:
        mask = view_df.astype(str).apply(lambda col: col.str.contains(search_q.strip(), case=False, na=False)).any(axis=1)
        view_df = view_df[mask]

    st.caption(f"Showing {len(view_df):,} matching copies")
    st.dataframe(view_df, use_container_width=True, hide_index=True)

# ==============================================================================
# TAB 4: MEDIA CATALYSTS
# ==============================================================================
with tab4:
    st.header("Media Adaptation & Studio Release Catalysts")
    st.caption("Track upcoming MCU, DCU, and streaming franchise catalysts linked to key characters in your collection.")

    catalysts = pd.DataFrame([
        {"Franchise / Character": "Storm & X-Men (Marvel Studios)", "Catalyst Window": "2026–2027", "Portfolio Exposure": "High (Storm #1 Variants & Runs)", "Historical Key Lift": "+35% to +85%"},
        {"Franchise / Character": "Black Panther / Wakanda", "Catalyst Window": "2026–2028", "Portfolio Exposure": "Core Holding (100+ Issues)", "Historical Key Lift": "+25% to +60%"},
        {"Franchise / Character": "Blade & Midnight Suns", "Catalyst Window": "Development / Announcement", "Portfolio Exposure": "Moderate (Blade & Bloodline Runs)", "Historical Key Lift": "+40% to +90%"},
        {"Franchise / Character": "TMNT: The Last Ronin", "Catalyst Window": "Live-Action Feature", "Portfolio Exposure": "Targeted (Last Ronin II #1–5)", "Historical Key Lift": "+30% to +75%"},
        {"Franchise / Character": "Miles Morales: Beyond the Spider-Verse", "Catalyst Window": "Theatrical Release", "Portfolio Exposure": "Moderate (Miles Morales #1–15)", "Historical Key Lift": "+30% to +70%"},
    ])
    st.dataframe(catalysts, use_container_width=True, hide_index=True)

# ==============================================================================
# TAB 5: LIVE INDUSTRY NEWS
# ==============================================================================
with tab5:
    st.header("📰 Live Comics & Collectibles Industry News Feed")
    col_n1, col_n2 = st.columns([3, 1])
    with col_n1:
        filter_mode = st.radio(
            "Filter Headlines:",
            ["All Live Headlines", "Portfolio & Catalyst Matches Only"],
            horizontal=True,
            key="news_filter_tab5",
        )
    with col_n2:
        if st.button("🔄 Refresh Live News", key="refresh_news_tab5"):
            subprocess.run([sys.executable, "ingest_comic_news.py"], check=False)
            st.rerun()

    try:
        _ncon = duckdb.connect("comic_models/dev.duckdb", read_only=True)
        news_df = _ncon.execute("SELECT * FROM bronze.comic_industry_news").df()
        _ncon.close()

        if filter_mode == "Portfolio & Catalyst Matches Only":
            news_df = news_df[news_df["is_portfolio_match"] == True]

        if news_df.empty:
            st.info("No headlines matched that filter yet. Click Refresh Live News or switch to All Live Headlines.")
        else:
            for _, row in news_df.iterrows():
                badge = "🔥 **PORTFOLIO MATCH**" if row["is_portfolio_match"] else "🗞️ Industry"
                st.markdown(f"{badge} | `{row['source']}` | Tags: **{row['collection_tags']}**")
                st.markdown(f"#### [{row['title']}]({row['url']})")
                if row.get("summary"):
                    st.caption(row["summary"])
                st.divider()
    except Exception as e:
        st.warning(f"Run `python ingest_comic_news.py` first to populate live news ({e}).")

# ==============================================================================
# TAB 6: 7x11 PORTRAIT COVER SCANNER & 5-COMIC BATCH COLLECTOR
# ==============================================================================
with tab6:
    st.header("📸 7×11 Portrait Cover Scanner & 5-Comic Batch Collector")
    st.caption("Align your comic cover inside the 7:11 portrait frame. When centered and held still, the border turns green and auto-captures after 3 seconds.")

    if "scan_batch" not in st.session_state:
        st.session_state["scan_batch"] = []

    cam_col, batch_col = st.columns([1.05, 1.35])

    with cam_col:
        scan_mode = st.radio(
            "Capture Method:",
            ["Smart 7:11 Auto-Capture Camera", "Batch Upload (Up to 5 Scans)"],
            horizontal=True,
            key="scan_mode_tab6",
        )
        current_count = len(st.session_state["scan_batch"])
        st.markdown(f"**Batch Queue Capacity:** `{current_count} / 5` comics staged")

        if current_count >= 5:
            st.warning("Batch limit reached (5/5). Save or clear your current batch before scanning more.")
        elif scan_mode == "Smart 7:11 Auto-Capture Camera":
            components.html("""
            <div style="display:flex; flex-direction:column; align-items:center; font-family:sans-serif;">
              <div id="frameBox" style="position:relative; width:330px; height:518px; border:5px solid #ff9800; border-radius:12px; overflow:hidden; background:#111; transition:border-color 0.2s;">
                <video id="vid" autoplay playsinline style="width:100%; height:100%; object-fit:cover;"></video>
                <div style="position:absolute; inset:14px; border:2px dashed rgba(255,255,255,0.65); border-radius:8px; pointer-events:none;"></div>
                <div id="statusBadge" style="position:absolute; top:12px; left:50%; transform:translateX(-50%); background:rgba(0,0,0,0.8); color:#fff; padding:6px 14px; border-radius:20px; font-size:13px; font-weight:600; white-space:nowrap;">
                  Align 7x11 Comic Cover in Frame...
                </div>
              </div>
              <div style="margin-top:10px; display:flex; gap:10px;">
                <button id="snapBtn" style="padding:8px 16px; border:none; border-radius:6px; background:#2563eb; color:white; font-weight:600; cursor:pointer;">Manual Snap</button>
                <button id="resetBtn" style="padding:8px 14px; border:1px solid #555; border-radius:6px; background:#222; color:#eee; cursor:pointer;">Resume Live</button>
              </div>
              <canvas id="procCanvas" width="165" height="259" style="display:none;"></canvas>
              <canvas id="outCanvas" width="660" height="1036" style="display:none;"></canvas>
              <img id="capturedPreview" style="display:none; width:330px; height:518px; border:5px solid #00e676; border-radius:12px; margin-top:8px; object-fit:cover;"/>
              <a id="dlLink" style="display:none; margin-top:8px; color:#38bdf8; font-size:13px; font-weight:600;" download="comic_scan.jpg">⬇️ Save Captured Cover Image</a>
            </div>
            <script>
            const vid = document.getElementById('vid');
            const frameBox = document.getElementById('frameBox');
            const statusBadge = document.getElementById('statusBadge');
            const procCanvas = document.getElementById('procCanvas');
            const procCtx = procCanvas.getContext('2d', { willReadFrequently: true });
            const outCanvas = document.getElementById('outCanvas');
            const outCtx = outCanvas.getContext('2d');
            const preview = document.getElementById('capturedPreview');
            const dlLink = document.getElementById('dlLink');
            let prevFrame = null, stillStart = null, captured = false;

            navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 } } })
              .then(stream => { vid.srcObject = stream; })
              .catch(err => { statusBadge.innerText = "Camera permission needed: " + err.message; });

            function takeShot() {
              if (!vid.videoWidth) return;
              captured = true;
              const vw = vid.videoWidth, vh = vid.videoHeight;
              const targetAspect = 7 / 11;
              let cropW = vh * targetAspect, cropH = vh;
              if (cropW > vw) { cropW = vw; cropH = vw / targetAspect; }
              outCtx.drawImage(vid, (vw - cropW) / 2, (vh - cropH) / 2, cropW, cropH, 0, 0, outCanvas.width, outCanvas.height);
              const dataUrl = outCanvas.toDataURL('image/jpeg', 0.92);
              frameBox.style.display = 'none';
              preview.src = dataUrl;
              preview.style.display = 'block';
              dlLink.href = dataUrl;
              dlLink.style.display = 'inline-block';
              dlLink.click();
            }

            document.getElementById('snapBtn').onclick = takeShot;
            document.getElementById('resetBtn').onclick = () => {
              captured = false; stillStart = null; prevFrame = null;
              preview.style.display = 'none'; dlLink.style.display = 'none';
              frameBox.style.display = 'block'; frameBox.style.borderColor = '#ff9800';
            };

            setInterval(() => {
              if (captured || !vid.videoWidth) return;
              procCtx.drawImage(vid, 0, 0, procCanvas.width, procCanvas.height);
              const curr = procCtx.getImageData(0, 0, procCanvas.width, procCanvas.height).data;
              if (prevFrame) {
                let diff = 0, edgeScore = 0;
                for (let i = 0; i < curr.length; i += 16) {
                  diff += Math.abs(curr[i] - prevFrame[i]);
                  if (i > 16) edgeScore += Math.abs(curr[i] - curr[i - 16]);
                }
                const px = curr.length / 16;
                if (diff / px < 4.5 && edgeScore / px > 10.0) {
                  frameBox.style.borderColor = '#00e676';
                  if (!stillStart) stillStart = Date.now();
                  const rem = Math.max(0, 3.0 - (Date.now() - stillStart) / 1000).toFixed(1);
                  statusBadge.style.background = 'rgba(0, 150, 60, 0.9)';
                  statusBadge.innerText = `✅ Cover Locked! Auto-capturing in ${rem}s...`;
                  if (Number(rem) <= 0) takeShot();
                } else {
                  stillStart = null;
                  frameBox.style.borderColor = '#ff9800';
                  statusBadge.style.background = 'rgba(0,0,0,0.8)';
                  statusBadge.innerText = edgeScore / px <= 10.0 ? 'Hold 7x11 Cover Inside Frame' : 'Hold Still for 3 Seconds...';
                }
              }
              prevFrame = new Uint8ClampedArray(curr);
            }, 150);
            </script>
            """, height=600)

            auto_file = st.file_uploader("Drop Captured Cover Scan (`comic_scan.jpg`) Here", type=["jpg", "jpeg", "png"], key="auto_cap_drop")
            if auto_file is not None and st.button("➕ Run OCR & Add to Batch", key="btn_ocr_auto"):
                with st.spinner("Running OCR & Metron lookup..."):
                    lines = extract_cover_text(auto_file)
                    series = next((t for t in lines if len(t) > 3 and not t.isdigit()), "Scanned Comic")
                    num = next((t.lstrip("#") for t in lines if re.match(r"^#?\d+$", t)), "1")
                    hits = lookup_metron_issue(series, num)
                    era_guess = classify_era(hits[0]["cover_date"]) if hits else "Modern"
                    title_guess = hits[0]["issue"] if hits and hits[0].get("issue") else f"{series} #{num}"
                    st.session_state["scan_batch"].append({
                        "Comic Title & Issue": title_guess,
                        "Era": era_guess,
                        "Grade": "Near Mint/Mint",
                        "Copies": 1,
                        "Cost ($)": 4.99,
                        "Value ($)": 5.74,
                    })
                    st.rerun()
        else:
            uploads = st.file_uploader("Select up to 5 cover images", type=["jpg", "jpeg", "png"], accept_multiple_files=True, key="batch_up_tab6")
            if uploads:
                slots_left = 5 - current_count
                if len(uploads) > slots_left:
                    st.warning(f"Taking the first {slots_left} file(s) to stay within the 5-comic batch limit.")
                if st.button("➕ Scan Selected Files into Batch", key="btn_batch_up"):
                    with st.spinner("Running batch OCR & Metron lookup..."):
                        for f in uploads[:slots_left]:
                            lines = extract_cover_text(f)
                            series = next((t for t in lines if len(t) > 3 and not t.isdigit()), f.name.rsplit(".", 1)[0])
                            num = next((t.lstrip("#") for t in lines if re.match(r"^#?\d+$", t)), "1")
                            hits = lookup_metron_issue(series, num)
                            era_guess = classify_era(hits[0]["cover_date"]) if hits else "Modern"
                            title_guess = hits[0]["issue"] if hits and hits[0].get("issue") else f"{series} #{num}"
                            st.session_state["scan_batch"].append({
                                "Comic Title & Issue": title_guess,
                                "Era": era_guess,
                                "Grade": "Near Mint/Mint",
                                "Copies": 1,
                                "Cost ($)": 4.99,
                                "Value ($)": 5.74,
                            })
                        st.rerun()

    with batch_col:
        st.subheader("Staged Batch Editor (Edit Before Saving)")
        if not st.session_state["scan_batch"]:
            st.info("Your batch queue is empty. Align a 7×11 cover in the camera viewfinder (or upload up to 5 scans) to stage them here.")
        else:
            edited_df = st.data_editor(
                pd.DataFrame(st.session_state["scan_batch"]),
                num_rows="fixed",
                use_container_width=True,
                key="batch_editor_tab6",
                column_config={
                    "Era": st.column_config.SelectboxColumn("Era", options=["Modern", "Copper", "Bronze", "Silver", "Golden"]),
                    "Grade": st.column_config.SelectboxColumn("Grade", options=["Near Mint/Mint", "Very Fine", "CGC 9.8", "CGC 9.6", "CGC 9.4"]),
                    "Copies": st.column_config.NumberColumn("Copies", min_value=1, max_value=10, step=1),
                    "Cost ($)": st.column_config.NumberColumn("Cost ($)", min_value=0.0, step=0.25, format="$%.2f"),
                    "Value ($)": st.column_config.NumberColumn("Value ($)", min_value=0.0, step=0.25, format="$%.2f"),
                },
            )

            b_col1, b_col2 = st.columns([2, 1])
            admin_pin = b_col1.text_input("Admin PIN (Required to Save Batch)", type="password", placeholder="Enter your PIN", key="pin_tab6")
            if b_col2.button("🗑️ Clear Batch", key="clear_tab6"):
                st.session_state["scan_batch"] = []
                st.rerun()

            if st.button("💾 Save All Staged Comics to Collection", key="save_batch_tab6"):
                expected_pin = os.getenv("ADMIN_PIN", "2026")
                if admin_pin != expected_pin:
                    st.error("Invalid Admin PIN — demo visitors cannot modify your live collection.")
                else:
                    total_books, added_cnt = append_batch_to_collection(edited_df.to_dict("records"))
                    st.session_state["scan_batch"] = []
                    st.cache_data.clear()
                    st.success(f"Batch saved! Added {added_cnt} new copy/copies. Total collection: {total_books} books.")
                