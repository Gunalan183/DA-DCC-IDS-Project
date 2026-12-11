"""
Dataset Loader for TON_IoT Network Traffic
Loads and validates the dataset with proper class mapping.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TONIoTDatasetLoader:
    """
    Loader for TON_IoT network traffic dataset.
    
    Known Attack Classes (for training):
    - Normal (0)
    - Backdoor (1)
    - Injection (2)
    - Password (3)
    - DDoS (4)
    - Ransomware (5)
    - DoS (6)
    
    Unknown Attack Classes (for open-set testing):
    - XSS (7)
    - Scanning (8)
    - MITM (9)
    """
    
    # Class mapping for the simplified prototype
    KNOWN_CLASSES = {
        'normal': 0,
        'backdoor': 1,
        'injection': 2,
        'password': 3,
        'ddos': 4,
        'ransomware': 5,
        'dos': 6
    }
    
    UNKNOWN_CLASSES = {
        'xss': 7,
        'scanning': 8,
        'mitm': 9
    }
    
    ALL_CLASSES = {**KNOWN_CLASSES, **UNKNOWN_CLASSES}
    
    def __init__(self, dataset_path: str):
        """
        Initialize dataset loader.
        
        Args:
            dataset_path: Path to the CSV file
        """
        self.dataset_path = Path(dataset_path)
        self.df = None
        
        if not self.dataset_path.exists():
            raise FileNotFoundError(f"Dataset not found at: {dataset_path}")
    
    def load_data(self, nrows: int = None) -> pd.DataFrame:
        """
        Load dataset from CSV.
        
        Args:
            nrows: Number of rows to load (None for all)
            
        Returns:
            DataFrame with loaded data
        """
        logger.info(f"Loading dataset from: {self.dataset_path}")
        
        self.df = pd.read_csv(self.dataset_path, nrows=nrows)
        
        logger.info(f"Loaded {len(self.df)} rows with {len(self.df.columns)} columns")
        
        return self.df
    
    def validate_dataset(self) -> Dict:
        """
        Validate dataset structure and content.
        
        Returns:
            Dictionary with validation results
        """
        if self.df is None:
            raise ValueError("Dataset not loaded. Call load_data() first.")
        
        validation = {
            'total_rows': len(self.df),
            'total_columns': len(self.df.columns),
            'has_label_column': 'label' in self.df.columns,
            'has_type_column': 'type' in self.df.columns,
            'missing_values': int(self.df.isnull().sum().sum()),
            'unique_types': self.df['type'].unique().tolist() if 'type' in self.df.columns else [],
            'type_distribution': self.df['type'].value_counts().to_dict() if 'type' in self.df.columns else {},
        }
        
        logger.info(f"Dataset validation: {validation}")
        
        return validation
    
    def map_classes(self) -> pd.DataFrame:
        """
        Map string attack types to numeric labels.
        
        Returns:
            DataFrame with 'attack_class' column added
        """
        if self.df is None:
            raise ValueError("Dataset not loaded. Call load_data() first.")
        
        # Map attack types to class IDs
        self.df['attack_class'] = self.df['type'].str.lower().map(self.ALL_CLASSES)
        
        # Check for unmapped classes
        unmapped = self.df[self.df['attack_class'].isna()]['type'].unique()
        if len(unmapped) > 0:
            logger.warning(f"Unmapped attack types: {unmapped}")
        
        logger.info(f"Mapped {len(self.df)} samples to attack classes")
        
        return self.df
    
    def split_known_unknown(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Split dataset into known and unknown attack samples.
        
        Returns:
            Tuple of (known_df, unknown_df)
        """
        if 'attack_class' not in self.df.columns:
            self.map_classes()
        
        # Known classes: 0-6
        known_df = self.df[self.df['attack_class'] <= 6].copy()
        
        # Unknown classes: 7-9
        unknown_df = self.df[self.df['attack_class'] > 6].copy()
        
        logger.info(f"Known samples: {len(known_df)}, Unknown samples: {len(unknown_df)}")
        
        return known_df, unknown_df
    
    def get_feature_columns(self) -> List[str]:
        """
        Get list of feature columns (excluding target columns).
        
        Returns:
            List of feature column names
        """
        if self.df is None:
            raise ValueError("Dataset not loaded. Call load_data() first.")
        
        # Exclude target columns and IP addresses
        exclude_cols = ['label', 'type', 'attack_class', 'src_ip', 'dst_ip']
        
        feature_cols = [col for col in self.df.columns if col not in exclude_cols]
        
        logger.info(f"Found {len(feature_cols)} feature columns")
        
        return feature_cols
    
    def get_class_distribution(self) -> Dict:
        """
        Get distribution of attack classes.
        
        Returns:
            Dictionary with class counts
        """
        if 'attack_class' not in self.df.columns:
            self.map_classes()
        
        distribution = {
            int(k): int(v)
            for k, v in self.df['attack_class'].value_counts().sort_index().items()
        }
        
        # Add class names
        class_names = {v: k for k, v in self.ALL_CLASSES.items()}
        named_distribution = {
            class_names.get(k, f"class_{k}"): v 
            for k, v in distribution.items()
        }
        
        return named_distribution
    
    def get_summary_statistics(self) -> Dict:
        """
        Get summary statistics about the dataset.
        
        Returns:
            Dictionary with summary stats
        """
        if self.df is None:
            raise ValueError("Dataset not loaded. Call load_data() first.")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        
        summary = {
            'total_samples': int(len(self.df)),
            'total_features': int(len(self.df.columns)),
            'numeric_features': int(len(numeric_cols)),
            'categorical_features': int(len(self.df.columns) - len(numeric_cols)),
            'missing_values_total': int(self.df.isnull().sum().sum()),
            'duplicate_rows': int(self.df.duplicated().sum()),
            'memory_usage_mb': float(self.df.memory_usage(deep=True).sum() / (1024 ** 2)),
        }
        
        return summary


def load_ton_iot_dataset(csv_path: str, nrows: int = None) -> Tuple[pd.DataFrame, Dict]:
    """
    Convenience function to load and validate TON_IoT dataset.
    
    Args:
        csv_path: Path to CSV file
        nrows: Number of rows to load
        
    Returns:
        Tuple of (DataFrame, validation_dict)
    """
    loader = TONIoTDatasetLoader(csv_path)
    df = loader.load_data(nrows=nrows)
    validation = loader.validate_dataset()
    loader.map_classes()
    
    return df, validation


if __name__ == "__main__":
    # Test the loader
    dataset_path = "train_test_network.csv"
    
    loader = TONIoTDatasetLoader(dataset_path)
    df = loader.load_data()
    
    print("\n" + "="*60)
    print("Dataset Validation")
    print("="*60)
    validation = loader.validate_dataset()
    for key, value in validation.items():
        print(f"{key}: {value}")
    
    print("\n" + "="*60)
    print("Class Mapping")
    print("="*60)
    loader.map_classes()
    print(loader.get_class_distribution())
    
    print("\n" + "="*60)
    print("Known vs Unknown Split")
    print("="*60)
    known_df, unknown_df = loader.split_known_unknown()
    print(f"Known samples: {len(known_df)}")
    print(f"Unknown samples: {len(unknown_df)}")
    
    print("\n" + "="*60)
    print("Summary Statistics")
    print("="*60)
    summary = loader.get_summary_statistics()
    for key, value in summary.items():
        print(f"{key}: {value}")
