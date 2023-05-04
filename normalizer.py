"""
Data normalization module for booking records.
"""
import re
from typing import Dict, List, Optional
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BookingNormalizer:
    """Normalizes booking data from various sources into a standard format."""
    
    # Standard field mappings
    STANDARD_FIELDS = [
        'booking_id',
        'last_name',
        'first_name',
        'middle_name',
        'date_of_birth',
        'age',
        'gender',
        'race',
        'booking_date',
        'release_date',
        'charges',
        'address',
        'city',
        'state',
        'zip_code',
        'phone',
        'scraped_at'
    ]
    
    def __init__(self, field_mappings: Optional[Dict[str, str]] = None):
        """
        Initialize normalizer with optional field mappings.
        
        Args:
            field_mappings: Dict mapping source field names to standard field names
        """
        self.field_mappings = field_mappings or {}
    
    def normalize_name(self, name: str) -> Dict[str, Optional[str]]:
        """Parse and normalize person name."""
        if not name or not isinstance(name, str):
            return {'first_name': None, 'middle_name': None, 'last_name': None}
        
        name = name.strip()
        parts = re.split(r'\s+', name)
        
        if len(parts) == 1:
            return {'first_name': parts[0], 'middle_name': None, 'last_name': None}
        elif len(parts) == 2:
            return {'first_name': parts[0], 'middle_name': None, 'last_name': parts[1]}
        else:
            return {
                'first_name': parts[0],
                'middle_name': ' '.join(parts[1:-1]) if len(parts) > 2 else None,
                'last_name': parts[-1]
            }
    
    def normalize_date(self, date_str: str) -> Optional[str]:
        """Normalize date string to ISO format."""
        if not date_str:
            return None
        
        # Common date formats
        date_formats = [
            '%m/%d/%Y',
            '%m-%d-%Y',
            '%Y-%m-%d',
            '%m/%d/%y',
            '%m-%d-%y',
            '%Y/%m/%d',
            '%B %d, %Y',
            '%b %d, %Y',
            '%d %B %Y',
            '%d %b %Y'
        ]
        
        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str.strip(), fmt)
                return dt.isoformat()
            except ValueError:
                continue
        
        logger.warning(f"Could not parse date: {date_str}")
        return None
    
    def normalize_phone(self, phone: str) -> Optional[str]:
        """Normalize phone number to standard format."""
        if not phone:
            return None
        
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        # Handle 10-digit numbers
        if len(digits) == 10:
            return f"({digits[0:3]}) {digits[3:6]}-{digits[6:10]}"
        # Handle 11-digit numbers (with country code)
        elif len(digits) == 11 and digits[0] == '1':
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:11]}"
        
        return phone.strip()
    
    def calculate_age(self, dob: str, booking_date: Optional[str] = None) -> Optional[int]:
        """Calculate age from date of birth."""
        if not dob:
            return None
        
        dob_dt = None
        if isinstance(dob, str):
            dob_dt = self._parse_date(dob)
        elif isinstance(dob, datetime):
            dob_dt = dob
        
        if not dob_dt:
            return None
        
        reference_date = datetime.now()
        if booking_date:
            ref_dt = self._parse_date(booking_date)
            if ref_dt:
                reference_date = ref_dt
        
        age = reference_date.year - dob_dt.year
        if (reference_date.month, reference_date.day) < (dob_dt.month, dob_dt.day):
            age -= 1
        
        return age
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime object."""
        if isinstance(date_str, datetime):
            return date_str
        
        date_formats = [
            '%m/%d/%Y', '%m-%d-%Y', '%Y-%m-%d',
            '%m/%d/%y', '%m-%d-%y', '%Y/%m/%d',
            '%B %d, %Y', '%b %d, %Y', '%d %B %Y', '%d %b %Y'
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        
        return None
    
    def normalize_record(self, record: Dict) -> Dict:
        """Normalize a single booking record to standard format."""
        normalized = {}
        
        # Apply field mappings
        mapped_record = {}
        for source_field, value in record.items():
            standard_field = self.field_mappings.get(source_field, source_field.lower().replace(' ', '_'))
            mapped_record[standard_field] = value
        
        # Normalize name
        name_fields = ['name', 'full_name', 'inmate_name', 'defendant_name']
        name_value = None
        for field in name_fields:
            if field in mapped_record:
                name_value = mapped_record[field]
                break
        
        if name_value:
            name_parts = self.normalize_name(name_value)
            normalized.update(name_parts)
        
        # Direct field mappings
        for field in ['first_name', 'last_name', 'middle_name']:
            if field in mapped_record:
                normalized[field] = mapped_record[field]
        
        # Normalize dates
        date_fields = ['date_of_birth', 'dob', 'birth_date', 'booking_date', 
                      'booked_date', 'release_date', 'released_date']
        for field in date_fields:
            if field in mapped_record:
                std_field = 'date_of_birth' if field in ['dob', 'birth_date'] else field
                std_field = 'booking_date' if field in ['booked_date'] else std_field
                std_field = 'release_date' if field in ['released_date'] else std_field
                normalized[std_field] = self.normalize_date(mapped_record[field])
        
        # Calculate age if DOB is available
        if 'date_of_birth' in normalized:
            normalized['age'] = self.calculate_age(
                normalized['date_of_birth'],
                normalized.get('booking_date')
            )
        
        # Normalize other fields
        if 'gender' in mapped_record or 'sex' in mapped_record:
            gender = mapped_record.get('gender') or mapped_record.get('sex')
            normalized['gender'] = gender.upper()[:1] if gender else None
        
        if 'phone' in mapped_record or 'phone_number' in mapped_record:
            phone = mapped_record.get('phone') or mapped_record.get('phone_number')
            normalized['phone'] = self.normalize_phone(phone)
        
        # Address fields
        address_fields = ['address', 'street_address', 'residence', 'home_address']
        for field in address_fields:
            if field in mapped_record:
                normalized['address'] = mapped_record[field]
                break
        
        # City, state, zip
        for field in ['city', 'state', 'zip', 'zip_code', 'postal_code']:
            if field in mapped_record:
                std_field = 'zip_code' if field in ['zip', 'postal_code'] else field
                normalized[std_field] = mapped_record[field]
        
        # Other fields
        for field in ['booking_id', 'inmate_id', 'charges', 'race', 'scraped_at']:
            if field in mapped_record:
                normalized[field] = mapped_record[field]
        
        # Ensure all standard fields exist
        for field in self.STANDARD_FIELDS:
            if field not in normalized:
                normalized[field] = None
        
        return normalized
    
    def normalize_batch(self, records: List[Dict]) -> List[Dict]:
        """Normalize a batch of booking records."""
        return [self.normalize_record(record) for record in records]
