## Manual Test Cases

These test cases validate the dual‑model pipeline (classification + clustering). Use the Streamlit sidebar to set features accordingly.

### 1) Benign URL
- URL Length: Normal
- SSL Certificate Status: Trusted
- Sub-domain Complexity: None
- Prefix/Suffix: unchecked
- URL uses an IP Address: unchecked
- Is it a shortened URL: unchecked
- URL contains '@' symbol: unchecked
- Is it an abnormal URL: unchecked

Expected:
- Verdict: Benign
- No Threat Attribution section (or note explaining attribution runs only on malicious)

### 2) Organized Cybercrime (Malicious)
- URL Length: Long
- SSL Certificate Status: None
- Sub-domain Complexity: Many
- Prefix/Suffix: checked
- URL uses an IP Address: checked
- Is it a shortened URL: checked
- URL contains '@' symbol: checked
- Is it an abnormal URL: checked
Optional: If UI includes political keyword, leave it unchecked.

Expected:
- Verdict: Malicious
- Attribution: Organized Cybercrime
- Description: High‑volume, noisy campaigns, likely mass credential theft

### 3) State‑Sponsored (Malicious)
- URL Length: Normal
- SSL Certificate Status: Trusted
- Sub-domain Complexity: One
- Prefix/Suffix: checked
- URL uses an IP Address: unchecked
- Is it a shortened URL: unchecked
- URL contains '@' symbol: unchecked
- Is it an abnormal URL: unchecked
Optional: Political keyword unchecked.

Expected:
- Verdict: Malicious
- Attribution: State‑Sponsored
- Description: Subtle, higher sophistication; prioritize discreet investigation and executive awareness

### 4) Hacktivist (Malicious)
- URL Length: Normal or Long
- SSL Certificate Status: Suspicious
- Sub-domain Complexity: One
- Prefix/Suffix: checked or unchecked
- URL uses an IP Address: unchecked
- Is it a shortened URL: checked or unchecked
- URL contains '@' symbol: unchecked
- Is it an abnormal URL: checked or unchecked
Optional: If UI includes a political keyword control, set it to true.

Expected:
- Verdict: Malicious
- Attribution: Hacktivist
- Description: Ideology‑driven messaging; emphasize comms and abuse reporting

### Notes
- Due to model randomness, thresholds and mapping may vary slightly, but the cluster‑to‑actor mapping is derived via majority vote on the training set to keep it stable.


