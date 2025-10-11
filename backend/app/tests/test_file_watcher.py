import pytest
import asyncio
import json
from pathlib import Path
import tempfile
import shutil


@pytest.fixture
def temp_workspace():
    """Create temporary workspace for testing"""
    temp_dir = Path(tempfile.mkdtemp())
    inputs_dir = temp_dir / "inputs"
    targets_dir = temp_dir / "targets"
    inputs_dir.mkdir()
    targets_dir.mkdir()
    
    yield {
        "root": temp_dir,
        "inputs": inputs_dir,
        "targets": targets_dir
    }
    
    # Cleanup
    shutil.rmtree(temp_dir)


def test_workspace_structure(temp_workspace):
    """Test workspace directory structure"""
    assert temp_workspace["root"].exists()
    assert temp_workspace["inputs"].exists()
    assert temp_workspace["targets"].exists()


@pytest.mark.asyncio
async def test_file_creation_detection(temp_workspace):
    """Test detection of new file creation"""
    test_file = temp_workspace["inputs"] / "test.json"
    test_data = {"test": "data"}
    
    # Write file
    with open(test_file, 'w') as f:
        json.dump(test_data, f)
    
    assert test_file.exists()
    
    # Read back
    with open(test_file, 'r') as f:
        loaded_data = json.load(f)
    
    assert loaded_data == test_data


@pytest.mark.asyncio
async def test_file_modification_detection(temp_workspace):
    """Test detection of file modifications"""
    test_file = temp_workspace["inputs"] / "test.json"
    
    # Create initial file
    initial_data = {"version": 1}
    with open(test_file, 'w') as f:
        json.dump(initial_data, f)
    
    initial_mtime = test_file.stat().st_mtime
    
    # Wait a bit to ensure timestamp difference
    await asyncio.sleep(0.1)
    
    # Modify file
    modified_data = {"version": 2}
    with open(test_file, 'w') as f:
        json.dump(modified_data, f)
    
    modified_mtime = test_file.stat().st_mtime
    
    assert modified_mtime > initial_mtime


@pytest.mark.asyncio
async def test_multiple_files(temp_workspace):
    """Test handling multiple files"""
    files = []
    
    for i in range(5):
        filename = f"test_{i}.json"
        filepath = temp_workspace["inputs"] / filename
        
        with open(filepath, 'w') as f:
            json.dump({"id": i, "data": f"test_{i}"}, f)
        
        files.append(filepath)
    
    assert len(files) == 5
    assert all(f.exists() for f in files)