import os
import sys
import unittest
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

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
    compute_permutation_importance,
)


class TestLinearRegressionModel(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)

    def test_fit_and_predict(self):
        X = np.random.randn(50, 3)
        w_true = np.array([2.0, -1.0, 0.5])
        y = X @ w_true + 3.0 + np.random.randn(50) * 0.01

        model = LinearRegressionModel(alpha=1e-4)
        model.fit(X, y)
        preds = model.predict(X)

        self.assertIsNotNone(model.intercept)
        self.assertIsNotNone(model.weights)
        self.assertIsNotNone(preds)
        self.assertEqual(len(model.weights), 3)
        self.assertAlmostEqual(float(model.intercept), 3.0, places=1)
        self.assertAlmostEqual(compute_r2(y, preds), 1.0, places=2)


class TestLogisticRegressionModel(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)

    def test_fit_and_predict(self):
        X = np.random.randn(100, 2)
        y = (X[:, 0] + X[:, 1] > 0).astype(int)

        model = LogisticRegressionModel(C=1.0, max_iter=100)
        model.fit(X, y)
        probs = model.predict_proba(X)
        preds = model.predict(X)

        self.assertIsNotNone(probs)
        self.assertIsNotNone(preds)
        self.assertEqual(probs.shape, (100, 2))
        self.assertTrue(np.all((probs >= 0.0) & (probs <= 1.0)))
        self.assertEqual(preds.shape, (100,))
        self.assertTrue(np.array_equal(preds, (probs[:, 1] >= 0.5).astype(int)))


class TestDecisionTreeRegressor(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)

    def test_fit_and_predict(self):
        X = np.random.randn(60, 2)
        y = X[:, 0] * 2.0 + X[:, 1]

        tree = DecisionTreeRegressor(max_depth=3, min_samples_leaf=5, random_state=42)
        tree.fit(X, y)
        preds = tree.predict(X)

        self.assertIsNotNone(preds)
        self.assertEqual(preds.shape, (60,))
        self.assertIsNotNone(tree.root)


class TestRandomForestRegressor(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)

    def test_fit_and_predict(self):
        X = np.random.randn(50, 4)
        y = X[:, 0] + X[:, 1]

        rf = RandomForestRegressor(n_estimators=5, max_depth=3, min_samples_leaf=2, random_state=42)
        rf.fit(X, y)
        preds = rf.predict(X)

        self.assertIsNotNone(preds)
        self.assertEqual(preds.shape, (50,))
        self.assertIsNotNone(rf.trees)
        self.assertEqual(len(rf.trees), 5)


class TestGradientBoostingRegressor(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)

    def test_fit_and_predict(self):
        X = np.random.randn(50, 2)
        y = X[:, 0] * 3.0

        gbr = GradientBoostingRegressor(n_estimators=10, learning_rate=0.1, max_depth=2, min_samples_leaf=2, random_state=42)
        gbr.fit(X, y)
        preds = gbr.predict(X)

        self.assertIsNotNone(preds)
        self.assertEqual(preds.shape, (50,))
        self.assertIsNotNone(gbr.trees)
        self.assertEqual(len(gbr.trees), 10)


class TestMetricsAndUtils(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)

    def test_r2_mae_rmse(self):
        y_true = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        y_pred = np.array([1.1, 1.9, 3.2, 3.8, 5.1])

        r2 = compute_r2(y_true, y_pred)
        mae = compute_mae(y_true, y_pred)
        rmse = compute_rmse(y_true, y_pred)

        self.assertIsNotNone(r2)
        self.assertIsNotNone(mae)
        self.assertIsNotNone(rmse)
        self.assertGreater(r2, 0.9)
        self.assertAlmostEqual(mae, 0.14, places=2)
        self.assertGreater(rmse, 0.0)

    def test_roc_auc(self):
        y_true = np.array([0, 0, 1, 1])
        y_proba = np.array([0.1, 0.2, 0.8, 0.9])
        auc = compute_roc_auc(y_true, y_proba)
        self.assertIsNotNone(auc)
        self.assertAlmostEqual(auc, 1.0, places=2)

        y_single = np.array([1, 1, 1])
        auc_single = compute_roc_auc(y_single, y_proba[:3])
        self.assertIsNotNone(auc_single)
        self.assertEqual(auc_single, 0.5)

    def test_bootstrap_ci(self):
        y_true = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        y_pred = y_true + 0.1
        lower, upper = compute_bootstrap_ci(y_true, y_pred, compute_mae, n_boot=50, seed=42)
        self.assertIsNotNone(lower)
        self.assertIsNotNone(upper)
        self.assertLessEqual(lower, upper)
        self.assertAlmostEqual(lower, 0.1, places=2)
        self.assertAlmostEqual(upper, 0.1, places=2)

    def test_permutation_importance(self):
        X = np.random.randn(40, 2)
        y = X[:, 0] * 5.0

        model = LinearRegressionModel().fit(X, y)
        importances = compute_permutation_importance(model, X, y, compute_mae, n_repeats=3, seed=42)

        self.assertIsNotNone(importances)
        self.assertEqual(len(importances), 2)
        self.assertGreater(importances[0], importances[1])


if __name__ == "__main__":
    unittest.main()
