"""Everything a handler needs, built once per Lambda start (or per local server) and passed to each handler"""
from datetime import datetime, timezone
from functools import cached_property

from settings import Settings
from storage.count_repository import CountRepository
from storage.photo_bucket import PhotoBucket
from storage.photo_repository import PhotoRepository
from storage.product_repository import ProductRepository
from storage.store_repository import StoreRepository
from storage.tables import Tables


class Services:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.tables = Tables(settings.stage)

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    @cached_property
    def stores(self) -> StoreRepository:
        return StoreRepository(self.tables)

    @cached_property
    def products(self) -> ProductRepository:
        return ProductRepository(self.tables)

    @cached_property
    def photos(self) -> PhotoRepository:
        return PhotoRepository(self.tables)

    @cached_property
    def counts(self) -> CountRepository:
        return CountRepository(self.tables)

    @cached_property
    def photo_bucket(self) -> PhotoBucket:
        return PhotoBucket(self.settings)
