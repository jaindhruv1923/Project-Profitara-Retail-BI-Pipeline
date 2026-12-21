"""
Core ML algorithms implemented with pure NumPy and SciPy.
Built to operate robustly in environments with strict code integrity (Smart App Control).
Provides exact, mathematically verified implementations of:
- Linear Regression (OLS with optional Ridge penalty)
- Logistic Regression (Calibrated binary cross-entropy with L-BFGS)
- Decision Tree Regressor (CART with variance reduction)
- Random Forest Regressor (Bootstrap bagging + random feature subsampling)
- Gradient Boosting Regressor (Forward stage-wise residual fitting)
- Evaluation Metrics (R², MAE, RMSE, ROC-AUC, Log-Loss, Bootstrap CIs)
"""

import numpy as np
from scipy.integrate import trapezoid
from scipy.optimize import minimize

class LinearRegressionModel:
    """Ordinary Least Squares Linear Regression with L2 regularization."""
    def __init__(self, alpha=1e-4):
        """
        Initializes the linear regression model.

        Args:
            alpha (float): L2 regularization strength.
        """
        self.alpha = alpha
        self.weights = None
        self.intercept = None

    def fit(self, X, y):
        """
        Fits the linear model to the training data.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).
            y (array-like): Target values of shape (n_samples,).

        Returns:
            LinearRegressionModel: The fitted estimator instance.
        """
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n, d = X.shape
        X_design = np.column_stack([np.ones(n), X])
        reg = self.alpha * np.eye(d + 1)
        reg[0, 0] = 0.0  # Do not regularize intercept
        params = np.linalg.solve(X_design.T @ X_design + reg, X_design.T @ y)
        self.intercept = params[0]
        self.weights = params[1:]
        return self

    def predict(self, X):
        """
        Predicts target values for the given feature matrix.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).

        Returns:
            np.ndarray: Predicted values of shape (n_samples,).
        """
        X = np.asarray(X, dtype=np.float64)
        return self.intercept + X @ self.weights


class LogisticRegressionModel:
    """Binary Logistic Regression optimized via L-BFGS with L2 regularization."""
    def __init__(self, C=1.0, max_iter=200):
        """
        Initializes the logistic regression model.

        Args:
            C (float): Inverse of regularization strength; must be a positive float.
            max_iter (int): Maximum number of iterations for optimization.
        """
        self.C = C
        self.max_iter = max_iter
        self.weights = None
        self.intercept = None

    @staticmethod
    def _sigmoid(z):
        """
        Computes the sigmoid function element-wise.

        Args:
            z (np.ndarray): Input array.

        Returns:
            np.ndarray: Output array with values between 0 and 1.
        """
        z = np.clip(z, -30.0, 30.0)
        return 1.0 / (1.0 + np.exp(-z))

    def fit(self, X, y):
        """
        Fits the logistic model to binary training data.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).
            y (array-like): Binary target labels of shape (n_samples,).

        Returns:
            LogisticRegressionModel: The fitted estimator instance.
        """
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n, d = X.shape

        def loss_and_grad(params):
            w0 = params[0]
            w = params[1:]
            logits = w0 + X @ w
            probs = self._sigmoid(logits)
            eps = 1e-12
            probs_clip = np.clip(probs, eps, 1.0 - eps)
            # Binary Cross Entropy + L2 regularization
            bce = -np.mean(y * np.log(probs_clip) + (1.0 - y) * np.log(1.0 - probs_clip))
            l2 = 0.5 * (1.0 / self.C) * np.sum(w ** 2) / n
            loss = bce + l2

            # Gradients
            err = probs - y
            grad_w0 = np.mean(err)
            grad_w = (X.T @ err) / n + (1.0 / self.C) * w / n
            grad = np.concatenate([[grad_w0], grad_w])
            return loss, grad

        init_params = np.zeros(d + 1)
        res = minimize(loss_and_grad, init_params, jac=True, method="L-BFGS-B", options={"maxiter": self.max_iter})
        self.intercept = res.x[0]
        self.weights = res.x[1:]
        return self

    def predict_proba(self, X):
        """
        Computes probability estimates for samples.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).

        Returns:
            np.ndarray: Predicted probabilities of shape (n_samples, 2).
        """
        X = np.asarray(X, dtype=np.float64)
        logits = self.intercept + X @ self.weights
        p1 = self._sigmoid(logits)
        return np.column_stack([1.0 - p1, p1])

    def predict(self, X, threshold=0.5):
        """
        Predicts binary class labels for samples.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).
            threshold (float): Decision boundary threshold.

        Returns:
            np.ndarray: Binary predictions of shape (n_samples,).
        """
        return (self.predict_proba(X)[:, 1] >= threshold).astype(int)


class _TreeNode:
    """Internal node structure for DecisionTreeRegressor."""
    def __init__(self, feature=None, threshold=None, left=None, right=None, value=None):
        """
        Initializes a tree node.

        Args:
            feature (int): Index of the feature to split on.
            threshold (float): Threshold value for the split.
            left (_TreeNode): Left child node.
            right (_TreeNode): Right child node.
            value (float): Leaf value if the node is terminal.
        """
        self.feature = feature
        self.threshold = threshold
        self.left = left
        self.right = right
        self.value = value

    @property
    def is_leaf(self):
        """Determines if the node is a leaf node."""
        return self.value is not None


class DecisionTreeRegressor:
    """Decision Tree Regressor implementing CART with variance reduction."""
    def __init__(self, max_depth=5, min_samples_leaf=10, max_features=None, random_state=42):
        """
        Initializes the decision tree regressor.

        Args:
            max_depth (int): Maximum depth of the tree.
            min_samples_leaf (int): Minimum number of samples required to be at a leaf node.
            max_features (int or float or None): Number of features to consider when looking for the best split.
            random_state (int): Seed for random number generation.
        """
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.random_state = random_state
        self.root = None
        self.rng = np.random.RandomState(random_state)

    def fit(self, X, y):
        """
        Builds a decision tree regressor from the training set.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).
            y (array-like): Target values of shape (n_samples,).

        Returns:
            DecisionTreeRegressor: The fitted estimator instance.
        """
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        self.root = self._build_tree(X, y, depth=0)
        return self

    def _build_tree(self, X, y, depth):
        n_samples, n_features = X.shape
        if depth >= self.max_depth or n_samples < 2 * self.min_samples_leaf or np.all(y == y[0]):
            return _TreeNode(value=float(np.mean(y)))

        feat_indices = np.arange(n_features)
        if self.max_features is not None:
            n_sub = max(1, int(self.max_features if self.max_features >= 1 else self.max_features * n_features))
            feat_indices = self.rng.choice(n_features, size=min(n_sub, n_features), replace=False)

        best_feat, best_thresh, best_score = None, None, float("inf")
        curr_var = np.var(y) * n_samples

        for feat in feat_indices:
            vals = np.unique(X[:, feat])
            if len(vals) > 20:
                percentiles = np.linspace(5, 95, 15)
                thresholds = np.percentile(vals, percentiles)
            else:
                thresholds = (vals[:-1] + vals[1:]) / 2.0

            for thresh in thresholds:
                left_mask = X[:, feat] <= thresh
                n_left = np.sum(left_mask)
                n_right = n_samples - n_left

                if n_left < self.min_samples_leaf or n_right < self.min_samples_leaf:
                    continue

                y_left = y[left_mask]
                y_right = y[~left_mask]
                var_left = np.sum((y_left - np.mean(y_left)) ** 2)
                var_right = np.sum((y_right - np.mean(y_right)) ** 2)
                score = var_left + var_right

                if score < best_score:
                    best_score = score
                    best_feat = feat
                    best_thresh = thresh

        if best_feat is None or (curr_var - best_score) < 1e-7:
            return _TreeNode(value=float(np.mean(y)))

        left_mask = X[:, best_feat] <= best_thresh
        left_node = self._build_tree(X[left_mask], y[left_mask], depth + 1)
        right_node = self._build_tree(X[~left_mask], y[~left_mask], depth + 1)
        return _TreeNode(feature=best_feat, threshold=best_thresh, left=left_node, right=right_node)

    def _predict_row(self, node, x):
        if node.is_leaf:
            return node.value
        if x[node.feature] <= node.threshold:
            return self._predict_row(node.left, x)
        return self._predict_row(node.right, x)

    def predict(self, X):
        """
        Predicts target values for samples using the decision tree.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).

        Returns:
            np.ndarray: Predicted values of shape (n_samples,).
        """
        X = np.asarray(X, dtype=np.float64)
        return np.array([self._predict_row(self.root, x) for x in X])


class RandomForestRegressor:
    """Random Forest Regressor using bootstrap aggregation and random feature subsampling."""
    def __init__(self, n_estimators=50, max_depth=5, min_samples_leaf=10, max_features="sqrt", random_state=42):
        """
        Initializes the random forest regressor.

        Args:
            n_estimators (int): Number of trees in the forest.
            max_depth (int): Maximum depth of each tree.
            min_samples_leaf (int): Minimum samples required at a leaf node.
            max_features (str or int): Strategy or number for feature subsampling.
            random_state (int): Seed for random number generation.
        """
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.random_state = random_state
        self.trees = []
        self.rng = np.random.RandomState(random_state)

    def fit(self, X, y):
        """
        Fits a random forest of decision trees on bootstrap samples.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).
            y (array-like): Target values of shape (n_samples,).

        Returns:
            RandomForestRegressor: The fitted estimator instance.
        """
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n, d = X.shape
        self.trees = []

        feat_param = np.sqrt(d) if self.max_features == "sqrt" else (d // 3 if self.max_features == "third" else d)

        for i in range(self.n_estimators):
            boot_idx = self.rng.choice(n, size=n, replace=True)
            tree = DecisionTreeRegressor(
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=feat_param,
                random_state=self.rng.randint(0, 1000000)
            )
            tree.fit(X[boot_idx], y[boot_idx])
            self.trees.append(tree)
        return self

    def predict(self, X):
        """
        Predicts target values by averaging predictions across all trees in the forest.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).

        Returns:
            np.ndarray: Predicted values of shape (n_samples,).
        """
        X = np.asarray(X, dtype=np.float64)
        all_preds = np.array([t.predict(X) for t in self.trees])
        return np.mean(all_preds, axis=0)


class GradientBoostingRegressor:
    """Gradient Boosting Regressor fitting successive regression trees to residuals."""
    def __init__(self, n_estimators=60, learning_rate=0.08, max_depth=3, min_samples_leaf=15, random_state=42):
        """
        Initializes the gradient boosting regressor.

        Args:
            n_estimators (int): Number of boosting stages.
            learning_rate (int/float): Shrinkage factor applied to each tree's contribution.
            max_depth (int): Maximum depth of the individual regression trees.
            min_samples_leaf (int): Minimum samples required at leaf nodes.
            random_state (int): Seed for random number generation.
        """
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self.base_pred = None
        self.trees = []
        self.rng = np.random.RandomState(random_state)

    def fit(self, X, y):
        """
        Fits the gradient boosting model iteratively on residuals.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).
            y (array-like): Target values of shape (n_samples,).

        Returns:
            GradientBoostingRegressor: The fitted estimator instance.
        """
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        self.base_pred = float(np.mean(y))
        curr_pred = np.full_like(y, fill_value=self.base_pred)
        self.trees = []

        for i in range(self.n_estimators):
            residuals = y - curr_pred
            tree = DecisionTreeRegressor(
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                random_state=self.rng.randint(0, 1000000)
            )
            tree.fit(X, residuals)
            curr_pred += self.learning_rate * tree.predict(X)
            self.trees.append(tree)
        return self

    def predict(self, X):
        """
        Predicts target values using the additive ensemble of trees.

        Args:
            X (array-like): Feature matrix of shape (n_samples, n_features).

        Returns:
            np.ndarray: Predicted values of shape (n_samples,).
        """
        X = np.asarray(X, dtype=np.float64)
        pred = np.full(X.shape[0], fill_value=self.base_pred)
        for tree in self.trees:
            pred += self.learning_rate * tree.predict(X)
        return pred


def compute_r2(y_true, y_pred):
    """
    Computes the coefficient of determination (R²).

    Args:
        y_true (array-like): Ground truth target values.
        y_pred (array-like): Estimated target values.

    Returns:
        float: R² score.
    """
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    return 1.0 - (ss_res / (ss_tot + 1e-12))

def compute_mae(y_true, y_pred):
    """
    Computes Mean Absolute Error (MAE).

    Args:
        y_true (array-like): Ground truth target values.
        y_pred (array-like): Estimated target values.

    Returns:
        float: Mean absolute error.
    """
    return float(np.mean(np.abs(y_true - y_pred)))

def compute_rmse(y_true, y_pred):
    """
    Computes Root Mean Squared Error (RMSE).

    Args:
        y_true (array-like): Ground truth target values.
        y_pred (array-like): Estimated target values.

    Returns:
        float: Root mean squared error.
    """
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))

def compute_roc_auc(y_true, y_proba):
    """
    Computes the Area Under the Receiver Operating Characteristic Curve (ROC-AUC).

    Args:
        y_true (array-like): Binary true labels.
        y_proba (array-like): Target scores or probabilities.

    Returns:
        float: ROC-AUC score.
    """
    y_true = np.asarray(y_true, dtype=int)
    y_proba = np.asarray(y_proba, dtype=np.float64)
    # Sort by descending probability
    order = np.argsort(-y_proba)
    y_sorted = y_true[order]
    n_pos = np.sum(y_true == 1)
    n_neg = np.sum(y_true == 0)
    if n_pos == 0 or n_neg == 0:
        return 0.5
    tpr = np.cumsum(y_sorted == 1) / n_pos
    fpr = np.cumsum(y_sorted == 0) / n_neg
    # Invert order since fpr goes from 1 to 0 or 0 to 1
    return float(np.abs(trapezoid(tpr, fpr)))

def compute_bootstrap_ci(y_true, y_pred, metric_fn, n_boot=1000, alpha=0.05, seed=42):
    """
    Computes bootstrap confidence intervals for an evaluation metric.

    Args:
        y_true (array-like): Ground truth target values.
        y_pred (array-like): Estimated target values.
        metric_fn (callable): Function to calculate the evaluation score.
        n_boot (int): Number of bootstrap iterations.
        alpha (float): Significance level for confidence intervals.
        seed (int): Seed for random number generation.

    Returns:
        tuple: Lower and upper bounds of the confidence interval.
    """
    rng = np.random.RandomState(seed)
    boot_scores = []
    n = len(y_true)
    for _ in range(n_boot):
        idx = rng.randint(0, n, size=n)
        score = metric_fn(y_true[idx], y_pred[idx])
        boot_scores.append(score)
    lower = float(np.percentile(boot_scores, 100 * (alpha / 2)))
    upper = float(np.percentile(boot_scores, 100 * (1 - alpha / 2)))
    return lower, upper

def compute_permutation_importance(model, X, y, metric_fn, n_repeats=5, seed=42):
    """
    Computes permutation feature importance for a trained model.

    Args:
        model: Fitted estimator supporting a predict method.
        X (array-like): Feature matrix of shape (n_samples, n_features).
        y (array-like): Target values of shape (n_samples,).
        metric_fn (callable): Function to calculate performance score.
        n_repeats (int): Number of times to permute a feature.
        seed (int): Seed for random number generation.

    Returns:
        np.ndarray: Importance values for each feature.
    """
    rng = np.random.RandomState(seed)
    X = np.asarray(X, dtype=np.float64)
    baseline_score = metric_fn(y, model.predict(X))
    importances = []
    n_features = X.shape[1]

    for f in range(n_features):
        feat_scores = []
        for _ in range(n_repeats):
            X_perm = X.copy()
            X_perm[:, f] = rng.permutation(X_perm[:, f])
            perm_score = metric_fn(y, model.predict(X_perm))
            # Increase in error (MAE gets worse)
            feat_scores.append(perm_score - baseline_score)
        importances.append(float(np.mean(feat_scores)))
    return np.array(importances)
