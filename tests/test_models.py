import unittest
import numpy as np
from ml_pipeline.models import (
    LinearRegressionModel,
    LogisticRegressionModel,
    DecisionTreeRegressor,
    RandomForestRegressor,
    GradientBoostingRegressor,
    compute_r2,
    compute_mae,
    compute_rmse,
    compute_roc_auc,
    compute_bootstrap_ci,
    compute_permutation_importance
)

class TestModels(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)
        self.X_reg = np.random.randn(50, 3)
        self.y_reg = 3.5 * self.X_reg[:, 0] - 1.2 * self.X_reg[:, 1] + 2.0 + np.random.randn(50) * 0.1
        
        self.X_bin = np.random.randn(50, 2)
        self.y_bin = (self.X_bin[:, 0] + self.X_bin[:, 1] > 0).astype(int)

    def test_linear_regression(self):
        model = LinearRegressionModel(alpha=1e-3)
        model.fit(self.X_reg, self.y_reg)
        preds = model.predict(self.X_reg)
        self.assertEqual(preds.shape, (50,))
        r2 = compute_r2(self.y_reg, preds)
        self.assertGreater(r2, 0.8)

    def test_logistic_regression(self):
        model = LogisticRegressionModel(C=1.0)
        model.fit(self.X_bin, self.y_bin)
        probs = model.predict_proba(self.X_bin)
        self.assertEqual(probs.shape, (50, 2))
        preds = model.predict(self.X_bin)
        self.assertEqual(preds.shape, (50,))
        auc = compute_roc_auc(self.y_bin, probs[:, 1])
        self.assertGreaterEqual(auc, 0.5)

    def test_decision_tree_regressor(self):
        model = DecisionTreeRegressor(max_depth=3, min_samples_leaf=5, random_state=42)
        model.fit(self.X_reg, self.y_reg)
        preds = model.predict(self.X_reg)
        self.assertEqual(preds.shape, (50,))
        rmse = compute_rmse(self.y_reg, preds)
        self.assertLess(rmse, 2.0)

    def test_random_forest_regressor(self):
        model = RandomForestRegressor(n_estimators=10, max_depth=3, min_samples_leaf=5, random_state=42)
        model.fit(self.X_reg, self.y_reg)
        preds = model.predict(self.X_reg)
        self.assertEqual(preds.shape, (50,))
        mae = compute_mae(self.y_reg, preds)
        self.assertLess(mae, 2.0)

    def test_gradient_boosting_regressor(self):
        model = GradientBoostingRegressor(n_estimators=10, max_depth=2, min_samples_leaf=5, random_state=42)
        model.fit(self.X_reg, self.y_reg)
        preds = model.predict(self.X_reg)
        self.assertEqual(preds.shape, (50,))
        r2 = compute_r2(self.y_reg, preds)
        self.assertGreater(r2, 0.5)

    def test_metrics_and_utilities(self):
        y_true = np.array([1.0, 2.0, 3.0, 4.0])
        y_pred = np.array([1.1, 1.9, 3.2, 3.8])
        
        r2 = compute_r2(y_true, y_pred)
        mae = compute_mae(y_true, y_pred)
        rmse = compute_rmse(y_true, y_pred)
        
        self.assertIsInstance(r2, float)
        self.assertIsInstance(mae, float)
        self.assertIsInstance(rmse, float)

        lower, upper = compute_bootstrap_ci(y_true, y_pred, compute_mae, n_boot=50, seed=42)
        self.assertLessEqual(lower, upper)

        model = LinearRegressionModel()
        model.fit(self.X_reg, self.y_reg)
        importances = compute_permutation_importance(model, self.X_reg, self.y_reg, compute_mae, n_repeats=2, seed=42)
        self.assertEqual(importances.shape, (3,))

if __name__ == '__main__':
    unittest.main()
