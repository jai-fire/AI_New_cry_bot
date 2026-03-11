from .base_model import BaseModel
from .lstm_model import LSTMModel
from .gru_model import GRUModel
from .transformer_model import TransformerModel
from .tree_models import RandomForestModel, XGBoostModel, LightGBMModel, CatBoostModel, ExtraTreesModel
from .statistical_models import ARIMAModel, GARCHModel, KalmanFilterModel
from .classification_models import LogisticRegressionModel, SVMModel, NaiveBayesModel
from .rl_models import PPOAgent, DQN_Agent, A2CAgent
from .cnn_model import TemporalCNNModel # New model
from .autoencoder_model import AutoencoderModel # New model
from .nn_ensemble_model import NeuralNetworkEnsembleModel # New meta model

def get_all_model_classes():
    return [
        LSTMModel,
        GRUModel,
        TemporalCNNModel,
        TransformerModel,
        AutoencoderModel,
        RandomForestModel,
        ExtraTreesModel,
        XGBoostModel,
        LightGBMModel,
        CatBoostModel,
        ARIMAModel,
        GARCHModel,
        KalmanFilterModel,
        LogisticRegressionModel,
        SVMModel,
        NaiveBayesModel,
        PPOAgent,
        DQN_Agent,
        A2CAgent,
        NeuralNetworkEnsembleModel # Include the new meta model
        # Add meta models here if they are standalone trainable models
    ]
