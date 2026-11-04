"""Event-separated split and feature-integrity helpers."""

from __future__ import annotations

import pandas as pd
from sklearn.model_selection import train_test_split


LABEL_COLUMNS = ("event_id", "split", "detection_label", "fault_class", "fault_phases", "fault_bus", "fault_resistance_ohm", "load_scale", "source_pu", "phase_load_scales", "measurement_noise_percent", "operating_condition", "seed")


def feature_columns(frame: pd.DataFrame) -> list[str]:
    return [column for column in frame.columns if column not in LABEL_COLUMNS]


def split_events(frame: pd.DataFrame, seed: int = 20261103) -> pd.DataFrame:
    """Assign 70/15/15 splits by unique event ID, stratified by fault class."""
    if frame.event_id.duplicated().any():
        raise ValueError("Objective II has one phasor measurement record per event; duplicate event IDs are not permitted.")
    if frame.fault_class.value_counts().min() < 7:
        raise ValueError("Every class requires at least seven events for a 70/15/15 stratified split.")
    train_ids, holdout_ids = train_test_split(frame.event_id, test_size=0.30, random_state=seed, stratify=frame.fault_class)
    holdout = frame[frame.event_id.isin(holdout_ids)]
    validation_ids, test_ids = train_test_split(holdout.event_id, test_size=0.50, random_state=seed, stratify=holdout.fault_class)
    result = frame.copy()
    result["split"] = "train"
    result.loc[result.event_id.isin(validation_ids), "split"] = "validation"
    result.loc[result.event_id.isin(test_ids), "split"] = "test"
    return result


def validate_dataset(frame: pd.DataFrame) -> None:
    if frame.empty or frame.event_id.duplicated().any():
        raise ValueError("Dataset must contain non-duplicated event records.")
    features = feature_columns(frame)
    if not features or frame[features].isna().any().any():
        raise ValueError("Electrical features must be present and finite.")
    if not set(frame.detection_label) <= {"NORMAL", "FAULT"}:
        raise ValueError("Invalid detection labels.")
    if not set(frame.fault_class) <= {"NORMAL", "LG", "LL", "LLG", "LLL"}:
        raise ValueError("Invalid fault labels.")
    if set(frame.split) != {"train", "validation", "test"}:
        raise ValueError("All train, validation and test splits are required.")
    memberships = frame.groupby("event_id").split.nunique()
    if memberships.max() != 1:
        raise ValueError("An event appears in more than one partition.")
