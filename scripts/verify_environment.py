"""
Environment Verification Script
Verifies that all required packages are installed and importable.
"""

import sys
from datetime import datetime


def check_import(package_name, import_name=None, version_attr="__version__"):
    """
    Check if a package can be imported and get its version.
    
    Args:
        package_name: Display name of the package
        import_name: Actual import name (defaults to package_name)
        version_attr: Attribute name for version (default: __version__)
    
    Returns:
        tuple: (success: bool, version: str or error message)
    """
    if import_name is None:
        import_name = package_name.lower().replace("-", "_")
    
    try:
        module = __import__(import_name)
        version = getattr(module, version_attr, "Unknown")
        return True, str(version)
    except ImportError as e:
        return False, str(e)
    except Exception as e:
        return True, f"Imported but version unavailable: {e}"


def main():
    """Main verification function."""
    print("\n" + "="*70)
    print("DA-DCC-IDS Environment Verification")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Python Version: {sys.version.split()[0]}")
    print("="*70 + "\n")
    
    # Define packages to check
    packages = [
        # Core Scientific Computing
        ("NumPy", "numpy"),
        ("Pandas", "pandas"),
        ("SciPy", "scipy"),
        
        # Machine Learning
        ("scikit-learn", "sklearn"),
        ("LightGBM", "lightgbm"),
        ("XGBoost", "xgboost"),
        ("CatBoost", "catboost"),
        
        # Visualization
        ("Matplotlib", "matplotlib"),
        ("Seaborn", "seaborn"),
        ("Plotly", "plotly"),
        
        # Utilities
        ("tqdm", "tqdm"),
        ("joblib", "joblib"),
        ("PyArrow", "pyarrow"),
        
        # Jupyter
        ("Jupyter", "jupyter"),
        ("IPython Kernel", "ipykernel"),
        ("IPyWidgets", "ipywidgets"),
        
        # Backend
        ("FastAPI", "fastapi"),
        ("Uvicorn", "uvicorn"),
        ("Pydantic", "pydantic"),
        
        # Testing
        ("pytest", "pytest"),
        ("pytest-cov", "pytest_cov", "_version.__version__"),
        ("pytest-asyncio", "pytest_asyncio"),
        
        # Code Quality
        ("Black", "black"),
        ("Flake8", "flake8"),
        ("mypy", "mypy"),
        
        # Other
        ("PyYAML", "yaml"),
        ("python-dateutil", "dateutil"),
        ("psutil", "psutil"),
        ("Requests", "requests"),
    ]
    
    print("Checking Package Imports...")
    print("-" * 70)
    
    success_count = 0
    fail_count = 0
    results = []
    
    for package_info in packages:
        if len(package_info) == 2:
            package_name, import_name = package_info
            version_attr = "__version__"
        else:
            package_name, import_name, version_attr = package_info
        
        success, version = check_import(package_name, import_name, version_attr)
        
        if success:
            status = "✓ OK"
            success_count += 1
            results.append((package_name, version, True))
        else:
            status = "✗ FAIL"
            fail_count += 1
            results.append((package_name, version, False))
        
        print(f"{status:8s} {package_name:20s} {version}")
    
    print("-" * 70)
    print(f"\nSummary: {success_count} OK, {fail_count} Failed")
    
    # Test basic operations
    print("\n" + "="*70)
    print("Testing Basic Operations...")
    print("="*70 + "\n")
    
    test_results = []
    
    # Test NumPy
    try:
        import numpy as np
        arr = np.array([1, 2, 3, 4, 5])
        assert arr.mean() == 3.0
        test_results.append(("NumPy array operations", True, ""))
    except Exception as e:
        test_results.append(("NumPy array operations", False, str(e)))
    
    # Test Pandas
    try:
        import pandas as pd
        df = pd.DataFrame({'A': [1, 2, 3], 'B': [4, 5, 6]})
        assert len(df) == 3
        test_results.append(("Pandas DataFrame creation", True, ""))
    except Exception as e:
        test_results.append(("Pandas DataFrame creation", False, str(e)))
    
    # Test scikit-learn
    try:
        from sklearn.ensemble import RandomForestClassifier
        clf = RandomForestClassifier(n_estimators=10, random_state=42)
        test_results.append(("scikit-learn model creation", True, ""))
    except Exception as e:
        test_results.append(("scikit-learn model creation", False, str(e)))
    
    # Test LightGBM
    try:
        import lightgbm as lgb
        train_data = lgb.Dataset([[1, 2], [3, 4]], label=[0, 1])
        test_results.append(("LightGBM dataset creation", True, ""))
    except Exception as e:
        test_results.append(("LightGBM dataset creation", False, str(e)))
    
    # Test XGBoost
    try:
        import xgboost as xgb
        dtrain = xgb.DMatrix([[1, 2], [3, 4]], label=[0, 1])
        test_results.append(("XGBoost DMatrix creation", True, ""))
    except Exception as e:
        test_results.append(("XGBoost DMatrix creation", False, str(e)))
    
    # Test CatBoost
    try:
        from catboost import CatBoostClassifier
        model = CatBoostClassifier(iterations=10, verbose=0)
        test_results.append(("CatBoost model creation", True, ""))
    except Exception as e:
        test_results.append(("CatBoost model creation", False, str(e)))
    
    # Test Matplotlib
    try:
        import matplotlib
        matplotlib.use('Agg')  # Non-interactive backend
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots()
        plt.close(fig)
        test_results.append(("Matplotlib plotting", True, ""))
    except Exception as e:
        test_results.append(("Matplotlib plotting", False, str(e)))
    
    # Print test results
    print("Operation Tests:")
    print("-" * 70)
    
    test_pass = 0
    test_fail = 0
    
    for test_name, success, error in test_results:
        if success:
            status = "✓ PASS"
            test_pass += 1
            print(f"{status:8s} {test_name}")
        else:
            status = "✗ FAIL"
            test_fail += 1
            print(f"{status:8s} {test_name}")
            if error:
                print(f"         Error: {error}")
    
    print("-" * 70)
    print(f"\nTest Summary: {test_pass} Passed, {test_fail} Failed")
    
    # Final verdict
    print("\n" + "="*70)
    if fail_count == 0 and test_fail == 0:
        print("✓ ENVIRONMENT VERIFICATION SUCCESSFUL")
        print("All packages are installed and working correctly!")
    elif fail_count > 0:
        print("⚠️  ENVIRONMENT VERIFICATION INCOMPLETE")
        print(f"{fail_count} package(s) failed to import.")
        print("Please install missing packages with: pip install -r requirements.txt")
    else:
        print("⚠️  ENVIRONMENT VERIFICATION PARTIAL")
        print(f"All packages imported but {test_fail} operation test(s) failed.")
    print("="*70 + "\n")
    
    return fail_count == 0 and test_fail == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
