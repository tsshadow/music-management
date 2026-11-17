import argparse
import faulthandler
import logging
import signal

from services.common import shutdown
from services.common.config_store import ConfigStore as Settings
from services.common.Helpers import Quarantine
from services.common.Helpers.logging_setup import setup_logging
from services.common.step import Step
from services.importer.extractor import Extractor
from services.importer.flattener import Flattener
from services.importer.mover import Mover
from services.importer.renamer import Renamer

faulthandler.register(signal.SIGUSR1)


def parse_args() -> argparse.Namespace:
    """
    Parse command-line arguments for the importer service.

    The importer always runs all steps in order:
    Extractor -> Flattener -> Renamer -> Mover.

    Options:
      --sleeptime   Time (in seconds) to sleep between repeated runs.
      --repeat      If set, the importer will run in a loop.
    """
    parser = argparse.ArgumentParser(
        description='Run the music importer pipeline (Extractor -> Flattener -> Renamer -> Mover).'
    )
    parser.add_argument(
        '--sleeptime', type=int, default=300, help='Time in seconds to sleep between repeated runs (default: 300).'
    )
    parser.add_argument(
        '--repeat', help='Repeat the importer pipeline in a loop, sleeping between runs.', action='store_true'
    )
    return parser.parse_args()


class ImporterService:
    """
    High-level importer service that runs the full import pipeline.

    The pipeline consists of four tightly-coupled steps:
      1. Extractor
      2. Flattener
      3. Renamer
      4. Mover

    These steps are designed to be executed together and in this order.
    """

    def __init__(self) -> None:
        self.settings = Settings()
        self.extractor = Extractor()
        self.flattener = Flattener()
        self.renamer = Renamer()
        self.mover = Mover()
        # One cache of .nfo facts for both steps, so a folder's .nfo is read once per change.
        self.mover.release_info = self.renamer.release_info
        self.dry_run = getattr(self.settings, 'dryrun', False)
        self.steps: list[Step] = [
            Step('Extractor', self.extractor.run),
            Step('Flattener', self.flattener.run),
            Step('Renamer', self.renamer.run),
            Step('Mover', self.mover.run),
        ]

    def run_import(self) -> None:
        """
        Run the full import pipeline once.

        Each Step receives the full list of steps, just like in the original
        implementation. This allows a step to inspect or control the rest
        of the pipeline if needed.
        """
        logging.info(f"Starting importer pipeline... {'(DRY RUN)' if self.dry_run else ''}")
        for step in self.steps:
            if shutdown.is_requested():
                logging.info('Shutting down; skipping the importer steps from %s on.', step.name)
                return
            logging.info('Running step: %s', step.name)
            step.run(self.steps, dry_run=self.dry_run)
        # The steps above no longer delete what they discard, they park it. Something has
        # to take it away again or the quarantine becomes the thing that fills the disk,
        # which is the failure it exists to prevent. Here rather than on a timer of its
        # own, so it runs on the same schedule as the thing that fills it.
        if not self.dry_run:
            swept = Quarantine.sweep()
            if swept:
                logging.info('Swept %d expired quarantine folder(s)', swept)
        logging.info('Importer pipeline completed.')


def main() -> None:
    """Run the importer: one import pass, or a pass on every interval with --repeat, until SIGTERM or Ctrl+C."""
    setup_logging('importer')
    # Only SIGTERM: that is what a deploy sends. Python's default ends the process
    # outright, mid-move if need be; with this the running step finishes, the
    # pipeline stops before the next one, and the loop does not go back to sleep.
    # SIGINT keeps raising KeyboardInterrupt, which is what someone at a terminal expects.
    signal.signal(signal.SIGTERM, shutdown.request)
    args = parse_args()
    logging.info('Starting music importer service')
    importer_service = ImporterService()
    while True:
        try:
            importer_service.run_import()
        except KeyboardInterrupt:
            logging.info('Process interrupted by user. Exiting.')
            break
        except Exception:
            logging.exception('Unexpected error during importer run')
        if not args.repeat:
            logging.info('Repeat flag not set; exiting after a single run.')
            break
        if shutdown.is_requested():
            logging.info('Shutting down; not sleeping until the next importer run.')
            break
        logging.info('Waiting for %d seconds before next importer run.', args.sleeptime)
        if shutdown.wait(args.sleeptime):
            logging.info('Shutting down; stopped waiting for the next importer run.')
            break


if __name__ == '__main__':
    main()
