"""
Main pipeline orchestrator for county jail roster scraping.
"""
import logging
from datetime import datetime
from typing import Dict, List, Optional
import yaml

from scraper import CountyJailScraper
from normalizer import BookingNormalizer
from address_validator import AddressValidator
from confidence_scorer import ConfidenceScorer
from exporter import DataExporter

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class JailRosterPipeline:
    """Main pipeline for scraping, normalizing, and exporting jail roster data."""
    
    def __init__(self, config_path: Optional[str] = None, config: Optional[Dict] = None):
        """
        Initialize pipeline with configuration.
        
        Args:
            config_path: Path to YAML configuration file
            config: Configuration dictionary (takes precedence over config_path)
        """
        if config:
            self.config = config
        elif config_path:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._default_config()
        
        # Initialize components
        self.scraper = CountyJailScraper(self.config.get('scraper', {}))
        self.normalizer = BookingNormalizer(
            self.config.get('normalizer', {}).get('field_mappings')
        )
        self.address_validator = AddressValidator()
        self.confidence_scorer = ConfidenceScorer(
            self.config.get('scorer', {}).get('weights')
        )
        
        # Initialize exporter
        db_url = self.config.get('database', {}).get('url')
        table_name = self.config.get('database', {}).get('table_name', 'jail_rosters')
        self.exporter = DataExporter(db_url, table_name)
        
        # Pipeline settings
        self.min_address_confidence = self.config.get('pipeline', {}).get('min_address_confidence', 0.5)
        self.filter_residential_only = self.config.get('pipeline', {}).get('filter_residential_only', False)
    
    def _default_config(self) -> Dict:
        """Return default configuration."""
        return {
            'scraper': {
                'base_url': '',
                'roster_url': ''
            },
            'normalizer': {
                'field_mappings': {}
            },
            'scorer': {
                'weights': {
                    'address_confidence': 0.25,
                    'name_completeness': 0.20,
                    'date_completeness': 0.15,
                    'demographic_completeness': 0.15,
                    'contact_completeness': 0.10,
                    'charge_completeness': 0.15
                }
            },
            'database': {
                'url': 'sqlite:///jail_data.db',
                'table_name': 'jail_rosters'
            },
            'pipeline': {
                'min_address_confidence': 0.5,
                'filter_residential_only': False
            }
        }
    
    def run(self, output_csv: Optional[str] = None) -> List[Dict]:
        """
        Execute the full pipeline.
        
        Args:
            output_csv: Optional path for CSV output (default: timestamped filename)
        
        Returns:
            List of processed and ranked booking records
        """
        logger.info("Starting jail roster pipeline")
        
        # Step 1: Scrape data
        logger.info("Step 1: Scraping jail roster data")
        try:
            raw_records = self.scraper.scrape()
            logger.info(f"Scraped {len(raw_records)} raw records")
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            return []
        
        if not raw_records:
            logger.warning("No records scraped")
            return []
        
        # Step 2: Normalize data
        logger.info("Step 2: Normalizing booking records")
        normalized_records = self.normalizer.normalize_batch(raw_records)
        logger.info(f"Normalized {len(normalized_records)} records")
        
        # Step 3: Validate addresses
        logger.info("Step 3: Validating addresses")
        validated_records = self.address_validator.validate_batch(
            normalized_records,
            self.min_address_confidence
        )
        logger.info(f"Validated {len(validated_records)} records")
        
        # Step 4: Filter residential addresses (if configured)
        if self.filter_residential_only:
            logger.info("Step 4: Filtering for residential addresses only")
            validated_records = self.address_validator.filter_residential(
                validated_records,
                self.min_address_confidence
            )
            logger.info(f"Filtered to {len(validated_records)} residential records")
        
        # Step 5: Calculate confidence scores
        logger.info("Step 5: Calculating confidence scores")
        scored_records = self.confidence_scorer.score_batch(validated_records)
        
        # Step 6: Rank records
        logger.info("Step 6: Ranking records by confidence")
        ranked_records = self.confidence_scorer.rank_records(scored_records)
        logger.info(f"Ranked {len(ranked_records)} records")
        
        # Step 7: Export data
        logger.info("Step 7: Exporting data")
        if not output_csv:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_csv = f"jail_rosters_{timestamp}.csv"
        
        self.exporter.export(
            ranked_records,
            csv_path=output_csv,
            ranked=True,
            db_append=True
        )
        
        logger.info("Pipeline completed successfully")
        
        # Log summary statistics
        if ranked_records:
            avg_confidence = sum(r.get('overall_confidence', 0) for r in ranked_records) / len(ranked_records)
            residential_count = sum(1 for r in ranked_records if r.get('is_residential', False))
            logger.info(f"Summary: {len(ranked_records)} records, "
                       f"avg confidence: {avg_confidence:.3f}, "
                       f"residential: {residential_count}")
        
        return ranked_records


def main():
    """Main entry point for command-line execution."""
    import argparse
    
    parser = argparse.ArgumentParser(description='County Jail Roster Scraping Pipeline')
    parser.add_argument('--config', type=str, help='Path to configuration YAML file')
    parser.add_argument('--output', type=str, help='Output CSV file path')
    args = parser.parse_args()
    
    pipeline = JailRosterPipeline(config_path=args.config)
    pipeline.run(output_csv=args.output)


if __name__ == '__main__':
    main()



