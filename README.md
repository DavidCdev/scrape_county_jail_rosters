# County Jail Roster Scraping Pipeline

A comprehensive Python pipeline for scraping, normalizing, validating, and exporting county jail/court roster data with automated daily scheduling and confidence-based ranking.

## Overview

This pipeline automates the collection and processing of county jail roster data, handling ASP.NET session management, data normalization, address validation, and quality scoring. It produces ranked outputs with confidence scores to both CSV files and a database, and can be scheduled to run daily.

## Features

- **ASP.NET Session Handling**: Automatically manages ViewState, EventValidation, and session tokens for ASP.NET-based county websites
- **Data Normalization**: Standardizes booking records from various sources into a consistent format
- **Address Validation**: Identifies and filters residential addresses, removing PO boxes, commercial addresses, and invalid entries
- **Confidence Scoring**: Calculates quality scores for each record based on data completeness and address validity
- **Ranked Output**: Produces sorted results with confidence scores for easy prioritization
- **Dual Export**: Exports to both CSV files and SQL database (SQLite or PostgreSQL)
- **Daily Automation**: Built-in scheduler for automated daily runs

## Installation

1. **Clone or download this repository**

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the pipeline**:
   - Copy `config.example.yaml` to `config.yaml`
   - Customize the configuration for your county's website and data structure

## Project Structure

```
scrape_county_jail_rosters/
├── scraper.py              # Web scraper with ASP.NET session handling
├── normalizer.py           # Data normalization module
├── address_validator.py    # Address validation and filtering
├── confidence_scorer.py    # Confidence scoring system
├── exporter.py             # CSV and database export functionality
├── pipeline.py             # Main pipeline orchestrator
├── scheduler.py            # Daily scheduling automation
├── config.example.yaml     # Example configuration file
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Configuration

Create a `config.yaml` file based on `config.example.yaml`. Key configuration sections:

### Scraper Configuration
- `base_url`: Base URL of the county website
- `roster_url`: Full URL to the jail roster page

### Normalizer Configuration
- `field_mappings`: Map source field names to standard field names
  - Example: `"Inmate Name": "name"` maps the source field "Inmate Name" to the standard "name" field

### Scorer Configuration
- `weights`: Adjust confidence scoring weights (should sum to ~1.0)
  - `address_confidence`: Weight for address validation (default: 0.25)
  - `name_completeness`: Weight for name field completeness (default: 0.20)
  - `date_completeness`: Weight for date field completeness (default: 0.15)
  - `demographic_completeness`: Weight for demographic data (default: 0.15)
  - `contact_completeness`: Weight for contact information (default: 0.10)
  - `charge_completeness`: Weight for charge information (default: 0.15)

### Database Configuration
- `url`: SQLAlchemy database URL
  - SQLite: `sqlite:///jail_data.db`
  - PostgreSQL: `postgresql://user:password@localhost/jail_data`
- `table_name`: Name of the database table (default: `jail_rosters`)

### Pipeline Configuration
- `min_address_confidence`: Minimum confidence threshold for residential addresses (0.0-1.0, default: 0.5)
- `filter_residential_only`: If `true`, only export records with residential addresses

## Usage

### Manual Execution

Run the pipeline once:

```bash
python pipeline.py --config config.yaml --output output.csv
```

### Daily Scheduling

Set up automated daily runs:

```bash
python scheduler.py --config config.yaml --time 02:00
```

This will run the pipeline daily at 2:00 AM. Adjust the `--time` parameter as needed (format: `HH:MM`).

### Windows Task Scheduler (Alternative)

For Windows, you can also use Task Scheduler:

1. Open Task Scheduler
2. Create a new task
3. Set trigger to "Daily" at your desired time
4. Set action to run: `python C:\path\to\scheduler.py --config config.yaml`

## Data Sources

The pipeline is designed to work with county jail/court roster websites. Common data sources include:

- County sheriff's office websites
- County jail inmate lookup systems
- Court case management systems
- Public records portals

### Customizing for Your County

The `scraper.py` module includes a template scraper. You'll need to customize the `scrape_roster()` method in `CountyJailScraper` class to match your county's website structure:

1. **Identify the HTML structure**: Inspect the roster page to find table structures, div layouts, or other data containers
2. **Update parsing logic**: Modify the scraping code to extract data from the specific HTML elements
3. **Handle pagination**: If the roster spans multiple pages, add pagination logic
4. **Test session handling**: Verify that ASP.NET tokens are properly maintained across requests

Example customization:

```python
def scrape_roster(self, roster_url: str, search_params: Optional[Dict] = None) -> List[Dict]:
    # Get initial page
    soup = self.get_initial_page(roster_url)
    
    # Customize based on your county's HTML structure
    # Example: Find specific table with class "inmate-table"
    table = soup.find('table', class_='inmate-table')
    # ... extract rows and data ...
```

## Data Normalization

The pipeline normalizes booking records to a standard format with the following fields:

- `booking_id`: Unique booking identifier
- `last_name`, `first_name`, `middle_name`: Person name components
- `date_of_birth`: Date of birth (ISO format)
- `age`: Calculated age
- `gender`: Gender code
- `race`: Race/ethnicity
- `booking_date`: Date of booking (ISO format)
- `release_date`: Date of release (ISO format)
- `charges`: Charge descriptions
- `address`, `city`, `state`, `zip_code`: Address components
- `phone`: Phone number (normalized format)
- `scraped_at`: Timestamp of data collection

### Field Mappings

Use the `field_mappings` in `config.yaml` to map source field names to standard names. For example:

```yaml
normalizer:
  field_mappings:
    "Inmate Name": "name"
    "DOB": "date_of_birth"
    "Booked": "booking_date"
    "Address": "address"
```

## Address Validation

The address validator filters out:

- **PO Boxes**: Post office box addresses
- **Commercial Addresses**: Business, office, warehouse, and retail locations
- **Invalid Addresses**: Placeholder addresses, "unknown", "homeless", etc.
- **Jail Addresses**: Correctional facility addresses

### Confidence Scoring

Each address receives a confidence score (0.0-1.0) based on:

- Presence of street number
- Residential indicators (street, avenue, road, etc.)
- Absence of commercial keywords
- Absence of invalid patterns

Records with confidence scores below the `min_address_confidence` threshold are flagged as non-residential.

## Matching Rules

### Residential Address Identification

An address is considered residential if:

1. Confidence score ≥ `min_address_confidence` (default: 0.5)
2. Not flagged as invalid
3. Not a PO Box (or has high confidence despite being PO Box)
4. Not a commercial address
5. Not a jail/prison address

### Confidence Score Calculation

Overall confidence is calculated as a weighted sum of:

- **Address Confidence** (25%): Quality of address validation
- **Name Completeness** (20%): Presence of first and last name
- **Date Completeness** (15%): Presence of DOB and booking date
- **Demographic Completeness** (15%): Presence of gender, race, age
- **Contact Completeness** (10%): Presence of address and phone
- **Charge Completeness** (15%): Presence of charge information

Weights can be adjusted in `config.yaml`.

## Output Format

### CSV Output

The pipeline generates timestamped CSV files (e.g., `jail_rosters_20240101_020000.csv`) with:

- All normalized fields
- Confidence scores (`address_confidence`, `overall_confidence`)
- Validation flags (`is_residential`, `is_po_box`, `is_commercial`, etc.)
- Completeness scores for each category
- Records sorted by `overall_confidence` (highest first)

### Database Output

Records are exported to a database table with the same structure. The table includes:

- All CSV fields
- `id`: Auto-incrementing primary key
- `exported_at`: Timestamp of export

### Ranking

Records are automatically ranked by `overall_confidence` in descending order, with highest-quality records first.

## Daily Automation

The scheduler runs the pipeline daily at a specified time. Each run:

1. Scrapes current roster data
2. Normalizes and validates records
3. Calculates confidence scores
4. Ranks records
5. Exports to CSV (with timestamp) and database (appended)

### Logging

All operations are logged with timestamps. Check logs for:

- Scraping progress and errors
- Normalization statistics
- Address validation results
- Export confirmations
- Summary statistics (record count, average confidence, etc.)

## Troubleshooting

### ASP.NET Session Issues

If you encounter session/token errors:

1. Verify the scraper is extracting ViewState and EventValidation tokens
2. Check that tokens are included in POST requests
3. Ensure cookies are being maintained across requests
4. Review the website's session timeout settings

### Address Validation Too Strict/Lenient

Adjust `min_address_confidence` in `config.yaml`:

- Lower value (e.g., 0.3): More addresses accepted, including some questionable ones
- Higher value (e.g., 0.7): Stricter filtering, only high-confidence residential addresses

### Database Connection Errors

- Verify database URL format
- Check database permissions
- Ensure database server is running (for PostgreSQL)
- For SQLite, ensure write permissions in the directory

### Scraping Failures

- Verify website structure hasn't changed
- Check for rate limiting or IP blocking
- Review HTML structure changes
- Update field mappings if source field names changed

## Dependencies

- `requests`: HTTP library for web scraping
- `beautifulsoup4`: HTML parsing
- `lxml`: Fast XML/HTML parser
- `pandas`: Data manipulation and CSV export
- `sqlalchemy`: Database abstraction layer
- `schedule`: Task scheduling
- `python-dateutil`: Date parsing utilities
- `usaddress`: Address parsing (optional, for advanced parsing)
- `pyyaml`: Configuration file parsing

## License

This project is provided as-is for public records research and data collection purposes. Ensure compliance with:

- Website terms of service
- Local and federal data privacy laws
- Rate limiting and respectful scraping practices

## Support

For issues or questions:

1. Review the configuration file
2. Check log output for error messages
3. Verify website structure matches scraper expectations
4. Test individual components (scraper, normalizer, validator) separately

## Workflow Summary

```
1. Scrape → County website (ASP.NET session handling)
2. Normalize → Standard field format
3. Validate → Address filtering (residential only)
4. Score → Confidence calculation
5. Rank → Sort by confidence
6. Export → CSV + Database
7. Schedule → Daily automation
```

## Example Output

```csv
booking_id,first_name,last_name,date_of_birth,age,address,city,state,zip_code,address_confidence,is_residential,overall_confidence
12345,John,Smith,1980-05-15,43,123 Main St,Springfield,IL,62701,0.85,1,0.92
12346,Jane,Doe,1990-08-22,33,456 Oak Ave,Springfield,IL,62702,0.75,1,0.88
...
```

Records are sorted by `overall_confidence` with highest scores first.
