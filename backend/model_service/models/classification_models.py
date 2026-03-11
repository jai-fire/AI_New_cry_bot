from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.naive_bayes import GaussianNB
import pandas as pd
from typing import Dict, Any, Optional, List

from backend.model_service.models.base_model import BaseModel

class LogisticRegressionModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = LogisticRegression(random_state=42, solver='liblinear')

    def train(self, X: pd.DataFrame, y: pd.Series):
        X_scaled = self.preprocess_data(X, fit=True)
        self.model.fit(X_scaled, y)

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None: return None
        X_scaled = self.preprocess_data(X_latest, fit=False)
        if X_scaled.shape[0] == 0: return None
        raw_prediction = self.model.predict_proba(X_scaled)[0]

        return self.postprocess_predictions({
            'probability_up': raw_prediction[1],
            'probability_down': raw_prediction[0],
            'expected_return': (raw_prediction[1] - raw_prediction[0]) * 0.01
        })

class SVMModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        # SVC can provide probability estimates if probability=True
        self.model = SVC(probability=True, random_state=42)

    def train(self, X: pd.DataFrame, y: pd.Series):
        X_scaled = self.preprocess_data(X, fit=True)
        self.model.fit(X_scaled, y)

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None: return None
        X_scaled = self.preprocess_data(X_latest, fit=False)
        if X_scaled.shape[0] == 0: return None
        raw_prediction = self.model.predict_proba(X_scaled)[0]

        return self.postprocess_predictions({
            'probability_up': raw_prediction[1],
            'probability_down': raw_prediction[0],
            'expected_return': (raw_prediction[1] - raw_prediction[0]) * 0.01
        })

class NaiveBayesModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = GaussianNB()

    def train(self, X: pd.DataFrame, y: pd.Series):
        X_scaled = self.preprocess_data(X, fit=True)
        self.model.fit(X_scaled, y)

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None: return None
        X_scaled = self.preprocess_data(X_latest, fit=False)
        if X_scaled.shape[0] == 0: return None
        raw_prediction = self.model.predict_proba(X_scaled)[0]

        return self.postprocess_predictions({
            'probability_up': raw_prediction[1],
            'probability_down': raw_prediction[0],
            'expected_return': (raw_prediction[1] - raw_prediction[0]) * 0.01
        })
