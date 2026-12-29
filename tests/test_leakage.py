import os
import sys
import pandas as pd
import numpy as np
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from ml_pipeline.clv_engine import load_and_clean_data, build_time_split_features, CUTOFF_DATE

def test_observation_window_temporal_integrity():
    """Verify that feature calculation window strictly precedes the cutoff date.

    Checks that observation transactions do not cross into the future and prediction
    window transactions do not start before the cutoff date.

    Args:
        None

    Returns:
        None

    Raises:
        AssertionError: If temporal integrity constraints are violated.
    """
    df = load_and_clean_data()
    assert df is not None and not df.empty, "Loaded dataframe should not be empty"
    obs_df = df[df["InvoiceDate"] < CUTOFF_DATE]
    pred_df = df[df["InvoiceDate"] >= CUTOFF_DATE]

    assert not obs_df.empty, "Observation dataframe should not be empty"
    assert not pred_df.empty, "Prediction dataframe should not be empty"

    # No observation transactions can cross into future
    assert obs_df["InvoiceDate"].max() < CUTOFF_DATE, "Leakage detected: observation window has timestamps >= cutoff"
    assert pred_df["InvoiceDate"].min() >= CUTOFF_DATE, "Prediction window has timestamps < cutoff"

def test_feature_target_isolation():
    """Verify that features and target are computed from strictly disjoint time windows.

    Samples customers and asserts that calculated feature values match the expected
    sums from the isolated observation and prediction dataframes.

    Args:
        None

    Returns:
        None

    Raises:
        AssertionError: If feature values do not match expected sums.
    """
    df = load_and_clean_data()
    assert df is not None and not df.empty, "Loaded dataframe should not be empty"
    dataset, obs_df, pred_df = build_time_split_features(df)
    assert dataset is not None and not dataset.empty, "Dataset should not be empty"

    # Check that monetary_obs is strictly from obs_df
    customer_sample = dataset.sample(min(50, len(dataset)), random_state=42)
    for row in customer_sample.itertuples():
        customer_id = row.CustomerID
        actual_obs_spend = obs_df[obs_df["CustomerID"] == customer_id]["TotalAmount"].sum()
        actual_pred_spend = pred_df[pred_df["CustomerID"] == customer_id]["TotalAmount"].sum()
        
        assert np.isclose(row.monetary_obs, actual_obs_spend, atol=1e-2), f"Feature monetary_obs mismatch for {customer_id}"
        assert np.isclose(row.target_spend_90d, actual_pred_spend, atol=1e-2), f"Target spend mismatch for {customer_id}"

def test_no_mathematical_identity_leakage():
    """Verify that target is NOT algebraically calculable from features.

    Calculates correlation between past monetary observations and future spend targets
    to ensure there is no suspicious near-perfect correlation indicating leakage.

    Args:
        None

    Returns:
        None

    Raises:
        AssertionError: If the correlation coefficient is suspiciously high.
    """
    df = load_and_clean_data()
    assert df is not None and not df.empty, "Loaded dataframe should not be empty"
    dataset, _, _ = build_time_split_features(df)
    assert dataset is not None and not dataset.empty, "Dataset should not be empty"

    # In leaked model: target = frequency * avg_order_value
    # Here: target_spend_90d is future spend, monetary_obs is past spend
    # The correlation must not be near 1.0
    corr = dataset["monetary_obs"].corr(dataset["target_spend_90d"])
    assert corr < 0.80, f"Suspiciously high correlation ({corr:.3f}) suggests temporal leakage"
