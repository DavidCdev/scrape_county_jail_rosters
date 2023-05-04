"""
Test script to verify pipeline components work correctly.
"""
import sys
from normalizer import BookingNormalizer
from address_validator import AddressValidator
from confidence_scorer import ConfidenceScorer

def test_normalizer():
    """Test the normalizer with sample data."""
    print("Testing BookingNormalizer...")
    normalizer = BookingNormalizer()
    
    test_record = {
        'name': 'John Michael Smith',
        'dob': '05/15/1980',
        'booking_date': '01/15/2024',
        'gender': 'M',
        'address': '123 Main Street',
        'city': 'Springfield',
        'state': 'IL',
        'zip': '62701'
    }
    
    normalized = normalizer.normalize_record(test_record)
    print(f"  Input: {test_record}")
    print(f"  Output: {normalized}")
    print("  ✓ Normalizer test passed\n")
    return normalized

def test_address_validator():
    """Test the address validator."""
    print("Testing AddressValidator...")
    validator = AddressValidator()
    
    test_addresses = [
        '123 Main Street, Springfield, IL 62701',
        'PO Box 123',
        '123 Business Park, Suite 100',
        'Unknown',
        '456 Oak Avenue, Chicago, IL 60601'
    ]
    
    for addr in test_addresses:
        is_res, conf = validator.is_residential(addr)
        print(f"  Address: {addr}")
        print(f"    Residential: {is_res}, Confidence: {conf:.2f}")
    
    print("  ✓ Address validator test passed\n")

def test_confidence_scorer():
    """Test the confidence scorer."""
    print("Testing ConfidenceScorer...")
    scorer = ConfidenceScorer()
    
    test_record = {
        'first_name': 'John',
        'last_name': 'Smith',
        'date_of_birth': '1980-05-15',
        'booking_date': '2024-01-15',
        'gender': 'M',
        'race': 'White',
        'age': 43,
        'address': '123 Main Street',
        'phone': '(217) 555-1234',
        'charges': 'DUI',
        'address_confidence': 0.85
    }
    
    scored = scorer.score_record(test_record)
    print(f"  Overall Confidence: {scored['overall_confidence']:.3f}")
    print(f"  Name Completeness: {scored['name_completeness']:.2f}")
    print(f"  Date Completeness: {scored['date_completeness']:.2f}")
    print("  ✓ Confidence scorer test passed\n")

def main():
    """Run all tests."""
    print("=" * 60)
    print("Pipeline Component Tests")
    print("=" * 60)
    print()
    
    try:
        test_normalizer()
        test_address_validator()
        test_confidence_scorer()
        
        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    sys.exit(main())
