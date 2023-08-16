"""
Confidence scoring system for data quality assessment.
"""
from typing import Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConfidenceScorer:
    """Calculates overall confidence scores for booking records."""
    
    def __init__(self, weights: Dict[str, float] = None):
        """
        Initialize scorer with optional field weights.
        
        Args:
            weights: Dict mapping field names to weight values (default: equal weights)
        """
        self.weights = weights or {
            'address_confidence': 0.25,
            'name_completeness': 0.20,
            'date_completeness': 0.15,
            'demographic_completeness': 0.15,
            'contact_completeness': 0.10,
            'charge_completeness': 0.15
        }
    
    def calculate_name_completeness(self, record: Dict) -> float:
        """Calculate completeness score for name fields."""
        first = record.get('first_name')
        last = record.get('last_name')
        
        if first and last:
            return 1.0
        elif first or last:
            return 0.5
        else:
            return 0.0
    
    def calculate_date_completeness(self, record: Dict) -> float:
        """Calculate completeness score for date fields."""
        dob = record.get('date_of_birth')
        booking_date = record.get('booking_date')
        
        if dob and booking_date:
            return 1.0
        elif dob or booking_date:
            return 0.5
        else:
            return 0.0
    
    def calculate_demographic_completeness(self, record: Dict) -> float:
        """Calculate completeness score for demographic fields."""
        fields = ['gender', 'race', 'age']
        present = sum(1 for f in fields if record.get(f))
        return present / len(fields)
    
    def calculate_contact_completeness(self, record: Dict) -> float:
        """Calculate completeness score for contact fields."""
        address = record.get('address')
        phone = record.get('phone')
        
        if address and phone:
            return 1.0
        elif address or phone:
            return 0.5
        else:
            return 0.0
    
    def calculate_charge_completeness(self, record: Dict) -> float:
        """Calculate completeness score for charge information."""
        charges = record.get('charges')
        if charges:
            return 1.0
        else:
            return 0.0
    
    def calculate_overall_confidence(self, record: Dict) -> float:
        """
        Calculate overall confidence score for a booking record.
        
        Returns:
            Float between 0.0 and 1.0
        """
        scores = {
            'address_confidence': record.get('address_confidence', 0.0),
            'name_completeness': self.calculate_name_completeness(record),
            'date_completeness': self.calculate_date_completeness(record),
            'demographic_completeness': self.calculate_demographic_completeness(record),
            'contact_completeness': self.calculate_contact_completeness(record),
            'charge_completeness': self.calculate_charge_completeness(record)
        }
        
        # Calculate weighted sum
        total_weight = sum(self.weights.values())
        weighted_score = sum(
            scores[field] * self.weights.get(field, 0.0)
            for field in scores.keys()
        )
        
        # Normalize by total weight
        if total_weight > 0:
            confidence = weighted_score / total_weight
        else:
            confidence = sum(scores.values()) / len(scores)
        
        return round(confidence, 3)
    
    def score_record(self, record: Dict) -> Dict:
        """
        Add confidence scores to a booking record.
        
        Args:
            record: Booking record dictionary
        
        Returns:
            Record with confidence scores added
        """
        record['name_completeness'] = self.calculate_name_completeness(record)
        record['date_completeness'] = self.calculate_date_completeness(record)
        record['demographic_completeness'] = self.calculate_demographic_completeness(record)
        record['contact_completeness'] = self.calculate_contact_completeness(record)
        record['charge_completeness'] = self.calculate_charge_completeness(record)
        record['overall_confidence'] = self.calculate_overall_confidence(record)
        
        return record
    
    def score_batch(self, records: List[Dict]) -> List[Dict]:
        """Score a batch of booking records."""
        return [self.score_record(record) for record in records]
    
    def rank_records(self, records: List[Dict], reverse: bool = True) -> List[Dict]:
        """
        Rank records by overall confidence score.
        
        Args:
            records: List of booking records
            reverse: If True, sort descending (highest confidence first)
        
        Returns:
            Sorted list of records
        """
        scored = self.score_batch(records)
        return sorted(scored, key=lambda x: x.get('overall_confidence', 0.0), reverse=reverse)



