"""
Hardware Inspection Script
Inspects system hardware capabilities for ML workload optimization.
"""

import platform
import psutil
import os
import sys
from datetime import datetime


def get_cpu_info():
    """Get CPU information."""
    info = {
        "processor": platform.processor(),
        "architecture": platform.machine(),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "max_frequency": f"{psutil.cpu_freq().max:.2f} MHz" if psutil.cpu_freq() else "Unknown",
        "current_frequency": f"{psutil.cpu_freq().current:.2f} MHz" if psutil.cpu_freq() else "Unknown",
    }
    return info


def get_memory_info():
    """Get memory information."""
    mem = psutil.virtual_memory()
    info = {
        "total": f"{mem.total / (1024**3):.2f} GB",
        "available": f"{mem.available / (1024**3):.2f} GB",
        "used": f"{mem.used / (1024**3):.2f} GB",
        "percentage": f"{mem.percent}%",
    }
    return info


def get_disk_info():
    """Get disk information for the current drive."""
    # Get the drive where this script is located
    script_path = os.path.abspath(__file__)
    drive = os.path.splitdrive(script_path)[0]
    
    if drive:
        disk = psutil.disk_usage(drive + "\\")
        info = {
            "drive": drive,
            "total": f"{disk.total / (1024**3):.2f} GB",
            "used": f"{disk.used / (1024**3):.2f} GB",
            "free": f"{disk.free / (1024**3):.2f} GB",
            "percentage": f"{disk.percent}%",
        }
    else:
        info = {"error": "Could not determine drive"}
    
    return info


def get_gpu_info():
    """Get GPU information if available."""
    try:
        import torch
        if torch.cuda.is_available():
            info = {
                "available": True,
                "device_count": torch.cuda.device_count(),
                "device_name": torch.cuda.get_device_name(0),
                "compute_capability": torch.cuda.get_device_capability(0),
                "total_memory": f"{torch.cuda.get_device_properties(0).total_memory / (1024**3):.2f} GB",
            }
        else:
            info = {"available": False, "note": "PyTorch installed but no CUDA device found"}
    except ImportError:
        info = {"available": False, "note": "PyTorch not installed - CPU-only mode"}
    
    return info


def get_system_info():
    """Get general system information."""
    info = {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "python_version": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
    }
    return info


def get_ml_recommendations():
    """Get ML workload recommendations based on hardware."""
    cpu_cores = psutil.cpu_count(logical=False)
    total_mem_gb = psutil.virtual_memory().total / (1024**3)
    
    recommendations = []
    
    # CPU worker threads
    if cpu_cores:
        recommended_workers = max(1, cpu_cores - 1)  # Leave one core for OS
        recommendations.append(f"Recommended worker threads: {recommended_workers}")
        recommendations.append(f"  - Use n_jobs={recommended_workers} in scikit-learn")
        recommendations.append(f"  - Use num_threads={recommended_workers} in LightGBM/XGBoost")
    
    # Memory recommendations
    if total_mem_gb < 8:
        recommendations.append("⚠️  WARNING: Low memory (<8GB) - Use chunked data processing")
    elif total_mem_gb < 16:
        recommendations.append("⚠️  Moderate memory (<16GB) - Consider using Parquet and chunking for large datasets")
    else:
        recommendations.append("✓ Sufficient memory for most ML workloads")
    
    # GPU recommendations
    gpu_info = get_gpu_info()
    if not gpu_info.get("available", False):
        recommendations.append("ℹ️  No GPU detected - Using CPU-only implementations")
        recommendations.append("  - Ensure CPU versions of LightGBM, XGBoost, CatBoost are installed")
    else:
        recommendations.append(f"✓ GPU available: {gpu_info.get('device_name', 'Unknown')}")
    
    return recommendations


def print_section(title, data, indent=0):
    """Print a formatted section."""
    indent_str = "  " * indent
    print(f"\n{indent_str}{'='*50}")
    print(f"{indent_str}{title}")
    print(f"{indent_str}{'='*50}")
    
    if isinstance(data, dict):
        for key, value in data.items():
            print(f"{indent_str}{key:20s}: {value}")
    elif isinstance(data, list):
        for item in data:
            print(f"{indent_str}  • {item}")


def main():
    """Main function to run hardware inspection."""
    print("\n" + "="*70)
    print("DA-DCC-IDS Hardware Inspection Report")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # System Information
    print_section("System Information", get_system_info())
    
    # CPU Information
    print_section("CPU Information", get_cpu_info())
    
    # Memory Information
    print_section("Memory Information", get_memory_info())
    
    # Disk Information
    print_section("Disk Information", get_disk_info())
    
    # GPU Information
    print_section("GPU Information", get_gpu_info())
    
    # ML Recommendations
    print_section("ML Workload Recommendations", get_ml_recommendations())
    
    print("\n" + "="*70)
    print("Inspection Complete!")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
