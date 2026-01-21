"""
Data refresh scheduler for coordinating periodic data fetches.
Uses APScheduler for scheduling background jobs.
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
from typing import Dict, Any, Callable, Optional
import logging


class DataRefreshScheduler:
    """
    Scheduler for periodic data refreshes from external sources.

    Manages:
    - Background scheduling of data fetches
    - Configurable intervals per data source
    - Automatic error handling and retries
    - Health monitoring
    """

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize the data refresh scheduler.

        Args:
            logger: Optional logger instance
        """
        self.logger = logger or logging.getLogger(__name__)
        self.scheduler = BackgroundScheduler()
        self.jobs: Dict[str, Any] = {}
        self.last_run_times: Dict[str, datetime] = {}
        self.job_stats: Dict[str, Dict[str, int]] = {}

    def add_job(
        self,
        job_id: str,
        func: Callable,
        interval_seconds: int,
        description: str = ""
    ):
        """
        Add a new scheduled job for data refresh.

        Args:
            job_id: Unique identifier for this job
            func: Function to call on each interval
            interval_seconds: Interval between runs in seconds
            description: Human-readable description of the job
        """
        if job_id in self.jobs:
            self.logger.warning(f"Job {job_id} already exists, replacing it")
            self.remove_job(job_id)

        # Add job to scheduler
        job = self.scheduler.add_job(
            func=self._wrap_job_execution(job_id, func),
            trigger=IntervalTrigger(seconds=interval_seconds),
            id=job_id,
            name=description or job_id,
            max_instances=1,  # Prevent overlapping runs
            replace_existing=True
        )

        self.jobs[job_id] = {
            'job': job,
            'interval': interval_seconds,
            'description': description,
            'added_at': datetime.utcnow()
        }

        self.job_stats[job_id] = {
            'total_runs': 0,
            'successful_runs': 0,
            'failed_runs': 0
        }

        self.logger.info(
            f"Added scheduled job '{job_id}' "
            f"(interval: {interval_seconds}s) - {description}"
        )

    def _wrap_job_execution(self, job_id: str, func: Callable) -> Callable:
        """
        Wrap job execution with error handling and metrics tracking.

        Args:
            job_id: Job identifier
            func: Original function to wrap

        Returns:
            Wrapped function with error handling
        """
        def wrapper():
            start_time = datetime.utcnow()
            try:
                self.logger.debug(f"Running scheduled job: {job_id}")
                func()
                self.job_stats[job_id]['successful_runs'] += 1
                self.last_run_times[job_id] = datetime.utcnow()

            except Exception as e:
                self.job_stats[job_id]['failed_runs'] += 1
                self.logger.error(
                    f"Scheduled job '{job_id}' failed: {e}",
                    exc_info=True
                )

            finally:
                self.job_stats[job_id]['total_runs'] += 1
                duration = (datetime.utcnow() - start_time).total_seconds()
                self.logger.debug(
                    f"Job '{job_id}' completed in {duration:.2f}s"
                )

        return wrapper

    def remove_job(self, job_id: str):
        """
        Remove a scheduled job.

        Args:
            job_id: Job identifier to remove
        """
        if job_id in self.jobs:
            try:
                self.scheduler.remove_job(job_id)
                del self.jobs[job_id]
                self.logger.info(f"Removed scheduled job: {job_id}")
            except Exception as e:
                self.logger.error(f"Failed to remove job {job_id}: {e}")
        else:
            self.logger.warning(f"Job {job_id} not found")

    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            self.logger.info(
                f"Data refresh scheduler started with {len(self.jobs)} jobs"
            )
        else:
            self.logger.warning("Scheduler is already running")

    def shutdown(self, wait: bool = True):
        """
        Shutdown the scheduler.

        Args:
            wait: If True, wait for running jobs to complete
        """
        if self.scheduler.running:
            self.scheduler.shutdown(wait=wait)
            self.logger.info("Data refresh scheduler shut down")
        else:
            self.logger.warning("Scheduler is not running")

    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status and statistics for a specific job.

        Args:
            job_id: Job identifier

        Returns:
            Dictionary with job status, or None if job not found
        """
        if job_id not in self.jobs:
            return None

        job_info = self.jobs[job_id]
        stats = self.job_stats.get(job_id, {})
        last_run = self.last_run_times.get(job_id)

        success_rate = 0.0
        if stats.get('total_runs', 0) > 0:
            success_rate = (stats['successful_runs'] / stats['total_runs']) * 100

        return {
            'job_id': job_id,
            'description': job_info['description'],
            'interval_seconds': job_info['interval'],
            'added_at': job_info['added_at'].isoformat(),
            'last_run': last_run.isoformat() if last_run else None,
            'statistics': {
                'total_runs': stats.get('total_runs', 0),
                'successful_runs': stats.get('successful_runs', 0),
                'failed_runs': stats.get('failed_runs', 0),
                'success_rate': round(success_rate, 2)
            },
            'next_run': job_info['job'].next_run_time.isoformat() if job_info['job'].next_run_time else None
        }

    def get_all_jobs_status(self) -> Dict[str, Any]:
        """
        Get status for all scheduled jobs.

        Returns:
            Dictionary with scheduler status and all job statuses
        """
        jobs_status = {}
        for job_id in self.jobs:
            jobs_status[job_id] = self.get_job_status(job_id)

        return {
            'scheduler_running': self.scheduler.running,
            'total_jobs': len(self.jobs),
            'jobs': jobs_status
        }

    def run_job_now(self, job_id: str):
        """
        Manually trigger a job to run immediately (outside of schedule).

        Args:
            job_id: Job identifier to run
        """
        if job_id not in self.jobs:
            self.logger.error(f"Job {job_id} not found")
            return

        try:
            job = self.jobs[job_id]['job']
            job.modify(next_run_time=datetime.now())
            self.logger.info(f"Manually triggered job: {job_id}")
        except Exception as e:
            self.logger.error(f"Failed to trigger job {job_id}: {e}")

    def pause_job(self, job_id: str):
        """
        Pause a scheduled job.

        Args:
            job_id: Job identifier to pause
        """
        if job_id not in self.jobs:
            self.logger.error(f"Job {job_id} not found")
            return

        try:
            self.scheduler.pause_job(job_id)
            self.logger.info(f"Paused job: {job_id}")
        except Exception as e:
            self.logger.error(f"Failed to pause job {job_id}: {e}")

    def resume_job(self, job_id: str):
        """
        Resume a paused job.

        Args:
            job_id: Job identifier to resume
        """
        if job_id not in self.jobs:
            self.logger.error(f"Job {job_id} not found")
            return

        try:
            self.scheduler.resume_job(job_id)
            self.logger.info(f"Resumed job: {job_id}")
        except Exception as e:
            self.logger.error(f"Failed to resume job {job_id}: {e}")
