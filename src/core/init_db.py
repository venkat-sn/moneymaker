"""
Database initialization script for PassiveFlow AI Trader.
Creates all tables and optionally seeds initial data.
"""

from datetime import datetime
from src.core.database import get_db_manager
from src.core.models import SystemState, LogLevel, SystemLog


def initialize_database(db_path: str = None, seed_data: bool = True):
    """
    Initialize the database with all tables and optional seed data.

    Args:
        db_path: Optional custom database path
        seed_data: If True, add initial system state data

    Returns:
        DatabaseManager: The initialized database manager
    """
    # Get database manager
    db_manager = get_db_manager(db_path)

    # Create all tables
    print(f"Creating database at: {db_manager.db_path}")
    db_manager.create_all_tables()
    print("✓ All tables created successfully")

    # Seed initial data
    if seed_data:
        print("Seeding initial data...")
        _seed_initial_data(db_manager)
        print("✓ Initial data seeded successfully")

    # Log database info
    size_mb = db_manager.get_db_size_mb()
    print(f"✓ Database initialized (Size: {size_mb:.2f} MB)")

    return db_manager


def _seed_initial_data(db_manager):
    """Seed initial system state and configuration data."""
    with db_manager.get_session() as session:
        # Check if already seeded
        existing_state = session.query(SystemState).first()
        if existing_state:
            print("  Database already contains data, skipping seed")
            return

        # Add initial system state values
        initial_states = [
            SystemState(
                key='last_scan_time',
                value='',
                last_updated=datetime.utcnow()
            ),
            SystemState(
                key='wallet_balance',
                value='0.00',
                last_updated=datetime.utcnow()
            ),
            SystemState(
                key='uptime_start',
                value=datetime.utcnow().isoformat(),
                last_updated=datetime.utcnow()
            ),
            SystemState(
                key='paper_trading_mode',
                value='true',  # Default to paper trading
                last_updated=datetime.utcnow()
            ),
            SystemState(
                key='total_paper_capital',
                value='1000.00',  # Start with $1000 virtual capital
                last_updated=datetime.utcnow()
            ),
            SystemState(
                key='system_version',
                value='0.1.0',
                last_updated=datetime.utcnow()
            ),
        ]

        for state in initial_states:
            session.add(state)

        # Add initialization log
        init_log = SystemLog(
            level=LogLevel.INFO,
            component='database',
            message='Database initialized with all 12 tables',
            timestamp=datetime.utcnow()
        )
        session.add(init_log)

        session.commit()
        print(f"  Added {len(initial_states)} system state entries")


def reset_database(db_path: str = None, confirm: bool = False):
    """
    DANGEROUS: Drop all tables and recreate them.

    Args:
        db_path: Optional custom database path
        confirm: Must be True to proceed (safety check)
    """
    if not confirm:
        raise ValueError(
            "reset_database requires confirm=True. "
            "This will DELETE ALL DATA!"
        )

    db_manager = get_db_manager(db_path)
    print(f"WARNING: Dropping all tables in {db_manager.db_path}")

    # Drop all tables
    db_manager.drop_all_tables()
    print("✓ All tables dropped")

    # Recreate tables and seed data
    db_manager.create_all_tables()
    _seed_initial_data(db_manager)
    print("✓ Database reset complete")

    return db_manager


if __name__ == '__main__':
    """Run this script directly to initialize the database."""
    import argparse

    parser = argparse.ArgumentParser(description='Initialize PassiveFlow AI Trader database')
    parser.add_argument(
        '--reset',
        action='store_true',
        help='Reset database (WARNING: deletes all data)'
    )
    parser.add_argument(
        '--db-path',
        type=str,
        help='Custom database path'
    )
    parser.add_argument(
        '--no-seed',
        action='store_true',
        help='Skip seeding initial data'
    )

    args = parser.parse_args()

    if args.reset:
        confirm = input("Are you sure you want to reset the database? Type 'yes' to confirm: ")
        if confirm.lower() == 'yes':
            reset_database(db_path=args.db_path, confirm=True)
        else:
            print("Reset cancelled")
    else:
        initialize_database(
            db_path=args.db_path,
            seed_data=not args.no_seed
        )
