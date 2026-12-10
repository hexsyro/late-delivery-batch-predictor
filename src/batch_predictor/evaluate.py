"""Evaluation metrics: ROC-AUC, PR-AUC and recall at a probability threshold."""

from sklearn.metrics import recall_score,average_precision_score, roc_auc_score



def evaluate_pipeline(pipeline, X_test, y_test):
    print("Multimodal pipeline fitted successfully! Features out:", pipeline.named_steps["pre"].get_feature_names_out())

    pred = pipeline.predict(X_test); proba = pipeline.predict_proba(X_test)[:, 1]

    return {"recall": f"{recall_score(y_test, pred):.4f}", 
            "roc_auc": f"{roc_auc_score(y_test, proba):.4f}", 
            "pr_auc": f"{average_precision_score(y_test, proba):.4f}"}