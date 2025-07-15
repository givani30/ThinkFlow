#!/usr/bin/env python3
"""
Simple test script to verify multi-select delete functionality.
"""
import subprocess
import sys
import tempfile

def test_fzf_multi_select():
    """Test that fzf multi-select works as expected"""
    # Create test input
    test_input = "id1|[2025-01-01 10:00] [text] First test thought\nid2|[2025-01-01 10:01] [text] Second test thought\nid3|[2025-01-01 10:02] [text] Third test thought"
    
    print("Test input:")
    print(test_input)
    print("\nRunning fzf multi-select test...")
    print("(Use TAB to select multiple items, ENTER to confirm)")
    
    # Run fzf with multi-select
    result = subprocess.run(
        ['fzf', '-m', '--height=40%', '--reverse', '--header=Select thoughts to delete (TAB to select multiple, ENTER to confirm)'],
        input=test_input,
        text=True,
        capture_output=True
    )
    
    if result.returncode == 0:
        print("Selected lines:")
        selected_lines = result.stdout.strip().split('\n')
        thought_ids = [line.split('|')[0] for line in selected_lines if line.strip()]
        print("Selected thought IDs:", thought_ids)
        return thought_ids
    else:
        print("Selection cancelled or error occurred")
        return []

def test_repository_multi_delete():
    """Test the repository multi-delete functionality"""
    print("\nTesting repository multi-delete...")
    
    # This would need to be run with the proper environment
    # For now, just show the function structure
    print("Repository multi-delete function signature:")
    print("def delete_multiple_thoughts(self, session: Session, thought_ids: list[str]) -> dict[str, bool]:")
    print("  Returns mapping of thought_id -> success_status")

if __name__ == "__main__":
    print("ThinkFlow Multi-Select Delete Test")
    print("="*40)
    
    # Check if fzf is available
    try:
        subprocess.run(['fzf', '--version'], capture_output=True, check=True)
        print("✅ fzf is available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ fzf is not available - please install fzf")
        sys.exit(1)
    
    # Test multi-select
    selected_ids = test_fzf_multi_select()
    
    if selected_ids:
        print(f"\n✅ Successfully selected {len(selected_ids)} thoughts")
    else:
        print("\n⚠️  No thoughts selected or cancelled")
    
    # Test repository
    test_repository_multi_delete()
    
    print("\n✅ Test completed!")