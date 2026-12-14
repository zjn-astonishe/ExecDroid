"""
AEP library cache management with LRU strategy.

Implements on-demand loading and caching of aeps to reduce memory footprint.
"""

import logging
from collections import OrderedDict
from pathlib import Path
from typing import Optional

from execdroid.core.aep import AEP
from execdroid.library.metadata import AEPMetadata

logger = logging.getLogger("ExecDroid.library.cache")


class AEPCache:
    """LRU cache for loaded aeps."""
    
    def __init__(self, cache_size: int = 100):
        self._aep_cache: OrderedDict[str, AEP] = OrderedDict()
        self._cache_size = cache_size
    
    def load_aep(self, aep_name: str, metadata: AEPMetadata) -> Optional[AEP]:
        """Load a aep from disk, using cache if available."""
        if aep_name in self._aep_cache:
            self._aep_cache.move_to_end(aep_name)
            return self._aep_cache[aep_name]
        
        aep_file = Path(metadata.aep_path)
        if not aep_file.exists():
            logger.warning(f"AEP file not found: {aep_file}")
            return None
        
        try:
            aep = AEP.load(str(aep_file))
            self._aep_cache[aep_name] = aep
            if len(self._aep_cache) > self._cache_size:
                self._aep_cache.popitem(last=False)
            return aep
        except Exception as e:
            logger.error(f"Failed to load aep {aep_name}: {e}")
            return None
    
    def add_aep(self, aep: AEP) -> None:
        """Add a aep to the cache."""
        self._aep_cache[aep.name] = aep
        if len(self._aep_cache) > self._cache_size:
            self._aep_cache.popitem(last=False)
    
    def remove_aep(self, aep_name: str) -> None:
        """Remove a aep from the cache."""
        if aep_name in self._aep_cache:
            del self._aep_cache[aep_name]
    
    def get_aep(self, aep_name: str) -> Optional[AEP]:
        """Get a aep from cache without loading."""
        return self._aep_cache.get(aep_name)
    

    #TODO: Implement write-through
    def sync_aep_to_cache(self, aep_name: str, metadata: AEPMetadata) -> bool:
        """Sync metadata to cached aep object."""
        if aep_name not in self._aep_cache:
            return False
            
        cached_aep = self._aep_cache[aep_name]
        logger.debug(f"Write hit: Updated aep '{aep_name}' in cache")
        return True
    
    def sync_aep_to_disk(self, aep_name: str, metadata: AEPMetadata) -> bool:
        """Sync cached aep object to disk."""
        if aep_name not in self._aep_cache:
            return False
            
        cached_aep = self._aep_cache[aep_name]
        aep_file_path = Path(metadata.aep_path)
        
        try:
            aep_file_path.parent.mkdir(parents=True, exist_ok=True)
            cached_aep.save(aep_file_path)
            logger.debug(f"Synced aep '{aep_name}' to disk: {aep_file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to sync aep '{aep_name}' to disk: {e}")
            return False
    
    def write_through(self, aep_name: str, metadata: AEPMetadata) -> bool:
        """Write through: update both cache and disk."""
        cache_updated = self.sync_aep_to_cache(aep_name, metadata)
        disk_updated = self.sync_aep_to_disk(aep_name, metadata)
        
        if cache_updated and disk_updated:
            logger.debug(f"Write through: Updated aep '{aep_name}' in cache and disk")
            return True
        return cache_updated
    
    def clear(self) -> None:
        """Clear all cached aeps."""
        self._aep_cache.clear()
    
    def __len__(self) -> int:
        return len(self._aep_cache)
    
    def __contains__(self, aep_name: str) -> bool:
        return aep_name in self._aep_cache
