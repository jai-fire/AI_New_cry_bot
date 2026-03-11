from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
import pandas as pd
from typing import Dict, Any, Optional, List

from backend.model_service.models.base_model import BaseModel

class RandomForestModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)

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

class ExtraTreesModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = ExtraTreesClassifier(n_estimators=100, random_state=42)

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

class XGBoostModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = XGBClassifier(use_label_encoder=False, eval_metric='logloss', random_state=42)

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

class LightGBMModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = LGBMClassifier(random_state=42)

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

class CatBoostModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = CatBoostClassifier(iterations=100, learning_rate=0.1, depth=6, loss_function='Logloss', verbose=0, random_state=42)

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
