# train_model.py
import pandas as pd
import numpy as np
from pycaret.classification import setup as cls_setup, compare_models, finalize_model, plot_model, save_model
from pycaret.clustering import setup as clu_setup, create_model as create_clu_model, assign_model as assign_clu_model, save_model as save_clu_model
import os
import json
import matplotlib.pyplot as plt


def generate_synthetic_data(num_samples=600, balance=(1/3, 1/3, 1/3)):
    """Generates a synthetic dataset with distinct phishing actor profiles and benign class.

    Actor profiles (phishing only):
    - State-Sponsored: High sophistication (valid SSL), subtle deception (prefix/suffix), normal length.
    - Organized Cybercrime: Noisy, uses shortening, IP addresses, abnormal URLs, long and complex.
    - Hacktivist: Opportunistic, mixed tactics, political keywords.
    """
    print("Generating synthetic dataset with actor profiles...")

    num_phishing = num_samples // 2
    num_benign = num_samples - num_phishing

    # Split phishing into three actor groups
    p_state, p_crime, p_hacktivist = balance
    n_state = int(num_phishing * p_state)
    n_crime = int(num_phishing * p_crime)
    n_hack = num_phishing - n_state - n_crime

    # Common feature space (+ new has_political_keyword)
    feature_names = [
        'having_IP_Address', 'URL_Length', 'Shortining_Service',
        'having_At_Symbol', 'double_slash_redirecting', 'Prefix_Suffix',
        'having_Sub_Domain', 'SSLfinal_State', 'URL_of_Anchor', 'Links_in_tags',
        'SFH', 'Abnormal_URL', 'has_political_keyword'
    ]

    # State-Sponsored profile
    state_df = pd.DataFrame({
        'having_IP_Address': np.random.choice([1, -1], n_state, p=[0.05, 0.95]),
        'URL_Length': np.random.choice([1, 0, -1], n_state, p=[0.2, 0.6, 0.2]),
        'Shortining_Service': np.random.choice([1, -1], n_state, p=[0.1, 0.9]),
        'having_At_Symbol': np.random.choice([1, -1], n_state, p=[0.1, 0.9]),
        'double_slash_redirecting': np.random.choice([1, -1], n_state, p=[0.15, 0.85]),
        'Prefix_Suffix': np.random.choice([1, -1], n_state, p=[0.7, 0.3]),
        'having_Sub_Domain': np.random.choice([1, 0, -1], n_state, p=[0.4, 0.5, 0.1]),
        'SSLfinal_State': np.random.choice([-1, 0, 1], n_state, p=[0.05, 0.15, 0.8]),
        'URL_of_Anchor': np.random.choice([-1, 0, 1], n_state, p=[0.2, 0.4, 0.4]),
        'Links_in_tags': np.random.choice([-1, 0, 1], n_state, p=[0.2, 0.4, 0.4]),
        'SFH': np.random.choice([-1, 0, 1], n_state, p=[0.2, 0.5, 0.3]),
        'Abnormal_URL': np.random.choice([1, -1], n_state, p=[0.3, 0.7]),
        'has_political_keyword': np.zeros(n_state, dtype=int)
    })
    state_df['actor_profile'] = 'State-Sponsored'

    # Organized Cybercrime profile
    crime_df = pd.DataFrame({
        'having_IP_Address': np.random.choice([1, -1], n_crime, p=[0.6, 0.4]),
        'URL_Length': np.random.choice([1, 0, -1], n_crime, p=[0.7, 0.25, 0.05]),
        'Shortining_Service': np.random.choice([1, -1], n_crime, p=[0.8, 0.2]),
        'having_At_Symbol': np.random.choice([1, -1], n_crime, p=[0.5, 0.5]),
        'double_slash_redirecting': np.random.choice([1, -1], n_crime, p=[0.5, 0.5]),
        'Prefix_Suffix': np.random.choice([1, -1], n_crime, p=[0.6, 0.4]),
        'having_Sub_Domain': np.random.choice([1, 0, -1], n_crime, p=[0.7, 0.25, 0.05]),
        'SSLfinal_State': np.random.choice([-1, 0, 1], n_crime, p=[0.6, 0.3, 0.1]),
        'URL_of_Anchor': np.random.choice([-1, 0, 1], n_crime, p=[0.4, 0.3, 0.3]),
        'Links_in_tags': np.random.choice([-1, 0, 1], n_crime, p=[0.4, 0.3, 0.3]),
        'SFH': np.random.choice([-1, 0, 1], n_crime, p=[0.6, 0.3, 0.1]),
        'Abnormal_URL': np.random.choice([1, -1], n_crime, p=[0.8, 0.2]),
        'has_political_keyword': np.zeros(n_crime, dtype=int)
    })
    crime_df['actor_profile'] = 'Organized Cybercrime'

    # Hacktivist profile
    hack_df = pd.DataFrame({
        'having_IP_Address': np.random.choice([1, -1], n_hack, p=[0.25, 0.75]),
        'URL_Length': np.random.choice([1, 0, -1], n_hack, p=[0.4, 0.4, 0.2]),
        'Shortining_Service': np.random.choice([1, -1], n_hack, p=[0.4, 0.6]),
        'having_At_Symbol': np.random.choice([1, -1], n_hack, p=[0.25, 0.75]),
        'double_slash_redirecting': np.random.choice([1, -1], n_hack, p=[0.25, 0.75]),
        'Prefix_Suffix': np.random.choice([1, -1], n_hack, p=[0.5, 0.5]),
        'having_Sub_Domain': np.random.choice([1, 0, -1], n_hack, p=[0.45, 0.4, 0.15]),
        'SSLfinal_State': np.random.choice([-1, 0, 1], n_hack, p=[0.4, 0.4, 0.2]),
        'URL_of_Anchor': np.random.choice([-1, 0, 1], n_hack, p=[0.3, 0.4, 0.3]),
        'Links_in_tags': np.random.choice([-1, 0, 1], n_hack, p=[0.3, 0.4, 0.3]),
        'SFH': np.random.choice([-1, 0, 1], n_hack, p=[0.4, 0.4, 0.2]),
        'Abnormal_URL': np.random.choice([1, -1], n_hack, p=[0.45, 0.55]),
        'has_political_keyword': np.random.choice([1, 0], n_hack, p=[0.7, 0.3])
    })
    hack_df['actor_profile'] = 'Hacktivist'

    df_phishing = pd.concat([state_df, crime_df, hack_df], ignore_index=True)
    df_phishing['label'] = 1

    # Benign distribution
    df_benign = pd.DataFrame({
        'having_IP_Address': np.random.choice([1, -1], num_benign, p=[0.05, 0.95]),
        'URL_Length': np.random.choice([1, 0, -1], num_benign, p=[0.1, 0.6, 0.3]),
        'Shortining_Service': np.random.choice([1, -1], num_benign, p=[0.05, 0.95]),
        'having_At_Symbol': np.random.choice([1, -1], num_benign, p=[0.05, 0.95]),
        'double_slash_redirecting': np.random.choice([1, -1], num_benign, p=[0.05, 0.95]),
        'Prefix_Suffix': np.random.choice([1, -1], num_benign, p=[0.1, 0.9]),
        'having_Sub_Domain': np.random.choice([1, 0, -1], num_benign, p=[0.1, 0.4, 0.5]),
        'SSLfinal_State': np.random.choice([-1, 0, 1], num_benign, p=[0.05, 0.15, 0.8]),
        'URL_of_Anchor': np.random.choice([-1, 0, 1], num_benign, p=[0.1, 0.2, 0.7]),
        'Links_in_tags': np.random.choice([-1, 0, 1], num_benign, p=[0.1, 0.2, 0.7]),
        'SFH': np.random.choice([-1, 0, 1], num_benign, p=[0.1, 0.1, 0.8]),
        'Abnormal_URL': np.random.choice([1, -1], num_benign, p=[0.05, 0.95]),
        'has_political_keyword': np.zeros(num_benign, dtype=int)
    })
    df_benign['label'] = 0

    final_df = pd.concat([df_phishing, df_benign], ignore_index=True)
    return final_df.sample(frac=1, random_state=42).reset_index(drop=True)


def train():
    model_path = 'models/phishing_url_detector'
    plot_path = 'models/feature_importance.png'

    os.makedirs('models', exist_ok=True)

    classifier_exists = os.path.exists(model_path + '.pkl') and os.path.exists(plot_path)
    cluster_model_path = 'models/threat_actor_profiler.pkl'
    cluster_map_path = 'models/cluster_to_actor.json'
    cluster_feat_path = 'models/clustering_features.json'
    clustering_exists = os.path.exists(cluster_model_path) and os.path.exists(cluster_map_path) and os.path.exists(cluster_feat_path)

    # Always (re)generate data so clustering can run independently of classifier existence
    data = generate_synthetic_data()
    os.makedirs('data', exist_ok=True)
    data.to_csv('data/phishing_synthetic.csv', index=False)

    # ------------------ CLASSIFICATION WORKFLOW ------------------
    if not classifier_exists:
        print("Initializing PyCaret Classification Setup...")
        s = cls_setup(data, target='label', ignore_features=['actor_profile'], session_id=42, verbose=False)

        print("Comparing models...")
        best_model = compare_models(n_select=1, include=['rf', 'et', 'lightgbm'])

        print("Finalizing model...")
        final_model = finalize_model(best_model)

        print("Saving feature importance plot...")
        plot_model(final_model, plot='feature', save=True)
        # PyCaret saves it as 'Feature Importance.png', let's rename it
        if os.path.exists('Feature Importance.png'):
            if os.path.exists(plot_path):
                try:
                    os.remove(plot_path)
                except Exception:
                    pass
            os.rename('Feature Importance.png', plot_path)

        print("Saving classifier model...")
        save_model(final_model, model_path)
        print("Classification model and plot saved successfully.")
    else:
        print("Classifier and plot already exist. Skipping classifier training.")

    # ------------------ CLUSTERING WORKFLOW ------------------
    if not clustering_exists:
        print("Initializing PyCaret Clustering Setup...")
        phishing_only = data[data['label'] == 1].copy()
        actor_labels = phishing_only['actor_profile'].reset_index(drop=True)
        clustering_features = phishing_only.drop(columns=['label', 'actor_profile']).columns.tolist()

        with open(cluster_feat_path, 'w') as f:
            json.dump(clustering_features, f)

        c = clu_setup(phishing_only[clustering_features], session_id=42, verbose=False)

        print("Creating KMeans model with 3 clusters...")
        kmeans_model = create_clu_model('kmeans', num_clusters=3)

        print("Assigning clusters to training data to build mapping...")
        assigned = assign_clu_model(kmeans_model)
        cluster_ids = assigned['Cluster']

        # Map each cluster ID to the most frequent actor profile
        mapping_df = pd.DataFrame({
            'Cluster': cluster_ids,
            'actor_profile': actor_labels
        })
        cluster_to_actor = mapping_df.groupby('Cluster')['actor_profile'].agg(lambda x: x.value_counts().idxmax()).to_dict()

        with open(cluster_map_path, 'w') as f:
            json.dump({str(k): v for k, v in cluster_to_actor.items()}, f)

        print("Saving clustering model...")
        save_clu_model(kmeans_model, 'models/threat_actor_profiler')
        print("Clustering model and mapping saved successfully.")
    else:
        print("Clustering assets already exist. Skipping clustering training.")


if __name__ == "__main__":
    train()