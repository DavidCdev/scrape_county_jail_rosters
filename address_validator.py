"""
Address validation module to identify and filter residential addresses.
"""
import re
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AddressValidator:
    """Validates and filters addresses to identify residential addresses."""
    
    # Commercial/business indicators
    COMMERCIAL_KEYWORDS = [
        'business', 'office', 'suite', 'ste', 'inc', 'llc', 'corp', 'corporation',
        'company', 'co', 'ltd', 'limited', 'warehouse', 'store', 'shop', 'mall',
        'plaza', 'center', 'centre', 'building', 'bldg', 'complex', 'facility',
        'industrial', 'commercial', 'retail', 'restaurant', 'hotel', 'motel',
        'apartment', 'apt', 'apartments', 'condo', 'condominium', 'unit', 'units'
    ]
    
    # PO Box patterns
    PO_BOX_PATTERNS = [
        r'p\.?\s*o\.?\s*box',
        r'pobox',
        r'post\s*office\s*box',
        r'po\s*box',
        r'post\s*box'
    ]
    
    # Invalid/bad address patterns
    INVALID_PATTERNS = [
        r'^unknown$',
        r'^n/a$',
        r'^none$',
        r'^homeless$',
        r'^no\s*address$',
        r'^address\s*unknown$',
        r'^\s*$',  # Empty or whitespace only
        r'^test\s*address',
        r'^example',
        r'^xxx',
        r'^123\s*main\s*st',  # Common placeholder
    ]
    
    # Jail/prison addresses
    JAIL_PATTERNS = [
        r'jail',
        r'prison',
        r'correctional',
        r'detention',
        r'county\s*jail',
        r'county\s*prison'
    ]
    
    def __init__(self):
        """Initialize address validator with compiled regex patterns."""
        self.po_box_regex = re.compile('|'.join(self.PO_BOX_PATTERNS), re.IGNORECASE)
        self.invalid_regex = re.compile('|'.join(self.INVALID_PATTERNS), re.IGNORECASE)
        self.jail_regex = re.compile('|'.join(self.JAIL_PATTERNS), re.IGNORECASE)
    
    def is_po_box(self, address: str) -> bool:
        """Check if address is a PO Box."""
        if not address:
            return False
        return bool(self.po_box_regex.search(address))
    
    def is_commercial(self, address: str) -> bool:
        """Check if address appears to be commercial."""
        if not address:
            return False
        
        address_lower = address.lower()
        
        # Check for commercial keywords
        for keyword in self.COMMERCIAL_KEYWORDS:
            if keyword in address_lower:
                # Some exceptions for residential use
                if keyword in ['apartment', 'apt', 'apartments', 'condo', 'condominium']:
                    # These can be residential, but check context
                    if any(commercial in address_lower for commercial in ['business', 'office', 'commercial']):
                        return True
                else:
                    return True
        
        return False
    
    def is_invalid(self, address: str) -> bool:
        """Check if address is invalid or placeholder."""
        if not address:
            return True
        return bool(self.invalid_regex.search(address.strip()))
    
    def is_jail_address(self, address: str) -> bool:
        """Check if address is a jail/prison address."""
        if not address:
            return False
        return bool(self.jail_regex.search(address))
    
    def has_street_number(self, address: str) -> bool:
        """Check if address has a street number (indicator of valid address)."""
        if not address:
            return False
        
        # Look for number at start of address
        match = re.match(r'^\d+', address.strip())
        return bool(match)
    
    def calculate_confidence(self, address: str) -> float:
        """
        Calculate confidence score for address being a valid residential address.
        
        Returns:
            Float between 0.0 and 1.0, where 1.0 is highest confidence
        """
        if not address or not address.strip():
            return 0.0
        
        address = address.strip()
        confidence = 1.0
        
        # Penalties for invalid patterns
        if self.is_invalid(address):
            return 0.0
        
        if self.is_po_box(address):
            confidence -= 0.5  # PO Boxes are less reliable for residential
        
        if self.is_commercial(address):
            confidence -= 0.6  # Commercial addresses are not residential
        
        if self.is_jail_address(address):
            return 0.0  # Jail addresses are definitely not residential
        
        # Bonuses for valid patterns
        if self.has_street_number(address):
            confidence += 0.1
        
        # Check for common residential indicators
        residential_indicators = ['street', 'st', 'avenue', 'ave', 'road', 'rd', 
                                'drive', 'dr', 'lane', 'ln', 'court', 'ct', 'circle', 'cir']
        address_lower = address.lower()
        if any(indicator in address_lower for indicator in residential_indicators):
            confidence += 0.1
        
        # Ensure confidence is between 0 and 1
        confidence = max(0.0, min(1.0, confidence))
        
        return confidence
    
    def is_residential(self, address: str, min_confidence: float = 0.5) -> Tuple[bool, float]:
        """
        Determine if address is likely residential.
        
        Args:
            address: Address string to validate
            min_confidence: Minimum confidence threshold (default 0.5)
        
        Returns:
            Tuple of (is_residential: bool, confidence: float)
        """
        confidence = self.calculate_confidence(address)
        is_residential = confidence >= min_confidence and not self.is_invalid(address)
        
        return is_residential, confidence
    
    def validate_record(self, record: Dict, min_confidence: float = 0.5) -> Dict:
        """
        Validate address in a booking record and add confidence score.
        
        Args:
            record: Booking record dictionary
            min_confidence: Minimum confidence threshold
        
        Returns:
            Record with added validation fields
        """
        address = record.get('address', '')
        is_residential, confidence = self.is_residential(address, min_confidence)
        
        record['address_confidence'] = confidence
        record['is_residential'] = is_residential
        record['address_validated'] = True
        
        # Add validation flags
        record['is_po_box'] = self.is_po_box(address)
        record['is_commercial'] = self.is_commercial(address)
        record['is_invalid'] = self.is_invalid(address)
        record['is_jail_address'] = self.is_jail_address(address)
        
        return record
    
    def filter_residential(self, records: List[Dict], min_confidence: float = 0.5) -> List[Dict]:
        """
        Filter records to only include those with residential addresses.
        
        Args:
            records: List of booking records
            min_confidence: Minimum confidence threshold
        
        Returns:
            Filtered list of records with residential addresses
        """
        validated_records = [self.validate_record(record, min_confidence) for record in records]
        return [r for r in validated_records if r.get('is_residential', False)]
    
    def validate_batch(self, records: List[Dict], min_confidence: float = 0.5) -> List[Dict]:
        """
        Validate addresses for a batch of records.
        
        Args:
            records: List of booking records
            min_confidence: Minimum confidence threshold
        
        Returns:
            List of records with validation fields added
        """
        return [self.validate_record(record, min_confidence) for record in records]
