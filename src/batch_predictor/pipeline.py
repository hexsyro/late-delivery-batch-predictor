"""Builds the scikit-learn Pipeline (ColumnTransformer + classifier)."""
from sklearn.linear_model import LogisticRegression
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder 
from sklearn.impute import SimpleImputer



def build_pipeline(numeric,categorical):
    numeric_steps = Pipeline([("impute", SimpleImputer(strategy="median")),
                              ("scale", StandardScaler())
                              ])
    cat_steps = Pipeline([
         ("impute", SimpleImputer(strategy="most_frequent")),
         ("onehot", OneHotEncoder(handle_unknown="ignore")),
     ])
    
    pre = ColumnTransformer([("num", numeric_steps, numeric),
                              ("cat", cat_steps, categorical)])
    model=LogisticRegression(max_iter=1000)
    pipeline=Pipeline([("pre", pre), ("model", model)]).set_params(**{"model.solver": "liblinear",
                                                                      "model.penalty": "l2",
                                                                      "model.C": 1.0})
    return pipeline