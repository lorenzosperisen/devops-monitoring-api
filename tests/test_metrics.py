from api.metrics import get_system_metrics

def test_get_system_metrics():
    metrics = get_system_metrics()
    
    assert "cpu_percent" in metrics
    assert "memory_percent" in metrics
    assert "disk_percent" in metrics
    assert "memory_used_gb" in metrics
    
    assert 0.0 <= metrics["cpu_percent"] <= 100.0
    assert 0.0 <= metrics["memory_percent"] <= 100.0
    assert 0.0 <= metrics["disk_percent"] <= 100.0
    assert metrics["memory_used_gb"] >= 0.0