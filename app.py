
st.markdown("---")
st.header("📸 Mac Camera & Batch Cover Collector (Up to 5 Comics)")
st.caption("Snap covers with your Mac camera or upload up to 5 scans at once, review the batch table, and save with your Admin PIN.")

st.markdown("""
<style>
div[data-testid="stCameraInput"] {
    max-width: 380px !important;
}
div[data-testid="stCameraInput"] video, div[data-testid="stCameraInput"] img {
    max-height: 280px !important;
    object-fit: cover !important;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

if "scan_batch" not in st.session_state:
    st.session_state["scan_batch"] = []

cam_col, batch_col = st.columns([1, 1.4])

with cam_col:
    scan_mode = st.radio("Capture Mode:", ["Mac Camera (1 by 1)", "Batch Upload (Up to 5 Scans)"], horizontale)
    current_count = len(st.session_state["scan_batch"])
    st.markdown(f"**Batch Queue Capacity:** `{current_count} / 5` comics staged")

    if current_count >= 5:
        st.warning("Batch limit reached (5/5). Save or clear your current batch before scanning more.")
    elif scan_mode == "Mac Camera (1 by 1)":
        cam_img = st.camera_input("Align cover in frame")
        if cam_img is not None and st.button("➕ Scan & Add to Batch"):
            with st.spinner("Running OCR & Metron lookup..."):
                from cover_scanner import extract_cover_tt, lookup_metron_issue, classify_era
                lines = extract_cover_text(cam_img)
                series = next((t for t in lines if len(t) > 3 and not t.isdigit()), "Scanned Comic")
                num = next((t.lstrip("#") for t in lines if re.match(r"^#?\d+$", t)), "1")
                hits = lookup_metron_issue(series, num)
                era_guess = classify_era(hits["cover_date"]) if hits else "Modern"
                title_guess = hits["issue"] if hits and hits.get("issue") else f"{series} #{num}"
                st.session_state["scan_batch"].append({
                    "Comic Title & Issue": title_guess,
                    "Era": era_guess,
                    "Grade": "Near Mint/Mint",
                    "Copies": 1,
                    "Cost ($)": 4.99,
                    "Value ($)": 5.74
                })
                st.rerun()
    else:
        uploads = st.file_uploader("Select up to 5 cover images", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
        if uploads:
            slots_left = 5 - current_count
            if len(uploads) > slots_left:
                st.warning(f"Only taking the first {slots_left} file(s) to stay within the 5-comic batch limit.")
            if st.button("➕ Scan Selected Files into Batch"):
                with st.spinner("Running batch OCR & Metron lookup..."):
                    from cover_scanner import extract_cover_text, lookup_metron_issue, classify_era
                    for f in uploads[:slots_left]:
                        lines = extract_cover_text(f)
                        series = next((t for t in lines if len(t) > 3 and not t.isdigit()), f.name.rsplit(".", 1))
                        num = next((t.lstrip("#") for t in lines if re.match(r"^#?\d+$", t)), "1")
                        hits = lookup_metron_issue(series, num)
                        era_guess = classify_era(hits["cover_date"]) if hits else "Modern"
                        title_guess = hits["issue"] if hits and hits.get("issue") else f"{series} #{num}"
                        st.session_state["scan_batch"].append({
                            "Comic Title & Issue": title_guess,
                            "Era": era_guess,
                            "Grade": "Near Mint/Mint",
                            "Copies": 1,
                            "Cost ($)": 4.99,
                            "Value ($)": 5.74
                        })
                    st.rerun()

with batch_col:
    st.subheader("Staged Batch Editor (Edit Before Saving)")
    if not st.session_state["scan_batch"]:
        st.info("Your batch queue is empty. Snap or upload up to 5 comic covers on the left to stage them here.")
    else:
        edited_df = st.data_editor(
            pd.DataFrame(st.session_state["scan_batch"]),
            num_rows="fixed",
            use_container_width=True,
            column_config={
                "Era": st.column_config.SelectboxColumn("Era", options=["Modern", "Copper", "Bronze", "Silver", "Golden"]),
                "Grade": st.column_config.SelectboxColumn("Grade", options=["Near Mint/Mint", "Very Fine", "CGC 9.8", "CGC 9.6", "CGC 9.4"]),
                "Copies": st.column_config.NumberColumn("Copies", min_value=1, max_value=10, step=1),
                "Cost ($)": st.column_config.NumberColumn("Cost ($)", min_value=0.0, step=0.25, format="$%.2f"),
                "Value ($)": st.column_config.NumberColumn("Value ($)", min_value=0.0, step=0.25, format="$%.2f"),
            }
        )

        b_col1, b_col2 = st.columns([2, 1])
        admin_pin = b_col1.text_input("Admin PIN (Required to Save Batch)", type="password", placeholder="Enter your PIN")
        if b_col2.button("🗑️ Clear Batch"):
            st.session_state["scan_batch"] = []
            st.rerun()

        if st.button("💾 Save All Staged Comics to Collection"):
            expected_pin = os.getenv("ADMIN_PIN", "2026")
            if admin_pin != expected_pin:
                st.error("Invalid Admin PIN — demo visitors cannot modify your live collection.")
            else:
                from cover_scanner import append_batch_to_collection
                total_books, added_cnt = append_batch_to_collection(edited_df.to_dict("records"))
                st.session_state["scan_batch"] = []
                st.success(f"Batch saved! Added {added_cnt} new copy/copies. Total collection: {total_books} books.")

st.markdown("---")
st.header("📸 Mac Camera & Batch Cover Collector (Up to 5 Comics)")
st.caption("Snap covers with your Mac camera or upload up to 5 scans at once, review the batch table, and save with your Admin PIN.")

st.markdown("""
<style>
div[data-testid="stCameraInput"] {
    max-width: 380px !important;
}
div[data-testid="stCameraInput"] video, div[data-testid="stCameraInput"] img {
    max-height: 280px !important;
    object-fit: cover !important;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

if "scan_batch" not in st.session_state:
    st.session_state["scan_batch"] = []

cam_col, batch_col = st.columns([1, 1.4])

with cam_col:
    scan_mode = st.radio("Capture Mode:", ["Mac Camera (1 by 1)", "Batcload (Up to 5 Scans)"], horizontal=True)
    current_count = len(st.session_state["scan_batch"])
    st.markdown(f"**Batch Queue Capacity:** `{current_count} / 5` comics staged")

    if current_count >= 5:
        st.warning("Batch limit reached (5/5). Save or clear your current batch before scanning more.")
    elif scan_mode == "Mac Camera (1 by 1)":
        cam_img = st.camera_input("Align cover in frame")
        if cam_img is not None and st.button("➕ Scan & Add to Batch"):
            with st.spinner("Running OCR & Metron lookup..."):
                from cover_scanner import extract_cover_text, lookup_metron_issue, classify_era
                lines = extract_cover_text(cam_img)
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
                    "Value ($)": 5.74
                })
                st.rerun()
    else:
        uploads = st.file_uploader("Select up to 5 cover images", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
        if uploads:
            slots_left = 5 - current_count
            if len(uploads) > slots_left:
                st.warning(f"Only taking the first {slots_left} file(s) to stay within the 5-comic batch limit.")
            if st.button("➕ Scan Selected Files into Batch"):
                with st.spinner("Running batch OCR & Metron lookup..."):
                    from cover_scanner import extract_cover_text, lkup_metron_issue, classify_era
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
                            "Value ($)": 5.74
                        })
                    st.rerun()

with batch_col:
    st.subheader("Staged Batch Editor (Edit Before Saving)")
    if not st.session_state["scan_batch"]:
        st.info("Your batch queue is empty. Snap or upload up to 5 comic covers on the left to stage them here.")
    else:
        edited_df = st.data_editor(
            pd.DataFrame(st.session_state["scan_batch"]),
            num_rows="fixed",
            use_container_width=True,
            column_config={
                "Era": st.column_config.SelectboxColumn("Era", options=["Modern", "Copper", "Bronze", "Silver", "Golden"]),
                "Grade": st.column_config.SelectboxColumn("Grade", options=["Near Mint/Mint", "Very Fine", "CGC 9.8", "CGC 9.6", "CGC 9.4"]),
                "Copies": st.column_config.NumberColumn("Copies", min_value=1, max_value=10, step=1),
                "Cost ($)": st.column_config.NumberColumn("Cost ($)", min_value=0.0, step=0.25, format="$%.2f"),
                "Value ($)": st.column_config.NumberColumn("Value ($)", min_value=0.0, step=0.25, format="$%.2f"),
            }
        )

        b_col1, b_col2 = st.columns([2, 1])
        admin_pin = b_col1.text_input("Admin PIN (Required to Save Batch)", type="password", placeholder="Enter your PIN")
        if b_col2.button("🗑️ Clear Batch"):
            st.session_state["scan_batch"] = []
            st.rerun()

        if st.button("💾 Save All Staged Comics to Collection"):
            expected_pin = os.getenv("ADMIN_PIN", "2026")
            if admin_pin != expected_pin:
                st.error("Invalid Admin PIN — demo visitors cannot modify your live collection.")
            else:
                from cover_scanner import append_batch_to_collection
                total_books, added_cnt = append_batch_to_collection(edited_df.to_dict("records")          st.session_state["scan_batch"] = []
                st.success(f"Batch saved! Added {added_cnt} new copy/copies. Total collection: {total_books} books.")
