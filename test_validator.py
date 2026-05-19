"""
test_validator.py
-----------------
Test cases for the feature validation pipeline.
"""

import pytest
from validator import CodeAnalysisRequest, check_empty_code, check_unsupported_language, check_oversized_file, check_dangerous_code
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_check_unsupported_language():
    with pytest.raises(ValueError, match="Unsupported language"):
        check_unsupported_language("ruby")
    
    assert check_unsupported_language("python") == "python"

def test_check_empty_code():
    with pytest.raises(ValueError, match="Code is too short"):
        check_empty_code("a")
    
    assert check_empty_code("print('Hello')") == "print('Hello')"

def test_check_oversized_file():
    oversized = "a" * 10001
    with pytest.raises(ValueError, match="Code exceeds the maximum allowed length"):
        check_oversized_file(oversized)
    
    normal_code = "print('hello')"
    assert check_oversized_file(normal_code) == normal_code

def test_check_dangerous_code():
    dangerous_patterns = [
        "eval('1 + 1')",
        "exec('print(1)')",
        "os.system('ls')",
        "subprocess.Popen(['ls'])",
        "__import__('os').system('ls')"
    ]
    
    for pattern in dangerous_patterns:
        with pytest.raises(ValueError, match="Dangerous code patterns detected"):
            check_dangerous_code(pattern)
            
    safe_code = "def safe(): return 1 + 1"
    assert check_dangerous_code(safe_code) == safe_code

def test_fastapi_valid_request():
    payload = {
        "language": "python",
        "code": "def hello():\n    print('world')\n"
    }
    response = client.post("/analyze", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["language"] == "python"

def test_fastapi_invalid_json():
    # Sending invalid JSON (missing field types, wrong structure)
    payload = {
        "language": "python"
        # missing code
    }
    response = client.post("/analyze", json=payload)
    assert response.status_code == 422
    assert response.json()["status"] == "error"

def test_fastapi_dangerous_code():
    payload = {
        "language": "python",
        "code": "os.system('rm -rf /')"
    }
    response = client.post("/analyze", json=payload)
    assert response.status_code == 422
    assert "Dangerous code patterns detected" in response.text
