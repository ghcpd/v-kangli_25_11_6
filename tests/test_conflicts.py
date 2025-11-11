"""
Tests for conflict detection and visualization
"""
import pytest
import time
from app import detect_conflicts, recent_edits

def test_conflict_detection():
    """Test that conflicts are detected when users edit nearby lines"""
    doc_id = 'test_doc_conflict'
    recent_edits[doc_id] = []
    
    current_time = time.time()
    
    # First user edits line 5
    user1_id = 'user1'
    conflicts1 = detect_conflicts(doc_id, 5, user1_id, current_time)
    assert len(conflicts1) == 0  # No conflicts yet
    
    # Second user edits line 6 (nearby, within time window)
    user2_id = 'user2'
    time.sleep(0.1)  # Small delay
    conflicts2 = detect_conflicts(doc_id, 6, user2_id, current_time + 0.1)
    # Should detect conflict with user1's edit
    assert len(conflicts2) > 0
    
    # Third user edits line 10 (far away)
    user3_id = 'user3'
    time.sleep(0.1)
    conflicts3 = detect_conflicts(doc_id, 10, user3_id, current_time + 0.2)
    # Should not conflict with previous edits (too far)
    assert len(conflicts3) == 0

def test_conflict_time_window():
    """Test that conflicts are only detected within time window"""
    doc_id = 'test_doc_time'
    recent_edits[doc_id] = []
    
    current_time = time.time()
    
    # First edit
    user1_id = 'user1'
    detect_conflicts(doc_id, 5, user1_id, current_time)
    
    # Second edit after conflict window (2 seconds)
    user2_id = 'user2'
    conflicts = detect_conflicts(doc_id, 6, user2_id, current_time + 3.0)
    # Should not detect conflict (too much time passed)
    assert len(conflicts) == 0

def test_conflict_line_range():
    """Test that conflicts are only detected within line range"""
    doc_id = 'test_doc_range'
    recent_edits[doc_id] = []
    
    current_time = time.time()
    
    # First edit at line 5
    user1_id = 'user1'
    detect_conflicts(doc_id, 5, user1_id, current_time)
    
    # Second edit at line 10 (outside range of 2 lines)
    user2_id = 'user2'
    time.sleep(0.1)
    conflicts = detect_conflicts(doc_id, 10, user2_id, current_time + 0.1)
    # Should not detect conflict (too far in lines)
    assert len(conflicts) == 0

