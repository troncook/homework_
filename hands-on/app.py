# app.py
import streamlit as st
import pandas as pd
from pycaret.classification import load_model, predict_model
from pycaret.clustering import load_model as load_cluster_model, predict_model as predict_cluster_model
from genai_prescriptions import generate_prescription
import os
import time
import json

# --- Page Configuration ---
st.set_page_config(
    page_title="GenAI-Powered Phishing SOAR",
    page_icon="🛡️",
    layout="wide"
)


# --- Load Model and Feature Plot ---
@st.cache_resource
def load_assets():
    model_path = 'models/phishing_url_detector'
    plot_path = 'models/feature_importance.png'
    cluster_model_path = 'models/threat_actor_profiler'
    cluster_map_path = 'models/cluster_to_actor.json'
    cluster_feat_path = 'models/clustering_features.json'

    model = None
    plot = None
    cluster_model = None
    cluster_map = {}
    cluster_features = []

    if os.path.exists(model_path + '.pkl'):
        model = load_model(model_path)
    if os.path.exists(plot_path):
        plot = plot_path
    if os.path.exists(cluster_model_path + '.pkl'):
        cluster_model = load_cluster_model(cluster_model_path)
    if os.path.exists(cluster_map_path):
        with open(cluster_map_path, 'r') as f:
            cluster_map = json.load(f)
    if os.path.exists(cluster_feat_path):
        with open(cluster_feat_path, 'r') as f:
            cluster_features = json.load(f)

    return model, plot, cluster_model, cluster_map, cluster_features


model, feature_plot, cluster_model, cluster_map, cluster_features = load_assets()

if not model:
    st.error(
        "Model not found. Please wait for the initial training to complete, or check the container logs with `make logs` if the error persists.")
    st.stop()

# --- Sidebar for Inputs ---
with st.sidebar:
    st.title("🔬 URL Feature Input")
    st.write("Describe the characteristics of a suspicious URL below.")

    # Using a dictionary to hold form values
    form_values = {
        'url_length': st.select_slider("URL Length", options=['Short', 'Normal', 'Long'], value='Long'),
        'ssl_state': st.select_slider("SSL Certificate Status", options=['Trusted', 'Suspicious', 'None'],
                                      value='Suspicious'),
        'sub_domain': st.select_slider("Sub-domain Complexity", options=['None', 'One', 'Many'], value='One'),
        'prefix_suffix': st.checkbox("URL has a Prefix/Suffix (e.g.,'-')", value=True),
        'has_ip': st.checkbox("URL uses an IP Address", value=False),
        'short_service': st.checkbox("Is it a shortened URL", value=False),
        'at_symbol': st.checkbox("URL contains '@' symbol", value=False),
        'abnormal_url': st.checkbox("Is it an abnormal URL", value=True),
        'has_political_keyword': st.checkbox("Contains political/ideological keyword", value=False),
    }

    st.divider()
    genai_provider = st.selectbox("Select GenAI Provider", ["Gemini", "OpenAI", "Grok"])
    submitted = st.button("💥 Analyze & Initiate Response", use_container_width=True, type="primary")

# --- Main Page ---
st.title("🛡️ GenAI-Powered SOAR for Phishing URL Analysis")

if not submitted:
    st.info("Please provide the URL features in the sidebar and click 'Analyze' to begin.")
    if feature_plot:
        st.subheader("Model Feature Importance")
        st.image(feature_plot,
                 caption="Feature importance from the trained RandomForest model. This shows which features the model weighs most heavily when making a prediction.")

else:
    # --- Data Preparation and Risk Scoring ---
    input_dict = {
        'having_IP_Address': 1 if form_values['has_ip'] else -1,
        'URL_Length': -1 if form_values['url_length'] == 'Short' else (
            0 if form_values['url_length'] == 'Normal' else 1),
        'Shortining_Service': 1 if form_values['short_service'] else -1,
        'having_At_Symbol': 1 if form_values['at_symbol'] else -1,
        'double_slash_redirecting': -1,
        'Prefix_Suffix': 1 if form_values['prefix_suffix'] else -1,
        'having_Sub_Domain': -1 if form_values['sub_domain'] == 'None' else (
            0 if form_values['sub_domain'] == 'One' else 1),
        'SSLfinal_State': -1 if form_values['ssl_state'] == 'None' else (
            0 if form_values['ssl_state'] == 'Suspicious' else 1),
        'Abnormal_URL': 1 if form_values['abnormal_url'] else -1,
        'URL_of_Anchor': 0, 'Links_in_tags': 0, 'SFH': 0,
        'has_political_keyword': 1 if form_values['has_political_keyword'] else 0,
    }
    input_data = pd.DataFrame([input_dict])

    # Simple risk contribution for visualization
    risk_scores = {
        "Bad SSL": 25 if input_dict['SSLfinal_State'] < 1 else 0,
        "Abnormal URL": 20 if input_dict['Abnormal_URL'] == 1 else 0,
        "Prefix/Suffix": 15 if input_dict['Prefix_Suffix'] == 1 else 0,
        "Shortened URL": 15 if input_dict['Shortining_Service'] == 1 else 0,
        "Complex Sub-domain": 10 if input_dict['having_Sub_Domain'] == 1 else 0,
        "Long URL": 10 if input_dict['URL_Length'] == 1 else 0,
        "Uses IP Address": 5 if input_dict['having_IP_Address'] == 1 else 0,
    }
    risk_df = pd.DataFrame(list(risk_scores.items()), columns=['Feature', 'Risk Contribution']).sort_values(
        'Risk Contribution', ascending=False)

    # --- Analysis Workflow ---
    with st.status("Executing SOAR playbook...", expanded=True) as status:
        st.write("▶️ **Step 1: Predictive Analysis** - Running features through classification model.")
        time.sleep(1)
        prediction = predict_model(model, data=input_data)
        is_malicious = prediction['prediction_label'].iloc[0] == 1

        verdict = "MALICIOUS" if is_malicious else "BENIGN"
        st.write(f"▶️ **Step 2: Verdict Interpretation** - Model predicts **{verdict}**.")
        time.sleep(1)

        if is_malicious:
            st.write(f"▶️ **Step 3: Prescriptive Analytics** - Engaging **{genai_provider}** for action plan.")
            try:
                prescription = generate_prescription(genai_provider, {k: v for k, v in input_dict.items()})
                status.update(label="✅ SOAR Playbook Executed Successfully!", state="complete", expanded=False)
            except Exception as e:
                st.error(f"Failed to generate prescription: {e}")
                prescription = None
                status.update(label="🚨 Error during GenAI prescription!", state="error")
        else:
            prescription = None
            status.update(label="✅ Analysis Complete. No threat found.", state="complete", expanded=False)

    # --- Tabs for Organized Output ---
    tabs = ["📊 **Analysis Summary**", "📈 **Visual Insights**", "📜 **Prescriptive Plan**"]
    if is_malicious:
        tabs.append("🕵️ **Threat Attribution**")
    selected_tabs = st.tabs(tabs)

    with selected_tabs[0]:
        st.subheader("Verdict and Key Findings")
        if is_malicious:
            st.error("**Prediction: Malicious Phishing URL**", icon="🚨")
        else:
            st.success("**Prediction: Benign URL**", icon="✅")

        st.metric("Malicious Confidence Score",
                  f"{prediction['prediction_score'].iloc[0]:.2%}" if is_malicious else f"{1 - prediction['prediction_score'].iloc[0]:.2%}")
        st.caption("This score represents the model's confidence in its prediction.")

    with selected_tabs[1]:
        st.subheader("Visual Analysis")
        st.write("#### Risk Contribution by Feature")
        st.bar_chart(risk_df.set_index('Feature'))
        st.caption("A simplified view of which input features contributed most to a higher risk score.")

        if feature_plot:
            st.write("#### Model Feature Importance (Global)")
            st.image(feature_plot,
                     caption="This plot shows which features the model found most important *overall* during its training.")

    with selected_tabs[2]:
        st.subheader("Actionable Response Plan")
        if prescription:
            st.success("A prescriptive response plan has been generated by the AI.", icon="🤖")
            st.json(prescription, expanded=False)  # Show the raw JSON for transparency

            st.write("#### Recommended Actions (for Security Analyst)")
            for i, action in enumerate(prescription.get("recommended_actions", []), 1):
                st.markdown(f"**{i}.** {action}")

            st.write("#### Communication Draft (for End-User/Reporter)")
            st.text_area("Draft", prescription.get("communication_draft", ""), height=150)
        else:
            st.info("No prescriptive plan was generated because the URL was classified as benign.")

    # Threat Attribution Tab (only if malicious)
    if is_malicious and len(selected_tabs) > 3 and cluster_model is not None and cluster_map:
        with selected_tabs[3]:
            st.subheader("Threat Attribution")

            # Prepare cluster input using saved feature list; fall back to intersection
            use_features = cluster_features if cluster_features else [c for c in input_data.columns if c != 'label']
            use_features = [f for f in use_features if f in input_data.columns]
            cluster_input = input_data[use_features]

            try:
                cluster_pred = predict_cluster_model(cluster_model, data=cluster_input)
                raw_cluster = cluster_pred['Cluster'].iloc[0]
                raw_key = str(raw_cluster)
                # Map cluster ID to profile with robust fallback
                profile = cluster_map.get(raw_key)
                if profile is None and isinstance(raw_cluster, (int, float)):
                    profile = cluster_map.get(str(int(raw_cluster)))
                if profile is None and isinstance(raw_cluster, str) and raw_cluster.lower().startswith('cluster'):
                    # e.g., "Cluster 0"
                    parts = raw_cluster.split()
                    if parts and parts[-1].isdigit():
                        profile = cluster_map.get(parts[-1])
                if profile is None:
                    profile = "Unknown"

                descriptions = {
                    "Organized Cybercrime": "High-volume, noisy campaigns leveraging shortening, IP literals, and abnormal structures for mass credential theft.",
                    "State-Sponsored": "Higher sophistication with valid SSL and subtle deception; prioritize discreet investigation and executive awareness.",
                    "Hacktivist": "Ideology-driven messaging; emphasize communications, abuse reporting, and community safety.",
                }

                st.metric("Predicted Actor Profile", profile)
                st.caption(descriptions.get(profile, "Attribution is indicative based on behavior patterns."))

            except Exception as e:
                st.error(f"Failed to run threat attribution: {e}")

