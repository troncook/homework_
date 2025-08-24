## From Prediction to Attribution: Integrating Unsupervised Learning for Enhanced SOAR Triage

Modern Security Operations Centers (SOCs) drown in alerts. Even when a detector correctly flags a malicious indicator such as a phishing URL, analysts still need context: What is the likely motive? How sophisticated is the adversary? Which playbooks should be prioritized? A binary detector that says “malicious” is useful, but insufficient. To accelerate triage and sharpen response, we need attribution signals that suggest who might be behind the activity and how they typically operate.

This article documents how the Mini‑SOAR prototype was extended from simple phishing detection to enriched attribution by integrating an unsupervised clustering workflow. Concretely, the system now uses two ML workflows: a supervised classifier that determines whether an input is malicious, and a separate clustering model that, when the verdict is malicious, attributes the URL to a likely threat actor profile: State‑Sponsored, Organized Cybercrime, or Hacktivist. This shift from prediction to attribution helps analysts jump directly to tailored response actions, improving speed and precision during incident handling.

### Why Attribution Matters Beyond “Malicious vs. Benign”

- Maliciousness alone does not prescribe action. A phishing URL associated with a noisily‑operating criminal campaign may warrant rapid bulk blocking and user awareness communications, while a suspected state‑sponsored lure could merit a more discreet, investigative response and executive escalation.
- Attribution hints compress analyst decision time. Mapping activity to a known modus operandi helps choose playbooks and evidence‑collection strategies faster.
- Context is key for prioritization. When capacity is constrained, cases with higher strategic implications (e.g., targeted, high‑sophistication activity) should rise in the queue.

Industry reports repeatedly emphasize that context and intent drive better SOC outcomes than raw alert counts alone [Verizon DBIR], and frameworks like MITRE ATT&CK demonstrate the value of characterizing behavior, not just outcomes [MITRE ATT&CK].

---

## Methodology

The enhancement required three components: (1) feature engineering that encodes realistic patterns for three actor profiles, (2) a dual‑workflow ML design (supervised classification and unsupervised clustering), and (3) application logic that invokes clustering only when the classifier predicts maliciousness.

### Feature Engineering and Synthetic Profiles

Because we can’t label real threat actor data exhaustively for training at scale, we generated structured synthetic data with clear, separable patterns that reflect plausible behaviors observed in the wild. We modeled three profiles:

- State‑Sponsored: High sophistication with operational security. URLs tend to have valid SSL (`SSLfinal_State = 1`) and normal length. However, they may use subtle deception like hyphenated prefix/suffix (`Prefix_Suffix = 1`) and moderate subdomain complexity. Abnormal URL signals are uncommon. Motive: strategic espionage, access to sensitive data.

- Organized Cybercrime: High‑volume, “noisy” campaigns. Frequent URL shortening (`Shortining_Service = 1`), IP‑based URLs (`having_IP_Address = 1`), abnormal URLs (`Abnormal_URL = 1`), long URL length, and complex subdomains. SSL is often weak or mismatched. Motive: monetization, credential harvesting at scale.

- Hacktivist: Opportunistic, mixed tactics. A new binary feature `has_political_keyword` flags politically charged verbiage in the lure. Other signals sit between the two extremes: some shortening, some complexity, mixed SSL quality. Motive: ideological influence or protest.

We synthesize phishing examples by splitting them into the three profiles at roughly equal proportions and generate benign examples separately with distributions reflecting normal web hygiene (valid SSL, no shortening, no IP use, fewer abnormal patterns). Critically, the synthetic generator encodes clear signal for discovery by the clustering algorithm while remaining logically plausible.

### Algorithm Selection: Why K‑Means?

We intentionally engineered three well‑separated, roughly spherical clusters with similar densities. Under these conditions, K‑Means is a strong fit:

- It partitions feature space into K compact clusters by minimizing within‑cluster variance. Our actor patterns (e.g., high IP/shortening/noise for crime; high SSL/subtle deception for state; political keyword signal for hacktivists) produce separable centroids.
- It is efficient on tabular, scaled‑like features and handles balanced cluster sizes well.

Alternatives considered:

- DBSCAN: Excellent for arbitrarily shaped clusters and identifying noise/outliers [Ester et al., 1996], but less ideal here since our data is (by design) well‑separated, with minimal noise. DBSCAN’s density sensitivity can also complicate interpretation across features with mixed scales.
- Gaussian Mixture Models (GMM): Could model soft cluster membership and overlapping distributions, but our engineered signals are crisp and the goal is a simple, stable 1‑to‑1 mapping of clusters to profiles. K‑Means provides that with lower complexity.

In short, because we engineered three distinct, compact, evenly sized phishing subpopulations, K‑Means aligns with the geometry of the data, is easy to tune at K=3, and yields straightforward interpretability for mapping to the three profiles.

### Dual‑Workflow Design (Two Distinct Setups)

We created two independent ML pipelines using PyCaret:

1) Supervised Classification (Malicious vs. Benign)
- Input: All features and a binary target `label`.
- Tooling: `pycaret.classification.setup` followed by model comparison and finalization (e.g., Random Forest, Extra Trees, LightGBM). We persisted the winning model and a global feature‑importance plot for the UI.

2) Unsupervised Clustering (Attribution among Malicious)
- Input: Only malicious samples (filter `label == 1`) and only features (drop target and drop the helper label `actor_profile` used during synthesis).
- Tooling: `pycaret.clustering.setup` followed by K‑Means with `num_clusters=3`.
- Post‑processing: Use `assign_model` to label each training sample with a cluster ID. Compute a majority‑vote mapping from cluster ID to the known synthetic `actor_profile`. Persist both the clustering model and the cluster‑to‑actor mapping for the application.

Design note: Classification and clustering require separate setup calls because they solve different tasks with different assumptions. The unsupervised step must not receive the `label` column; otherwise, we’d leak supervision into an unsupervised workflow.

---

## Implementation in the Mini‑SOAR Prototype

The codebase maintains the original supervised training and adds a clustering pipeline alongside it. At a high level:

- Training script updates
  - Extend the synthetic generator to produce three phishing subgroups (state‑sponsored, organized cybercrime, hacktivist) and benign samples. Add the new `has_political_keyword` feature.
  - Train and save the classification model and feature‑importance plot as before.
  - Build the clustering workflow on malicious‑only samples; train a 3‑cluster K‑Means model; compute and save the cluster‑to‑actor mapping and the list of features used by clustering.

- Application workflow updates (conceptual)
  - Collect URL feature inputs from the analyst via the Streamlit UI, including a control for the new `has_political_keyword` signal.
  - Run the classification model to predict MALICIOUS/BENIGN.
  - If BENIGN: present summary and recommended awareness guidance.
  - If MALICIOUS: pass the same features through the clustering model to obtain a cluster ID, map it to the actor profile (e.g., Cluster 0 → Organized Cybercrime), and then show a Threat Attribution panel with a short, static description of typical motives, techniques, and preferred response focus areas.

Because both models were trained using the same, consistent feature schema, the application can reuse the analyst’s single set of inputs across both steps.

---

## Results and Discussion

### What we gain

- Faster, more targeted triage: Instead of a generic “malicious” label, the analyst sees “Organized Cybercrime (high‑volume, noisy, mass credential theft).” This suggests immediate bulk blocking, credential resets, and user communications.
- Better prioritization: A “State‑Sponsored” attribution flags potential targeted espionage. SOC leads might escalate, preserve more forensic artifacts, and coordinate with threat intel.
- Playbook alignment: Attribution cues serve as immediate selectors for the right playbook family, cutting minutes of back‑and‑forth investigation during initial response.

### Risks and limitations

- Synthetic‑to‑real gap: The attribution clusters are learned from synthetic patterns. In real data, threat behavior is messier. We mitigate by crafting realistic signals (e.g., shortening, IP use, SSL quality) and documenting the boundary conditions. In production, you’d train on curated, labeled incidents and continuously recalibrate.
- Misattribution risk: Unsupervised clusters reflect patterns, not ground‑truth actor identities. We intentionally map clusters to broad profiles (not named groups) and present the result as “likely profile” with clear caveats.
- Concept drift: Campaigns evolve. Retraining and periodic evaluation are required to maintain utility.

### Why this is still valuable in a SOC prototype

Even with synthetic data, the dual‑model design demonstrates a powerful pattern: the detector answers “what,” and the clusterer suggests “who/why.” The output is prescriptive enough to meaningfully change analyst behavior without pretending to provide legal‑grade attribution.

---

## Practical Guidance for Extending or Operationalizing

- Data: If you have historical phishing cases, replace the synthetic generator with sampling and feature engineering from your telemetry (URL structure, hosting traits, SSL metadata, brand keywords, campaign markers). Consider enrichment from passive DNS, WHOIS, and certificate transparency logs.
- Features: Keep the “actor cues” grounded in observable artifacts: shortening service presence, IP literal usage, SSL status, URL complexity, political or brand keywords, and abnormality heuristics.
- Model choice: If empirical clusters are imbalanced, non‑spherical, or include dense noise, re‑evaluate K‑Means vs. DBSCAN or HDBSCAN. If attribution needs soft assignments, consider GMM.
- Evaluation: For synthetic experiments, purity (majority mapping) and cluster separation are useful. With real data, measure downstream SOC impact: time‑to‑triage, correctness of playbook selection, and incident containment time.
- Governance: Present attributions as guidance, not final truth. Keep human‑in‑the‑loop review and ensure auditability of decisions.

---

## Related Work and Citations

- PyCaret Documentation — Classification and Clustering modules. `https://pycaret.gitbook.io/docs/`
- Scikit‑Learn: K‑Means and clustering guidance. `https://scikit-learn.org/stable/modules/clustering.html`
- MacQueen, J. (1967). Some Methods for classification and Analysis of Multivariate Observations. Proc. of the Fifth Berkeley Symposium on Mathematical Statistics and Probability.
- Ester, M., Kriegel, H.‑P., Sander, J., Xu, X. (1996). A Density‑Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise (DBSCAN). KDD’96.
- MITRE ATT&CK: Knowledge base of adversary tactics and techniques. `https://attack.mitre.org/`
- Verizon Data Breach Investigations Report (DBIR). `https://www.verizon.com/business/resources/reports/dbir/`
- ENISA Threat Landscape. `https://www.enisa.europa.eu/topics/cyber-threats`

---

## Appendix: Implementation Notes

- Separate setups are mandatory: `pycaret.classification.setup` expects a target label; `pycaret.clustering.setup` must operate on features only. The project trains both workflows independently and saves: (a) the detector model and feature importance plot; (b) the threat actor profiler (K‑Means), the feature list used for clustering, and the cluster‑to‑actor mapping derived via majority vote.
- Inference flow: When a user submits features, the app predicts maliciousness first. If MALICIOUS, it then applies the clustering model and maps the cluster ID to a profile label for the Threat Attribution panel. This preserves separation of concerns and avoids unnecessary clustering for benign cases.


