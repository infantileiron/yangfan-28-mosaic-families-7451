"""Initial schema for a fresh Compose volume."""
from src.models.account import Account
from src.models.audit import Event
from src.models.blind import AssemblyRecord, BlindTrial
from src.models.dataset import Dataset
from src.models.hold import HoldSample, HoldTray
from src.models.review import Review
from src.models.run import Run

SCHEMA = (Account, Dataset, Run, Review, Event, HoldTray, HoldSample, BlindTrial, AssemblyRecord)


def migrate(engine):
    tables = [model.__table__ for model in SCHEMA]
    Account.metadata.create_all(engine, tables=tables)
