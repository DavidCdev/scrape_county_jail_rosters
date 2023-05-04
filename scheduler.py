"""
Daily scheduling automation for the jail roster pipeline.
"""
import schedule
import time
import logging
from datetime import datetime
from pipeline import JailRosterPipeline

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_daily_pipeline(config_path: str = None):
    """Execute the pipeline and log results."""
    logger.info("=" * 60)
    logger.info(f"Starting scheduled pipeline run at {datetime.now()}")
    logger.info("=" * 60)
    
    try:
        pipeline = JailRosterPipeline(config_path=config_path)
        records = pipeline.run()
        
        logger.info(f"Scheduled run completed successfully: {len(records)} records processed")
        return True
    except Exception as e:
        logger.error(f"Scheduled run failed: {e}", exc_info=True)
        return False


def setup_daily_schedule(time_str: str = "02:00", config_path: str = None):
    """
    Set up daily scheduled runs.
    
    Args:
        time_str: Time to run daily (format: "HH:MM", default: "02:00")
        config_path: Path to configuration file
    """
    logger.info(f"Scheduling daily pipeline runs at {time_str}")
    schedule.every().day.at(time_str).do(run_daily_pipeline, config_path=config_path)
    
    logger.info("Scheduler started. Press Ctrl+C to stop.")
    
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute


def main():
    """Main entry point for scheduler."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Daily Jail Roster Pipeline Scheduler')
    parser.add_argument('--config', type=str, help='Path to configuration YAML file')
    parser.add_argument('--time', type=str, default='02:00', 
                       help='Daily run time (format: HH:MM, default: 02:00)')
    args = parser.parse_args()
    
    try:
        setup_daily_schedule(args.time, args.config)
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")


if __name__ == '__main__':
    main()
