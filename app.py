import json
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config.firebase_config import is_firebase_available, get_web_api_key
from modules.auth_service import register_user, login_user, get_current_user, logout_user
from modules.firebase_storage import upload_resume_to_storage, delete_resume_from_storage
from modules.firebase_service import (
    save_user_analysis, get_user_analyses, delete_user_analysis, get_user_dashboard_stats
)
from database.db import initialize_database
from modules.resume_parser import extract_resume_text, get_resume_metadata
from modules.text_cleaner import clean_text
from modules.skill_extractor import extract_skills, group_skills_by_category
from modules.education_extractor import extract_education_indicators
from modules.recommendation_engine import recommend_roles, load_job_roles
from modules.skill_gap_analyzer import get_learning_recommendations, calculate_skill_readiness
from modules.explainability_engine import get_fairness_disclaimer
from modules.report_generator import generate_pdf_report
from utils.validators import validate_upload

# Page Configuration
st.set_page_config(
    page_title="Cloud AI Resume Screening & Recommendation System",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database Schema & Custom CSS
initialize_database()

CSS_PATH = Path(__file__).resolve().parent / "assets" / "styles.css"
if CSS_PATH.exists():
    css_text = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)

# Session State Initialization
if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "authenticated_user" not in st.session_state:
    st.session_state.authenticated_user = None

# Sidebar Authentication & Navigation
st.sidebar.markdown("## ☁️ Resume AI Cloud System")
st.sidebar.caption("Firebase Auth + Firestore + Cloud Storage + SBERT NLP")

user = get_current_user()

if user:
    st.sidebar.markdown(f"👤 **Logged in as:** `{user['email']}`")
    st.sidebar.caption(f"UID: `{user['uid'][:12]}...`")
    if st.sidebar.button("🔒 Logout", use_container_width=True):
        logout_user()
        st.rerun()
else:
    with st.sidebar.expander("🔑 Firebase User Account (Login / Register)", expanded=True):
        auth_mode = st.radio("Choose Action", ["Login", "Register", "Demo Guest Mode"], label_visibility="collapsed")
        
        if auth_mode == "Login":
            l_email = st.text_input("Email", key="login_email")
            l_pass = st.text_input("Password", type="password", key="login_pass")
            if st.button("Log In", type="primary", use_container_width=True):
                if l_email and l_pass:
                    success, msg, u_data = login_user(l_email, l_pass)
                    if success:
                        st.session_state.authenticated_user = u_data
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Please enter email and password.")

        elif auth_mode == "Register":
            r_name = st.text_input("Full Name", key="reg_name")
            r_email = st.text_input("Email", key="reg_email")
            r_pass = st.text_input("Password (min 6 chars)", type="password", key="reg_pass")
            if st.button("Create Account", type="primary", use_container_width=True):
                if r_email and r_pass and len(r_pass) >= 6:
                    success, msg, u_data = register_user(r_email, r_pass, r_name)
                    if success:
                        st.session_state.authenticated_user = u_data
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Provide valid email and password (min 6 characters).")

        elif auth_mode == "Demo Guest Mode":
            if st.button("⚡ Continue as Guest", use_container_width=True):
                st.session_state.authenticated_user = {
                    "uid": "guest_user_demo",
                    "email": "guest@resume.ai",
                    "display_name": "Guest User",
                    "id_token": "guest_token"
                }
                st.rerun()

current_uid = user["uid"] if user else "guest_user_demo"

page = st.sidebar.radio(
    "Navigation Menu",
    [
        "📊 Executive Dashboard",
        "📄 Resume Screening & Analysis",
        "🎯 Skill Gap & Learning Hub",
        "📜 Screening History & Logs",
        "🔍 Job Role Explorer",
        "⚖️ Explainability & Ethics (Viva Guide)"
    ]
)

st.sidebar.divider()
cloud_status_text = "☁️ Firebase Firestore & Storage Synced" if is_firebase_available() else "💾 Local Mode (Set FIREBASE_WEB_API_KEY in .env for Cloud Sync)"
st.sidebar.caption(cloud_status_text)
st.sidebar.info("💡 **Academic Note**: Score outputs are explainable screening indicators designed to assist recruiters, not automated hiring decisions.")


# ==============================================================================
# PAGE 1: EXECUTIVE DASHBOARD
# ==============================================================================
if page == "📊 Executive Dashboard":
    head_col1, head_col2 = st.columns([3, 1])
    with head_col1:
        st.markdown('<div class="main-title">Executive Dashboard</div>', unsafe_allow_html=True)
        st.markdown('<div class="subtitle">Real-time user-specific screening metrics, Cloud Firestore sync, and candidate skill analytics.</div>', unsafe_allow_html=True)
    with head_col2:
        if is_firebase_available():
            st.markdown('<br/><div class="status-badge"><span class="pulse-dot"></span> Firebase Cloud Connected</div>', unsafe_allow_html=True)
        else:
            st.markdown('<br/><div class="status-badge" style="background:#FFFBEB; color:#B45309; border-color:#FCD34D;">💾 Local SQLite Mode</div>', unsafe_allow_html=True)
    
    stats = get_user_dashboard_stats(current_uid)
    
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Resumes Analyzed", stats["total_resumes"], help="Unique candidate resumes uploaded by current user")
    with c2:
        st.metric("Average Match Score", f"{stats['avg_score']:.1f}%", help="Mean combined similarity score across user runs")
    with c3:
        st.metric("Eligible Candidates (≥80%)", stats["eligible_count"], help="Candidates meeting the 80% qualification benchmark")
    with c4:
        st.metric("Available Job Profiles", len(load_job_roles()), help="Taxonomy target job profiles")
        
    st.divider()
    
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("📊 Top Matched Job Roles")
        if stats["top_roles"]:
            df_roles = pd.DataFrame(list(stats["top_roles"].items()), columns=["Job Role", "Match Count"])
            fig_roles = px.bar(
                df_roles,
                x="Match Count",
                y="Job Role",
                orientation="h",
                color="Match Count",
                color_continuous_scale="Viridis",
                title="Most Frequently Matched Target Roles"
            )
            fig_roles.update_layout(yaxis={'categoryorder': 'total ascending'}, height=340, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_roles, use_container_width=True)
        else:
            st.info("No candidate analyses logged for current user yet. Upload a resume to populate charts.")

    with col_right:
        st.subheader("🎯 Target Category Distribution")
        if stats["category_counts"]:
            df_cats = pd.DataFrame(list(stats["category_counts"].items()), columns=["Category", "Count"])
            fig_cats = px.pie(
                df_cats,
                names="Category",
                values="Count",
                hole=0.45,
                color_discrete_sequence=px.colors.qualitative.Bold,
                title="Target Job Category Breakdown"
            )
            fig_cats.update_layout(height=340, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_cats, use_container_width=True)
        else:
            st.info("No category data available yet.")

    st.divider()
    st.subheader("📜 Recent Candidate Screening Activity")
    history = get_user_analyses(current_uid, limit=5)
    if history:
        history_df = pd.DataFrame([
            {
                "ID": f"#{str(item.get('id', ''))[:8]}",
                "File Name": item.get("file_name", "Resume"),
                "Top Matched Role": item.get("role_name", "N/A"),
                "Combined Match": f"{item.get('combined_score', 0.0):.1f}%",
                "Eligibility": "✅ Eligible (≥ 80%)" if item.get("combined_score", 0.0) >= 80.0 else "⚠️ Skill Gap (< 80%)",
                "Sync Status": "☁️ Firestore" if item.get("cloud_synced") else "💾 Local",
                "Date": item.get("created_at", item.get("upload_timestamp", ""))[:19]
            }
            for item in history
        ])
        st.dataframe(history_df, use_container_width=True, hide_index=True)
    else:
        st.caption("No recent candidate logs found in database for current user.")


# ==============================================================================
# PAGE 2: RESUME SCREENING & ANALYSIS
# ==============================================================================
elif page == "📄 Resume Screening & Analysis":
    st.markdown('<div class="main-title">Resume Screening & Skill Analysis</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Upload candidate resume (PDF, DOCX, TXT) for Firebase Storage ingestion, SBERT vector matching, and 80% job eligibility screening.</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader("Upload Resume File", type=["pdf", "docx", "txt"])

    if uploaded:
        valid, message = validate_upload(uploaded.name, uploaded.size)
        if not valid:
            st.error(message)
        else:
            if st.button("🚀 Analyze & Screen Resume", type="primary", use_container_width=True):
                with st.status("⚡ Running Cloud AI Resume Screening Pipeline...", expanded=True) as status:
                    st.write("☁️ Ingesting document file to Firebase Cloud Storage...")
                    file_bytes = uploaded.getvalue()
                    upload_success, storage_path, download_url = upload_resume_to_storage(current_uid, uploaded.name, file_bytes)

                    st.write("📄 Ingesting document text & metadata...")
                    raw_text = extract_resume_text(uploaded.name, file_bytes)
                    cleaned = clean_text(raw_text)

                    if not cleaned:
                        st.error("Unable to extract text from file. If this is a scanned PDF, OCR is required.")
                        status.update(label="❌ Text extraction failed.", state="error")
                    else:
                        st.write("🔍 Identifying skills & estimating proficiency levels...")
                        skills = extract_skills(cleaned)
                        education = extract_education_indicators(cleaned)
                        metadata = get_resume_metadata(cleaned)

                        st.write("🧠 Encoding dense 384-D Sentence-BERT vector embeddings...")
                        st.write("🏆 Calculating hybrid match scores & evaluating 80% job eligibility...")
                        results = recommend_roles(cleaned, skills)

                        analysis_payload = {
                            "file_name": uploaded.name,
                            "skills": skills,
                            "education": education,
                            "metadata": metadata,
                            "results": results
                        }

                        st.write("💾 Saving screening record to Cloud Firestore...")
                        save_success, analysis_id = save_user_analysis(
                            uid=current_uid,
                            file_name=uploaded.name,
                            storage_path=storage_path,
                            analysis_result=analysis_payload
                        )

                        st.session_state.analysis = {
                            "analysis_id": analysis_id,
                            "file_name": uploaded.name,
                            "storage_path": storage_path,
                            "text": cleaned,
                            "skills": skills,
                            "education": education,
                            "metadata": metadata,
                            "results": results
                        }
                        status.update(label="✅ Cloud Resume Analysis Complete!", state="complete", expanded=False)
                        st.toast("Analysis saved to Cloud Firestore!", icon="🎉")

    analysis = st.session_state.analysis
    if analysis:
        st.divider()

        # Metadata & Summary Metrics
        meta = analysis.get("metadata", {})
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("File Name", analysis["file_name"])
        c2.metric("Word Count", meta.get("word_count", 0))
        c3.metric("Detected Skills", len(analysis["skills"]))

        raw_edu = analysis.get("education", [])
        if isinstance(raw_edu, list):
            edu_str = ", ".join(raw_edu) if raw_edu else "Not specified"
        else:
            edu_str = str(raw_edu) if raw_edu else "Not specified"
        display_edu = (edu_str[:22] + "...") if len(edu_str) > 25 else edu_str

        c4.metric("Education Found", display_edu, help=edu_str)

        st.divider()

        # Skill Extraction Section
        st.subheader("🔍 Extracted Skills & Proficiency Estimation")
        skills_list = analysis["skills"]

        if skills_list:
            grouped_skills = group_skills_by_category(skills_list)
            categories = list(grouped_skills.keys())
            
            tabs = st.tabs(categories)
            for idx, cat in enumerate(categories):
                with tabs[idx]:
                    cat_skills = grouped_skills[cat]
                    tags_html = ""
                    for s in cat_skills:
                        prof = s.get("proficiency", "Basic")
                        tags_html += f'<span class="skill-tag">{s["skill"]} ({prof})</span>'
                    st.markdown(tags_html, unsafe_allow_html=True)
                    st.caption(f"Total skills detected in {cat}: {len(cat_skills)}")
        else:
            st.warning("No explicit skills detected from standard taxonomy dictionary.")

        with st.expander("📄 View Extracted Resume Text"):
            st.text(analysis["text"][:12000])

        st.divider()

        # Top Ranked Job Roles & 80% Eligibility Score Meter
        results = analysis["results"]

        if results:
            top_role = results[0]
            is_top_eligible = top_role['combined_score'] >= 80.0

            # Header with Download PDF Button
            col_head, col_btn = st.columns([3, 1])
            with col_head:
                st.markdown(f"### Primary Recommendation: **{top_role['role_name']}**")
            with col_btn:
                try:
                    pdf_bytes = generate_pdf_report(analysis, top_role)
                    st.download_button(
                        label="📥 Download PDF Report",
                        data=pdf_bytes,
                        file_name=f"Resume_Screening_Report_{top_role['role_name'].replace(' ', '_')}.pdf",
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"PDF error: {e}")

            # Dynamic Gauge Meter & Eligibility Status Banner
            col_gauge, col_top_details = st.columns([1, 2])
            with col_gauge:
                gauge_color = "#15803D" if is_top_eligible else "#B45309"
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=top_role['combined_score'],
                    title={'text': "Top Match Score (%)", 'font': {'size': 16}},
                    number={'suffix': "%", 'font': {'size': 26, 'color': gauge_color}},
                    gauge={
                        'axis': {'range': [0, 100], 'tickwidth': 1},
                        'bar': {'color': gauge_color},
                        'steps': [
                            {'range': [0, 79.9], 'color': "#FEF3C7"},
                            {'range': [80, 100], 'color': "#DCFCE7"}
                        ],
                        'threshold': {
                            'line': {'color': "#15803D", 'width': 4},
                            'thickness': 0.75,
                            'value': 80.0
                        }
                    }
                ))
                fig_gauge.update_layout(height=250, margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig_gauge, use_container_width=True)

            with col_top_details:
                st.markdown(f"**Target Profile:** `{top_role['role_name']}` ({top_role['category']})")
                
                if is_top_eligible:
                    st.markdown('<div class="badge-eligible">✅ ELIGIBLE FOR JOB ROLE (Score ≥ 80%)</div>', unsafe_allow_html=True)
                else:
                    st.markdown('<div class="badge-ineligible">⚠️ INELIGIBLE / SKILL GAP (Score < 80% Threshold)</div>', unsafe_allow_html=True)
                
                st.write("")
                st.write(top_role['description'])
                exp_top = top_role.get("explanation", {})
                st.info(f"💡 **AI Match Rationale:** {exp_top.get('summary', '')}")

            st.divider()

            # Dynamic Threshold Filter Slider
            st.subheader("🏆 Job Role Eligibility & Match Breakdown")
            min_score_filter = st.slider("⚡ Dynamically Filter Roles by Minimum Match Score (%)", 0, 100, 80, step=5)

            filtered_results = [r for r in results if r["combined_score"] >= min_score_filter]

            if filtered_results:
                st.write(f"Showing **{len(filtered_results)}** job roles meeting score threshold ≥ {min_score_filter}%.")
                for idx, res in enumerate(filtered_results, start=1):
                    with st.container(border=True):
                        r_col1, r_col2 = st.columns([3, 1.5])
                        with r_col1:
                            st.markdown(f"### {idx}. {res['role_name']}")
                            st.caption(f"Category: {res['category']} | {res['description']}")
                        with r_col2:
                            if res['combined_score'] >= 80.0:
                                st.markdown('<div class="badge-eligible">✅ Eligible (≥ 80%)</div>', unsafe_allow_html=True)
                            else:
                                st.markdown('<div class="badge-ineligible">⚠️ Skill Gap (< 80%)</div>', unsafe_allow_html=True)

                        st.progress(res['combined_score'] / 100.0, text=f"Combined Match Score: {res['combined_score']:.1f}%")
                        
                        m1, m2 = st.columns(2)
                        with m1:
                            st.progress(res['semantic_score'] / 100.0, text=f"Semantic Alignment: {res['semantic_score']:.1f}%")
                        with m2:
                            st.progress(res['skill_coverage'] / 100.0, text=f"Required Skill Coverage: {res['skill_coverage']:.1f}%")

                        exp = res.get("explanation", {})
                        with st.expander("💡 View Explainability Rationale & Decision Factors", expanded=(idx == 1)):
                            st.markdown(f"**Match Status:** `{exp.get('match_tier', 'N/A')}`")
                            st.write(exp.get("summary", ""))
                            st.markdown(f"- **Semantic Alignment:** {exp.get('semantic_explanation', '')}")
                            st.markdown(f"- **Skill Coverage:** {exp.get('skill_explanation', '')}")

                        c_match, c_miss = st.columns(2)
                        with c_match:
                            st.write("**Matched Required Skills:**")
                            if res["matching_skills"]:
                                html_m = "".join([f'<span class="skill-tag">{s}</span>' for s in res["matching_skills"]])
                                st.markdown(html_m, unsafe_allow_html=True)
                            else:
                                st.caption("None matched")

                        with c_miss:
                            st.write("**Missing Required Skills:**")
                            if res["missing_skills"]:
                                html_miss = "".join([f'<span class="missing-tag">{s}</span>' for s in res["missing_skills"]])
                                st.markdown(html_miss, unsafe_allow_html=True)
                            else:
                                st.caption("No missing required skills")

                        if res.get("learning_paths"):
                            with st.expander("📚 Skill Gap Action Plan & Learning Suggestions"):
                                for lp in res["learning_paths"]:
                                    st.markdown(f"• **{lp['skill']}**: {lp['recommendation']}")
            else:
                st.warning(f"No job roles met the current filter threshold of ≥ {min_score_filter}%. Try adjusting the slider below 80%.")

        if st.button("Clear Current Analysis"):
            st.session_state.analysis = None
            st.rerun()


# ==============================================================================
# PAGE 3: SKILL GAP & LEARNING HUB
# ==============================================================================
elif page == "🎯 Skill Gap & Learning Hub":
    st.markdown('<div class="main-title">Skill Gap Analysis & Learning Hub</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Deep dive into candidate skill coverage for target job roles, visualize gaps, and explore recommended learning roadmaps.</div>', unsafe_allow_html=True)

    roles = load_job_roles()
    role_names = [r["role_name"] for r in roles]

    selected_role_name = st.selectbox("Select Target Job Role to Analyze", role_names)
    selected_role = next(r for r in roles if r["role_name"] == selected_role_name)

    candidate_skills = []
    if st.session_state.analysis and st.session_state.analysis.get("skills"):
        candidate_skills = [s["skill"] for s in st.session_state.analysis["skills"]]
        st.info(f"Using extracted skills from active resume upload: **{st.session_state.analysis['file_name']}** ({len(candidate_skills)} skills).")
    else:
        st.warning("No active resume upload found. Select or type candidate skills manually below.")
        user_skills_input = st.text_input("Enter Candidate Skills (comma separated)", "Python, SQL, Pandas, Excel")
        candidate_skills = [s.strip() for s in user_skills_input.split(",") if s.strip()]

    req_skills = selected_role.get("required_skills", [])
    pref_skills = selected_role.get("preferred_skills", [])

    readiness = calculate_skill_readiness(candidate_skills, req_skills, pref_skills)

    st.divider()

    col_chart, col_info = st.columns([1, 1])

    with col_chart:
        st.subheader("📊 Interactive Skill Coverage Breakdown")
        categories = ["Required Skills", "Preferred Skills", "Overall Readiness"]
        values = [readiness["req_coverage_pct"], readiness["pref_coverage_pct"], readiness["overall_readiness_pct"]]

        fig_bar = px.bar(
            x=categories,
            y=values,
            color=categories,
            labels={'x': 'Requirement Type', 'y': 'Coverage %'},
            title=f"Coverage metrics for {selected_role_name}",
            range_y=[0, 100],
            text=[f"{v:.1f}%" for v in values],
            color_discrete_sequence=px.colors.sequential.Blues_r
        )
        fig_bar.update_traces(textposition='outside')
        fig_bar.update_layout(showlegend=False, height=340, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_info:
        st.subheader("🎯 Requirement Alignment")
        st.metric("Overall Readiness Score", f"{readiness['overall_readiness_pct']}%")
        
        st.markdown("**Matched Required Skills:**")
        if readiness["matching_required"]:
            html_m = "".join([f'<span class="skill-tag">{s}</span>' for s in readiness["matching_required"]])
            st.markdown(html_m, unsafe_allow_html=True)
        else:
            st.caption("None matched")

        st.markdown("**Missing Required Skills:**")
        if readiness["missing_required"]:
            html_miss = "".join([f'<span class="missing-tag">{s}</span>' for s in readiness["missing_required"]])
            st.markdown(html_miss, unsafe_allow_html=True)
        else:
            st.success("All required skills met!")

    st.divider()
    st.subheader("📖 Targeted Learning Roadmap")
    learn_paths = get_learning_recommendations(readiness["missing_required"])

    if learn_paths:
        for lp in learn_paths:
            with st.container(border=True):
                st.markdown(f"#### 🔹 {lp['skill']}")
                st.write(lp["recommendation"])
    else:
        st.success("Candidate already possesses all required skills for this target role!")


# ==============================================================================
# PAGE 4: SCREENING HISTORY & LOGS
# ==============================================================================
elif page == "📜 Screening History & Logs":
    st.markdown('<div class="main-title">Screening History & Database Logs</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Historical user-isolated audit trail stored in Cloud Firestore and local SQLite.</div>', unsafe_allow_html=True)

    history = get_user_analyses(current_uid, limit=100)

    if history:
        search_query = st.text_input("🔍 Dynamically Search History by Candidate File or Target Job Role", "")

        filtered_history = [
            item for item in history
            if search_query.lower() in item.get("file_name", "").lower() or search_query.lower() in item.get("role_name", "").lower()
        ]

        st.write(f"Showing **{len(filtered_history)}** of **{len(history)}** logged screening records for user `{current_uid}`.")
        
        for item in filtered_history:
            item_id = str(item.get("id", ""))
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
                with c1:
                    st.markdown(f"**{item.get('file_name', 'Resume')}**")
                    st.caption(f"ID: #{item_id[:8]} | Date: {item.get('created_at', item.get('upload_timestamp', ''))[:19]}")
                with c2:
                    st.markdown(f"Role: **{item.get('role_name', 'N/A')}**")
                    st.caption(f"Category: {item.get('category', 'General')}")
                with c3:
                    score = item.get("combined_score", 0.0)
                    st.markdown(f"Score: **{score:.1f}%**")
                    if score >= 80.0:
                        st.markdown('<span class="badge-eligible">✅ Eligible (≥ 80%)</span>', unsafe_allow_html=True)
                    else:
                        st.markdown('<span class="badge-ineligible">⚠️ Skill Gap (< 80%)</span>', unsafe_allow_html=True)
                with c4:
                    if st.button("Delete", key=f"del_{item_id}"):
                        delete_user_analysis(current_uid, item_id)
                        if item.get("storage_path"):
                            delete_resume_from_storage(item["storage_path"])
                        st.success("Deleted record.")
                        st.rerun()

                with st.expander("View Audit Log Details"):
                    st.write("**Storage Path:**", item.get("storage_path", "Local"))
                    st.write("**Matched Skills:**", ", ".join(item.get("matching_skills", [])) or "None")
                    st.write("**Missing Skills:**", ", ".join(item.get("missing_skills", [])) or "None")
                    st.write("**Summary:**", item.get("explanation", {}).get("summary", "No summary text."))
    else:
        st.info("No candidate records found in Cloud Firestore history for current user.")


# ==============================================================================
# PAGE 5: JOB ROLE EXPLORER
# ==============================================================================
elif page == "🔍 Job Role Explorer":
    st.markdown('<div class="main-title">Job Role Explorer</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Explore target job role profiles, required skills, and preferred qualifications in the system taxonomy dataset.</div>', unsafe_allow_html=True)

    roles = load_job_roles()
    search = st.text_input("🔍 Search job roles or categories", "")

    filtered = [
        r for r in roles
        if search.lower() in r["role_name"].lower() or search.lower() in r["category"].lower()
    ]

    st.write(f"Showing **{len(filtered)}** of **{len(roles)}** job roles.")

    for role in filtered:
        with st.expander(f"💼 {role['role_name']} — {role['category']}"):
            st.write(role["description"])
            st.markdown("**Required Skills:**")
            req_html = "".join([f'<span class="skill-tag">{s}</span>' for s in role["required_skills"]])
            st.markdown(req_html, unsafe_allow_html=True)

            if role.get("preferred_skills"):
                st.markdown("**Preferred Skills:**")
                pref_html = "".join([f'<span class="skill-tag" style="background:#F1F5F9; color:#334155; border-color:#CBD5E1;">{s}</span>' for s in role["preferred_skills"]])
                st.markdown(pref_html, unsafe_allow_html=True)


# ==============================================================================
# PAGE 6: EXPLAINABILITY, ETHICS & VIVA GUIDE
# ==============================================================================
elif page == "⚖️ Explainability & Ethics (Viva Guide)":
    st.markdown('<div class="main-title">Explainability, Ethics & MSc Viva Guide</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Comprehensive documentation of Cloud AI architecture, scoring formulations, bias mitigation policies, and viva defense presentation tips.</div>', unsafe_allow_html=True)

    st.markdown("### 🎓 MSc AI Project Viva Defense Summary")
    st.write("When presenting this project during your viva examination, highlight these core technical principles:")
    st.markdown("""
    1. **Cloud Computing Integration**: Seamless hybrid deployment featuring Firebase Authentication, Cloud Firestore document storage (`users/{uid}/analyses`), and Firebase Storage (`resumes/{uid}/...`).
    2. **Hybrid Match Model**: Integrates sparse keyword skill extraction with dense contextual vector embeddings (`all-MiniLM-L6-v2` Sentence Transformers).
    3. **80% Qualification Benchmark**: Evaluates candidate suitability against a strict 80% benchmark for job eligibility.
    4. **Explainable AI (XAI)**: Provides explicit reasoning for scores rather than black-box decisions.
    5. **Unbiased Screening**: Evaluates purely technical metrics, stripping protected characteristics.
    """)

    st.divider()

    st.markdown("### 📐 Mathematical Score Formulation")
    st.write("The combined match score $S_{\\text{combined}}$ is computed using a multi-factor weighted equation:")
    
    st.latex(r"S_{\text{combined}} = \left( w_{\text{semantic}} \cdot S_{\text{semantic}} \right) + \left( w_{\text{skill}} \cdot C_{\text{coverage}} \right) + B_{\text{preferred}}")
    
    st.markdown("""
    Where:
    - $S_{\\text{semantic}} = \\cos(\\mathbf{e}_{\\text{resume}}, \\mathbf{e}_{\\text{job}}) = \\frac{\\mathbf{e}_{\\text{resume}} \\cdot \\mathbf{e}_{\\text{job}}}{\\|\\mathbf{e}_{\\text{resume}}\\| \\|\\mathbf{e}_{\\text{job}}\\|}$ (Cosine similarity of 384-dimensional embeddings)
    - $C_{\\text{coverage}} = \\frac{|\\text{Skills}_{\\text{candidate}} \\cap \\text{Skills}_{\\text{required}}|}{|\\text{Skills}_{\\text{required}}|}$ (Set overlap of mandatory skills)
    - $w_{\text{semantic}} = 0.60$ (Weight given to narrative context)
    - $w_{\text{skill}} = 0.40$ (Weight given to explicit required skills)
    - $B_{\text{preferred}}$ = Up to $0.05$ bonus for matching preferred qualifications.
    """)

    st.divider()

    st.markdown("### ⚖️ Fairness & Bias Mitigation Policy")
    st.info(get_fairness_disclaimer())

    st.divider()

    st.markdown("### 🔬 System Limitations & Future Scope")
    st.markdown("""
    - **Current Limitations**: Dictionary taxonomy relies on pre-compiled skills; non-standard or misspelled skill names may require fuzzy string matching.
    - **Future Scope**: Integrate OCR (Tesseract / EasyOCR) for image-based PDFs, multi-language translation transformers, and recruiter feedback fine-tuning.
    """)
